import requests
import time
from datetime import datetime
import pandas as pd
import tkinter as tk
from tkinter import ttk
import threading

# ========================
# Config
# ========================
THRESHOLD_PCT = 0.5
INTERVAL_SEC = 5
TIMEOUT = 5

session = requests.Session()

# ========================
# Borsa Fonksiyonları TL Fiyat
# ========================
def list_binancetr():
    try:
        url = "https://api.binance.com/api/v3/ticker/price"
        data = session.get(url, timeout=TIMEOUT).json()
        coins = {item['symbol'].replace('TRY',''): item['symbol'] for item in data if item['symbol'].endswith('TRY') and float(item['price'])>0}
        print(f"✅ BinanceTR: {len(coins)} coin")
        return coins
    except Exception as e:
        print("BinanceTR error:", e)
        return {}

def list_btcturk():
    try:
        url = "https://api.btcturk.com/api/v2/ticker"
        data = session.get(url, timeout=TIMEOUT).json()['data']
        coins = {item['pair'].replace('TRY',''): item['pair'] for item in data if item['pair'].endswith('TRY') and float(item['last'])>0}
        print(f"✅ BTCTurk: {len(coins)} coin")
        return coins
    except Exception as e:
        print("BTCTurk error:", e)
        return {}

def list_mexc():
    try:
        url = "https://www.mexc.com/open/api/v2/market/ticker"
        data = session.get(url, timeout=TIMEOUT).json()
        items = data.get('data', [])
        coins = {item['symbol'].replace('_TRY','').upper(): item['symbol'] for item in items if item['symbol'].lower().endswith('_try') and float(item['last'])>0}
        print(f"✅ MEXC: {len(coins)} coin")
        return coins
    except Exception as e:
        print("MEXC error:", e)
        return {}

def list_paribu():
    try:
        url = "https://www.paribu.com/ticker"
        data = session.get(url, timeout=TIMEOUT).json()
        coins = {k.replace('_TL',''): k for k,v in data.items() if k.endswith('_TL') and float(v.get('last',0))>0}
        print(f"✅ Paribu: {len(coins)} coin")
        return coins
    except Exception as e:
        print("Paribu error:", e)
        return {}

# ========================
# Fetch Price TL Bazlı
# ========================
def fetch_price(exchange, symbol):
    try:
        if exchange=='BinanceTR':
            price = float(session.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}", timeout=TIMEOUT).json()['price'])
            return price
        elif exchange=='BTCTurk':
            data = session.get("https://api.btcturk.com/api/v2/ticker", timeout=TIMEOUT).json()['data']
            for item in data:
                if item['pair']==symbol: return float(item['last'])
            return 0
        elif exchange=='MEXC':
            r = session.get(f"https://www.mexc.com/open/api/v2/market/ticker?symbol={symbol}", timeout=TIMEOUT).json()
            items = r.get('data', [])
            if items: return float(items[0]['last'])
            return 0
        elif exchange=='Paribu':
            data = session.get("https://www.paribu.com/ticker", timeout=TIMEOUT).json()
            return float(data.get(symbol, {}).get('last',0))
        else:
            return 0
    except:
        return 0

# ========================
# Coin Listesi (BinanceTR Bazlı)
# ========================
def get_all_coins():
    binance_coins = list_binancetr()
    if not binance_coins:
        print("⚠️ BinanceTR'den veri alınamadı!")
        return set(), {}, {}, {}, {}
    btcturk_coins = list_btcturk()
    mexc_coins = list_mexc()
    paribu_coins = list_paribu()
    return set(binance_coins.keys()), binance_coins, btcturk_coins, mexc_coins, paribu_coins

# ========================
# Arbitraj Hesaplama
# ========================
def best_spread(prices):
    low_ex = min(prices, key=prices.get)
    high_ex = max(prices, key=prices.get)
    low, high = prices[low_ex], prices[high_ex]
    diff = high - low
    pct = (diff/low)*100 if low>0 else 0
    return low_ex, high_ex, low, high, diff, pct

# ========================
# UI Setup
# ========================
root = tk.Tk()
root.title("Coin Arbitraj TL")
root.geometry("1200x500")
frame = ttk.Frame(root, padding=10)
frame.pack(fill=tk.BOTH, expand=True)
columns = ("Coin","BinanceTR","BTCTurk","MEXC","Paribu","Low","High","Diff","Pct")
tree = ttk.Treeview(frame, columns=columns, show="headings")
tree.pack(fill=tk.BOTH, expand=True)
for col in columns:
    tree.heading(col, text=col)
    tree.column(col, width=120, anchor="center")

def sort_column(col, reverse=False):
    l = [(tree.set(k,col),k) for k in tree.get_children('')]
    try: l.sort(key=lambda t: float(t[0]), reverse=reverse)
    except: l.sort(key=lambda t: t[0], reverse=reverse)
    for index,(val,k) in enumerate(l): tree.move(k,'',index)
    tree.heading(col, text=col, command=lambda: sort_column(col, not reverse))

for col in columns: tree.heading(col, text=col, command=lambda _col=col: sort_column(_col, False))

# ========================
# Veri Güncelleme
# ========================
def run_once():
    all_coins, binance_coins, btcturk_coins, mexc_coins, paribu_coins = get_all_coins()
    tree.delete(*tree.get_children())
    excel_data = []
    for coin in all_coins:
        prices = {}
        if coin in binance_coins: prices['BinanceTR'] = fetch_price('BinanceTR', binance_coins[coin])
        if prices.get('BinanceTR',0)==0: continue
        if coin in btcturk_coins: prices['BTCTurk'] = fetch_price('BTCTurk', btcturk_coins[coin])
        if coin in mexc_coins: prices['MEXC'] = fetch_price('MEXC', mexc_coins[coin])
        if coin in paribu_coins: prices['Paribu'] = fetch_price('Paribu', paribu_coins[coin])
        if not prices or any(p==0 for p in prices.values()): continue
        low_ex, high_ex, low, high, diff, pct = best_spread(prices)
        tree.insert('', tk.END, values=(coin, prices.get('BinanceTR',0), prices.get('BTCTurk',0), prices.get('MEXC',0), prices.get('Paribu',0), low, high, round(diff,4), round(pct,2)))
        excel_data.append({'Coin':coin, **prices,'Low':low,'High':high,'Diff':diff,'Pct':pct})
    if excel_data:
        pd.DataFrame(excel_data).to_excel('arbitraj.xlsx', index=False)
    root.after(INTERVAL_SEC*1000, lambda: threading.Thread(target=run_once).start())

if __name__=='__main__':
    threading.Thread(target=run_once).start()
    root.mainloop()
