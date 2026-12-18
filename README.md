# crypto_bot

Python cryptocurrency toolkit containing two independent tools: a live **Bollinger-Band squeeze paper-trading bot** with Telegram notifications (`tradelamek.py`) and a **Paribu-to-BtcTurk TRY arbitrage monitor** desktop GUI (`trade_crypto.py`).

---

## Repository Structure

| File | Type | Responsibility |
| :--- | :--- | :--- |
| `tradelamek.py` | CLI Bot (`yfinance`, `pandas`, `requests`) | 24/7 paper-trading bot (`LiveCryptoPaperBot`) tracking `SOL-USD` on 15-minute candles with Bollinger Band squeeze breakout + volume-spike entry, fixed 4% Take-Profit / 2% Stop-Loss exits, virtual capital tracking (default `$1,000`), and Telegram HTML trade alerts. |
| `trade_crypto.py` | Desktop GUI (`tkinter`, `requests`, `winsound`) | Real-time Turkish crypto exchange arbitrage scanner (`Arbitraj Takip`) comparing **Paribu** TRY buy prices (`highestBid`) against **BtcTurk** TRY sell prices (`last`) after trading fees (`0.25%` buy, `0.35%` sell). |

---

## Tool Details

### 1. Live Paper-Trading Bot (`tradelamek.py`)
- **Market Data:** Polls `yfinance` every 60 seconds (`period="5d"`, `interval="15m"`).
- **Indicators:** 20-period SMA, ±2σ Bollinger Bands, normalized Band Width (`BB_Width` vs. `BB_Width_SMA`), and 20-period Volume SMA.
- **Entry Condition (95% virtual capital allocation):**
  1. Previous closed candle was in a Bollinger squeeze (`BB_Width < BB_Width_SMA`).
  2. Latest closed candle breaks above the upper band (`Close > BB_Upper`).
  3. Latest closed candle volume exceeds `1.5 × Vol_SMA`.
- **Exit Condition (1:2 Risk-to-Reward):** Take-Profit at `+4%` (`tp_pct = 0.04`) or Stop-Loss at `-2%` (`sl_pct = 0.02`) evaluated against live candle High/Low.

> **Security Note:** Before deploying or sharing, rotate your Telegram bot token via `@BotFather` and load `TELEGRAM_TOKEN` / `TELEGRAM_CHAT_ID` from environment variables instead of storing credentials in source code.

### 2. Paribu → BtcTurk Arbitrage Monitor (`trade_crypto.py`)
- Fetches live TRY markets from `https://www.paribu.com/ticker` and `https://api.btcturk.com/api/v2/ticker`.
- Computes fee-adjusted profit percentage (`buy * 1.0025` vs. `sell * 0.9965`), excludes configured coins (`EOS`, `ENJ`, `NEO`), and sorts opportunities descending.
- Plays an audible beep (`winsound.Beep`, Windows) and opens the Paribu market URL in a browser tab whenever a coin crosses `ALERT_THRESHOLD` (`1.0%`).
- Auto-refreshes every 50 seconds (`REFRESH_INTERVAL_MS = 50000`) with a manual **Yenile** button and sortable columns.

---

## Requirements & Running

- **Python 3.8+**
- Install dependencies:
  ```bash
  pip install pandas numpy yfinance requests
  ```
- Run the paper-trading bot:
  ```bash
  python tradelamek.py
  ```
- Run the Paribu/BtcTurk arbitrage GUI (Windows for `winsound`):
  ```bash
  python trade_crypto.py
  ```
