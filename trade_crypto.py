import requests
import tkinter as tk
from tkinter import ttk

TIMEOUT = 10
session = requests.Session()


# ---------------- API Fonksiyonları ---------------- #

def list_binancetr():
    url = "https://api.binance.tr/api/v3/ticker/price"
    try:
        r = session.get(url, timeout=TIMEOUT)
        data = r.json()
        coins = {}
        for item in data:
            symbol = item["symbol"]
            if symbol.endswith("TRY"):  # sadece TL pariteleri al
                base = symbol.replace("TRY", "")
                price = float(item["price"])
                coins[base] = price
        print(f"✅ BinanceTR: {len(coins)} coin")
        return coins
    except Exception as e:
        print("BinanceTR error:", e)
        return {}



def list_btcturk():
    """BTCTurk coinleri (TL bazında)"""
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
    """Paribu coinleri (TL bazında)"""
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
    """MEXC coinleri (TL bazında)"""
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


# ---------------- Ana Fonksiyon ---------------- #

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
    all_coins = get_all_coins()

    rows = []
    for base, prices in all_coins.items():
        valid_prices = {k: v for k, v in prices.items() if v is not None}
        if len(valid_prices) < 2:
            continue

        min_ex = min(valid_prices, key=valid_prices.get)
        max_ex = max(valid_prices, key=valid_prices.get)

        buy_price = valid_prices[min_ex]
        sell_price = valid_prices[max_ex]
        profit_pct = ((sell_price - buy_price) / buy_price) * 100 if buy_price > 0 else 0

        rows.append((base,
                     f"{buy_price:.2f} ({min_ex})",
                     f"{sell_price:.2f} ({max_ex})",
                     profit_pct))

    # Varsayılan olarak kar yüzdesine göre büyükten küçüğe sırala
    rows.sort(key=lambda x: x[3], reverse=True)

    for r in rows:
        tree.insert("", "end", values=(r[0], r[1], r[2], f"{r[3]:.2f}%"))


def treeview_sort_column(tv, col, reverse):
    """Treeview sıralama fonksiyonu (kolon başlığına tıklayınca çalışır)"""
    l = [(tv.set(k, col), k) for k in tv.get_children('')]

    # Eğer %Kar kolonunu sıralıyorsak yüzde işaretini temizle
    if col == "Kar %":
        l = [(float(v.replace("%", "")), k) for v, k in l]
    else:
        # sayısal değer yakalamaya çalış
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

    # Başlık tekrar tıklanınca tersine sıralasın
    tv.heading(col, command=lambda: treeview_sort_column(tv, col, not reverse))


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

# ilk başta otomatik yükle
calculate_and_show()

root.mainloop()
