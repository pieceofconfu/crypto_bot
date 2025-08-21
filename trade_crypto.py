import requests
import tkinter as tk
from tkinter import ttk
import winsound
import webbrowser

ALERT_THRESHOLD = 1.0  # %1 net kar üstü olunca alarm
EXCLUDED_COINS = {"EOS", "ENJ", "NEO"}
last_alerts = {}  # { "BTC": 2.35, "ETH": 1.12 } gibi kayıt tutar
TIMEOUT = 10
session = requests.Session()
REFRESH_INTERVAL_MS = 3000  # 3 saniye

# ---------------- API Fonksiyonları ---------------- #

def list_binancetr():
    url = "https://api.binance.tr/api/v3/ticker/price"
    try:
        r = session.get(url, timeout=TIMEOUT)
        data = r.json()
        coins = {}
        for item in data:
            symbol = item["symbol"]
            if symbol.endswith("TRY"):
                base = symbol.replace("TRY", "")
                price = float(item["price"])
                coins[base] = price
        print(f"✅ BinanceTR: {len(coins)} coin")
        return coins
    except Exception as e:
        print("BinanceTR error:", e)
        return {}

def list_btcturk():
    url = "https://api.btcturk.com/api/v2/ticker"
    try:
        data = session.get(url, timeout=TIMEOUT).json()
        coins = {}
        for item in data["data"]:
            if item["pair"].endswith("TRY"):
                base = item["pair"].replace("TRY", "")
                coins[base] = float(item["last"])
        print(f"✅ BTCTurk: {len(coins)} coin")
        return coins
    except Exception as e:
        print("BTCTurk error:", e)
        return {}

def list_paribu():
    url = "https://www.paribu.com/ticker"
    try:
        data = session.get(url, timeout=TIMEOUT).json()
        coins = {}
        for k, v in data.items():
            if k.endswith("_TL"):
                base = k.replace("_TL", "")
                coins[base] = float(v["last"])
        print(f"✅ Paribu: {len(coins)} coin")
        return coins
    except Exception as e:
        print("Paribu error:", e)
        return {}

def list_mexc():
    url = "https://www.mexc.com/open/api/v2/market/ticker"
    try:
        data = session.get(url, timeout=TIMEOUT).json()
        coins = {}
        for item in data["data"]:
            symbol = item["symbol"]
            if symbol.endswith("_TRY"):
                base = symbol.replace("_TRY", "").upper()
                coins[base] = float(item["last"])
        print(f"✅ MEXC: {len(coins)} coin")
        return coins
    except Exception as e:
        print("MEXC error:", e)
        return {}

def get_all_coins():
    binance = list_binancetr()
    btcturk = list_btcturk()
    paribu = list_paribu()
    mexc = list_mexc()

    all_coins = {}
    bases = set(binance.keys()) | set(btcturk.keys()) | set(paribu.keys()) | set(mexc.keys())
    for base in bases:
        all_coins[base] = {
            "BinanceTR": binance.get(base),
            "BTCTurk": btcturk.get(base),
            "Paribu": paribu.get(base),
            "MEXC": mexc.get(base),
        }
    print(f"Bulunan coin sayısı: {len(all_coins)}")
    return all_coins

# ---------------- UI Fonksiyonları ---------------- #

def calculate_and_show():
    tree.delete(*tree.get_children())
    # Sadece Paribu ve BTCTurk alıyoruz
    btcturk = list_btcturk()
    paribu = list_paribu()

    all_coins = {}
    bases = set(btcturk.keys()) | set(paribu.keys())
    for base in bases:
        all_coins[base] = {
            "BTCTurk": btcturk.get(base),
            "Paribu": paribu.get(base),
        }

    rows = []

    for base, prices in all_coins.items():
        valid_prices = {k: v for k, v in prices.items() if v is not None}
        if len(valid_prices) < 2:
            continue

        min_ex = min(valid_prices, key=valid_prices.get)
        max_ex = max(valid_prices, key=valid_prices.get)

        buy_price = valid_prices[min_ex]
        sell_price = valid_prices[max_ex]

        # Komisyon hesapla
        buy_cost = buy_price * 1.0025   # %0.25 ekle
        sell_revenue = sell_price * 0.9965  # %0.35 düş

        profit_pct = ((sell_revenue - buy_cost) / buy_cost) * 100 if buy_cost > 0 else 0
        profit_pct = round(profit_pct, 2)

        # Alarm kontrolü (sadece Paribu alım için site aç)
        if (
            profit_pct > ALERT_THRESHOLD
            and base.upper() not in EXCLUDED_COINS
            and last_alerts.get(base) != profit_pct
        ):
            winsound.Beep(1200, 150)  # kısa bip
            last_alerts[base] = profit_pct

            if min_ex.lower() == "paribu":
                url = f"https://www.paribu.com/markets/{base.lower()}_tl"
                webbrowser.open_new_tab(url)

        rows.append((base,
                     f"{buy_price:.2f} ({min_ex})",
                     f"{sell_price:.2f} ({max_ex})",
                     profit_pct))

    rows.sort(key=lambda x: x[3], reverse=True)
    for r in rows:
        tree.insert("", "end", values=(r[0], r[1], r[2], f"{r[3]:.2f}%"))



def treeview_sort_column(tv, col, reverse):
    l = [(tv.set(k, col), k) for k in tv.get_children('')]
    if col == "Kar %":
        l = [(float(v.replace("%", "")), k) for v, k in l]
    else:
        new_list = []
        for v, k in l:
            try:
                num = float(v.split()[0])
                new_list.append((num, k))
            except:
                new_list.append((v, k))
        l = new_list
    l.sort(reverse=reverse)
    for index, (val, k) in enumerate(l):
        tv.move(k, '', index)
    tv.heading(col, command=lambda: treeview_sort_column(tv, col, not reverse))

def auto_refresh():
    calculate_and_show()
    root.after(REFRESH_INTERVAL_MS, auto_refresh)

# ---------------- Main UI ---------------- #

root = tk.Tk()
root.title("Arbitraj Takip (TL Bazında)")
root.geometry("700x500")

frame = ttk.Frame(root)
frame.pack(fill="both", expand=True)

columns = ("Coin", "En Ucuz", "En Pahalı", "Kar %")
tree = ttk.Treeview(frame, columns=columns, show="headings")
for col in columns:
    tree.heading(col, text=col, command=lambda _col=col: treeview_sort_column(tree, _col, False))
    tree.column(col, width=150)
tree.pack(fill="both", expand=True)

btn = ttk.Button(root, text="Yenile", command=calculate_and_show)
btn.pack(pady=10)

# İlk otomatik yenilemeyi başlat
root.after(REFRESH_INTERVAL_MS, auto_refresh)

root.mainloop()
