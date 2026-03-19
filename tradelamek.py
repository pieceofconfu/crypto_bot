import pandas as pd
import numpy as np
import yfinance as yf
import requests
import time
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

# ==========================================
# TELEGRAM AYARLARI 
# ==========================================
TELEGRAM_TOKEN = "8780192222:AAFvgZA70r6dDkqQYFBYavFxXB1-YP-E4fU"
TELEGRAM_CHAT_ID = "1469930097"

def send_telegram_message(mesaj):
    """Telegram üzerinden anlık bildirim gönderir"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mesaj,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, data=payload)
    except Exception as e:
        print(f"Telegram mesajı gönderilemedi: {e}")

# ==========================================
# CANLI SANAL TİCARET (PAPER TRADING) BOTU
# ==========================================
class LiveCryptoPaperBot:
    def __init__(self, symbol="SOL-USD", capital=1000.0, interval="15m"):
        self.symbol = symbol
        self.initial_capital = capital
        self.capital = capital
        self.interval = interval
        
        self.position_qty = 0.0
        self.entry_price = 0.0
        self.is_in_position = False
        
        # STRATEJİ PARAMETRELERİ (RİSK 1, ÖDÜL 2)
        self.tp_pct = 0.04  # %4 Kâr Al
        self.sl_pct = 0.02  # %2 Zarar Kes

        baslangic_mesaji = (
            f"🤖 <b>CANLI BOT BAŞLATILDI</b> 🤖\n\n"
            f"📌 <b>İzlenen Varlık:</b> {self.symbol}\n"
            f"💰 <b>Sanal Kasa:</b> {self.capital} $\n"
            f"⏱ <b>Periyot:</b> {self.interval} Mumlar\n"
            f"🎯 <b>Hedef:</b> %4 Kâr | 🛑 <b>Stop:</b> %2 Zarar\n\n"
            f"<i>Piyasa 7/24 izleniyor. Sinyal geldiğinde haber vereceğim kral! 🫡</i>"
        )
        print(baslangic_mesaji.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", ""))
        send_telegram_message(baslangic_mesaji)

    def calculate_indicators(self, df):
        # Bollinger Bantları
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['STD_20'] = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['SMA_20'] + (2 * df['STD_20'])
        df['BB_Lower'] = df['SMA_20'] - (2 * df['STD_20'])
        
        # Sıkışma (Squeeze) Kontrolü
        df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['SMA_20']
        df['BB_Width_SMA'] = df['BB_Width'].rolling(window=20).mean()

        # Hacim
        df['Vol_SMA'] = df['Volume'].rolling(window=20).mean()
        
        return df

    def run_live(self):
        # Bot hiç durmadan çalışacak
        while True:
            try:
                # Canlı veriyi çek (Son 5 gün yeterli, 15 dakikalık mumlar)
                df = yf.download(self.symbol, period="5d", interval=self.interval, progress=False)
                
                if df.empty:
                    print("Veri çekilemedi, 30 saniye sonra tekrar denenecek...")
                    time.sleep(30)
                    continue
                    
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)

                df = self.calculate_indicators(df)
                
                # MUM BİLGİLERİ
                # index -1: ŞU AN OLUŞAN (Canlı) mum -> TP ve SL kontrolü için kullanacağız
                # index -2: SON KAPANAN mum -> Alım sinyali (Breakout) teyidi için kullanacağız
                # index -3: BİR ÖNCEKİ kapanan mum -> Sıkışma teyidi için
                
                current_price = float(df.iloc[-1]['Close'])
                current_high = float(df.iloc[-1]['High'])
                current_low = float(df.iloc[-1]['Low'])
                
                last_closed = df.iloc[-2]
                prev_closed = df.iloc[-3]
                zaman = datetime.now().strftime('%H:%M:%S')

                print(f"[{zaman}] {self.symbol} Canlı Fiyat: {current_price:.2f} $ | Kasa: {self.capital:.2f} $ | Pozisyon: {'VAR 🟢' if self.is_in_position else 'YOK ⚪'}")

                # ==========================================
                # 1. SATIŞ KONTROLÜ (Pozisyondaysak anlık fiyatı takip et)
                # ==========================================
                if self.is_in_position:
                    tp_price = self.entry_price * (1 + self.tp_pct)
                    sl_price = self.entry_price * (1 - self.sl_pct)
                    
                    # Hedefe (Take Profit) ulaştık mı?
                    if current_high >= tp_price:
                        satis_fiyati = tp_price # İğne attığı anı baz alıyoruz
                        kar_zarar = (satis_fiyati - self.entry_price) * self.position_qty
                        self.capital += self.position_qty * satis_fiyati
                        
                        mesaj = (
                            f"🟢 <b>KÂR ALINDI (TAKE PROFIT)!</b> 🟢\n\n"
                            f"🪙 <b>Coin:</b> {self.symbol}\n"
                            f"📈 <b>Satış Fiyatı:</b> {satis_fiyati:.2f} $\n"
                            f"📦 <b>Satılan Adet:</b> {self.position_qty:.4f} SOL\n"
                            f"💵 <b>Net Kâr:</b> +{kar_zarar:.2f} $\n\n"
                            f"🏦 <b>Güncel Kasa:</b> {self.capital:.2f} $"
                        )
                        send_telegram_message(mesaj)
                        print(f"KAR ALINDI! Kasa: {self.capital:.2f}")
                        
                        self.is_in_position = False
                        self.position_qty = 0.0
                        self.entry_price = 0.0
                        
                    # Stop-Loss patladı mı?
                    elif current_low <= sl_price:
                        satis_fiyati = sl_price
                        kar_zarar = (satis_fiyati - self.entry_price) * self.position_qty
                        self.capital += self.position_qty * satis_fiyati
                        
                        mesaj = (
                            f"🔴 <b>ZARAR KESİLDİ (STOP LOSS)!</b> 🔴\n\n"
                            f"🪙 <b>Coin:</b> {self.symbol}\n"
                            f"📉 <b>Satış Fiyatı:</b> {satis_fiyati:.2f} $\n"
                            f"📦 <b>Satılan Adet:</b> {self.position_qty:.4f} SOL\n"
                            f"🩸 <b>Net Zarar:</b> {kar_zarar:.2f} $\n\n"
                            f"🏦 <b>Güncel Kasa:</b> {self.capital:.2f} $"
                        )
                        send_telegram_message(mesaj)
                        print(f"STOP OLDU! Kasa: {self.capital:.2f}")
                        
                        self.is_in_position = False
                        self.position_qty = 0.0
                        self.entry_price = 0.0

                # ==========================================
                # 2. ALIM KONTROLÜ (Nakitteysek son kapanan muma bak)
                # ==========================================
                elif not self.is_in_position:
                    # Kırılım (Breakout) Şartları
                    is_breakout = float(last_closed['Close']) > float(last_closed['BB_Upper'])
                    is_volume_spike = float(last_closed['Volume']) > (float(last_closed['Vol_SMA']) * 1.5)
                    was_squeezed = float(prev_closed['BB_Width']) < float(prev_closed['BB_Width_SMA'])
                    
                    if is_breakout and is_volume_spike and was_squeezed:
                        alim_fiyati = current_price # Kapanış onayını aldık, şu anki fiyattan alıyoruz
                        
                        riske_edilecek = self.capital * 0.95 # Kasanın %95'ini basıyoruz
                        self.position_qty = riske_edilecek / alim_fiyati
                        
                        self.capital -= riske_edilecek
                        self.entry_price = alim_fiyati
                        self.is_in_position = True
                        
                        tp_hedef = alim_fiyati * (1 + self.tp_pct)
                        sl_hedef = alim_fiyati * (1 - self.sl_pct)
                        
                        mesaj = (
                            f"🚀 <b>YENİ ALIM YAPILDI! (Hacim Patlaması)</b> 🚀\n\n"
                            f"🪙 <b>Coin:</b> {self.symbol}\n"
                            f"🛒 <b>Alım Fiyatı:</b> {alim_fiyati:.2f} $\n"
                            f"📦 <b>Alınan Adet:</b> {self.position_qty:.4f} SOL\n"
                            f"🎯 <b>Hedef Fiyat (TP):</b> {tp_hedef:.2f} $\n"
                            f"🛑 <b>Stop Fiyatı (SL):</b> {sl_hedef:.2f} $\n\n"
                            f"🏦 <b>Kalan Nakit:</b> {self.capital:.2f} $"
                        )
                        send_telegram_message(mesaj)
                        print(f"ALIM YAPILDI! Fiyat: {alim_fiyati:.2f}")

            except Exception as e:
                print(f"Bir hata oluştu: {e}")
                
            # Her 60 saniyede bir piyasayı tara. (Hem fiyatı hızlı takip eder hem yfinance'i yormaz)
            time.sleep(60)

# Botu 1000 Dolar kasa ile Başlat!
canli_bot = LiveCryptoPaperBot(symbol="SOL-USD", capital=1000.0)
canli_bot.run_live()