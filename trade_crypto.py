import requests
import time
from datetime import datetime

# ========================
# Config
# ========================
THRESHOLD_PCT = 0.5  # %0.5 üzerindeki fırsatları bildir
INTERVAL_SEC = 5     # Kaç saniyede bir kontrol edilsin
TIMEOUT = 5          # API timeout (saniye)

# (İsteğe bağlı) Borsa komisyon varsayımları (yüzde cinsinden)
FEES_PCT = {
    "BinanceTR": 0.1,   # %0.10
    "Paribu": 0.2,      # %0.20
    "BTCTurk": 0.1,     # %0.10
    "MEXC": 0.1         # %0.10
}

session = requests.Session()

# ========================
# Borsa İstemcileri (Dinamik coin listeleri)
# ========================

def list_binancetr():
    url = "https://api.binance.com/api/v3/exchangeInfo"
    r = session.get(url, timeout=TIMEOUT)
    data = r.json()
    coins = {}
    for s in data.get("symbols", []):
        if s.get("quoteAsset") == "TRY" and s.get("status") == "TRADING":
            base = s.get("baseAsset")
            symbol = s.get("symbol")
            coins[base] = symbol
    return coins

def fetch_binancetr(symbol):
    r = session.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}", timeout=TIMEOUT)
    return float(r.json().get("price", 0))


def list_paribu():
    url = "https://www.paribu.com/ticker"
    r = session.get(url, timeout=TIMEOUT)
    data = r.json()
    coins = {}
    for k in data.keys():
        if k.endswith("_TL"):
            base = k.split("_")[0]
            coins[base] = k
    return coins

def fetch_paribu(symbol):
    r = session.get("https://www.paribu.com/ticker", timeout=TIMEOUT)
    data = r.json()
    return float(data.get(symbol, {}).get("last", 0))


def list_btcturk():
    url = "https://api.btcturk.com/api/v2/ticker"
    r = session.get(url, timeout=TIMEOUT)
    data = r.json().get("data", [])
    coins = {}
    for item in data:
        pair = item.get("pair")
        if pair and pair.endswith("TRY"):
            base = pair.replace("TRY", "")
            coins[base] = pair
    return coins

def fetch_btcturk(symbol):
    r = session.get("https://api.btcturk.com/api/v2/ticker", timeout=TIMEOUT)
    data = r.json().get("data", [])
    for item in data:
        if item.get("pair") == symbol:
            return float(item.get("last", 0))
    return 0


def list_mexc():
    url = "https://www.mexc.com/open/api/v2/market/ticker"
    r = session.get(url, timeout=TIMEOUT)
    data = r.json()
    coins = {}
    items = data.get("data", []) if isinstance(data, dict) else []
    for item in items:
        symbol = item.get("symbol")
        if symbol and symbol.lower().endswith("_try"):
            base = symbol.split("_")[0].upper()
            coins[base] = symbol
    return coins

def fetch_mexc(symbol):
    r = session.get(f"https://www.mexc.com/open/api/v2/market/ticker?symbol={symbol}", timeout=TIMEOUT)
    data = r.json()
    arr = data.get("data", []) if isinstance(data, dict) else []
    if arr:
        return float(arr[0].get("last", 0))
    return 0

# ========================
# Dinamik Coin Kesimi
# ========================

def get_all_coins():
    # Ortak coin bulmak yerine tüm coinleri listele
    binance_coins = list_binancetr()
    paribu_coins = list_paribu()
    btcturk_coins = list_btcturk()
    mexc_coins = list_mexc()

    # Anahtarların birleşimi (sadece mevcut olanları alıyoruz)
    all_coins = set(binance_coins.keys()) | set(paribu_coins.keys()) | set(btcturk_coins.keys()) | set(mexc_coins.keys())

    return all_coins, binance_coins, paribu_coins, btcturk_coins, mexc_coins

# ========================
# Çekirdek Mantık
# ========================

def best_spread(prices):
    if not prices:
        return None
    low_ex = min(prices, key=prices.get)
    high_ex = max(prices, key=prices.get)
    low = prices[low_ex]
    high = prices[high_ex]
    diff = high - low
    pct = (diff / low) * 100 if low > 0 else 0.0
    return low_ex, high_ex, low, high, diff, pct


def run_once():
    all_coins, binance_coins, paribu_coins, btcturk_coins, mexc_coins = get_all_coins()
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Fiyat anlık görüntü:")
    print(f"Kontrol edilen coinler: {all_coins}")

    best_overall = None

    for coin in all_coins:
        prices = {}
        try: prices["BinanceTR"] = fetch_binancetr(binance_coins.get(coin, ""))
        except: pass
        try: prices["Paribu"] = fetch_paribu(paribu_coins.get(coin, ""))
        except: pass
        try: prices["BTCTurk"] = fetch_btcturk(btcturk_coins.get(coin, ""))
        except: pass
        try: prices["MEXC"] = fetch_mexc(mexc_coins.get(coin, ""))
        except: pass

        if len(prices) < 2:
            continue

        low_ex, high_ex, low, high, diff, pct = best_spread(prices)
        print(f"  {coin:<6}: " + " | ".join([f"{ex}:{p:.2f}₺" for ex,p in prices.items()]))

        if pct > THRESHOLD_PCT:
            item = {
                "coin": coin,
                "low_ex": low_ex,
                "high_ex": high_ex,
                "low": low,
                "high": high,
                "diff": diff,
                "pct": pct
            }
            if best_overall is None or item["pct"] > best_overall["pct"]:
                best_overall = item

    if best_overall:
        print("\n🔥 En iyi arbitraj fırsatı!\n" \
              f"  Coin       : {best_overall['coin']}\n" \
              f"  Ucuz borsa : {best_overall['low_ex']} → {best_overall['low']:.2f} ₺\n" \
              f"  Pahalı     : {best_overall['high_ex']} → {best_overall['high']:.2f} ₺\n" \
              f"  Fark       : {best_overall['diff']:.2f} ₺ (%{best_overall['pct']:.2f})\n")
    else:
        print("\nArbitraj fırsatı yok.")

if __name__ == "__main__":
    print("Dinamik coin arbitraj botu çalışıyor... (Ctrl+C ile durdur)")
    try:
        while True:
            run_once()
            time.sleep(INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\nDurduruldu.")
