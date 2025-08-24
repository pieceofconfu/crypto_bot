import requests
import tkinter as tk
from tkinter import ttk
import winsound
import webbrowser

ALERT_THRESHOLD = 1.0  # %1 kar üstü olunca alarm
EXCLUDED_COINS = {"EOS", "ENJ", "NEO"}
last_alerts = {}  # { "BTC": 2.35 } gibi kayıt tutar
TIMEOUT = 10
session = requests.Session()
REFRESH_INTERVAL_MS = 50000  # 3 saniye

# ---------------- API Fonksiyonları ---------------- #

def list_btcturk():
    url = "https://api.btcturk.com/api/v2/ticker"
    try:
        data = session.get(url, timeout=TIMEOUT).json()
        coins = {}
        for item in data["data"]:
            if item["pair"].endswith("TRY"):
                base = item["pair"].replace("TRY", "")
                coins[base] = float(item["last"])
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
            if k.endswith("_TL") and isinstance(v, dict) and "highestBid" in v:
                base = k.replace("_TL", "")
                coins[base] = float(v["highestBid"])  # Paribu alış fiyatı
        print(f"✅ Paribu: {len(coins)} coin")
        return coins
    except Exception as e:
        print("Paribu error:", e)
        return {}


# ---------------- UI Fonksiyonları ---------------- #

def calculate_and_show():
    tree.delete(*tree.get_children())
    
    paribu = list_paribu()    # alış fiyatı
    btcturk = list_btcturk()  # satış fiyatı

    rows = []

    for base in paribu.keys():
        if base in btcturk:
            buy_price = paribu[base]
            sell_price = btcturk[base]

            # Komisyon hesapla (%0.25 alım, %0.35 satış)
            buy_cost = buy_price * 1.0025
            sell_revenue = sell_price * 0.9965
            if buy_price > 0:
                buy_cost = buy_price * 1.0025
                sell_revenue = sell_price * 0.9965
                profit_pct = ((sell_revenue - buy_cost) / buy_cost) * 100
                profit_pct = round(profit_pct, 2)
            else:
                continue  # buy_price 0 ise atla


            # Alarm kontrolü
            if profit_pct > ALERT_THRESHOLD and base.upper() not in EXCLUDED_COINS and last_alerts.get(base) != profit_pct:
                winsound.Beep(1200, 150)  # kısa bip
                last_alerts[base] = profit_pct
                # Paribu linki aç
                url = f"https://www.paribu.com/markets/{base.lower()}_tl"
                webbrowser.open_new_tab(url)

            rows.append((base,
                         f"{buy_price:.2f} (Paribu Alış)",
                         f"{sell_price:.2f} (BTCTurk Satış)",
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
root.title("Arbitraj Takip (Paribu Al / BTCTurk Sat)")
root.geometry("700x500")

frame = ttk.Frame(root)
frame.pack(fill="both", expand=True)

columns = ("Coin", "Alış (Paribu)", "Satış (BTCTurk)", "Kar %")
tree = ttk.Treeview(frame, columns=columns, show="headings")
for col in columns:
    tree.heading(col, text=col, command=lambda _col=col: treeview_sort_column(tree, _col, False))
    tree.column(col, width=150)
tree.pack(fill="both", expand=True)

btn = ttk.Button(root, text="Yenile", command=calculate_and_show)
btn.pack(pady=10)

root.after(REFRESH_INTERVAL_MS, auto_refresh)
root.mainloop()
