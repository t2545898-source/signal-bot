"""
Forex + Crypto Signal Bot (signals only, NO auto trading).
Strategy: EMA20/EMA50 crossover + RSI filter, ATR-based Stop Loss / Take Profit.
Educational tool. Not financial advice. No profit guarantee.
"""
import os
import time
import requests
import pandas as pd
import yfinance as yf

# ---------- SETTINGS (yahan change karein) ----------
SYMBOLS = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "AUDJPY": "AUDJPY=X",
    "XAUUSD": "GC=F",
    "BTCUSDT": "BTC-USD",
    "ETHUSDT": "ETH-USD",
}
INTERVAL = "15m"        # 5m, 15m, 30m, 1h
PERIOD = "5d"
CHECK_EVERY_SEC = 300   # har 5 minute baad check
ATR_MULT = 1.5          # stop loss = 1.5 x ATR
RISK_REWARD = 2.0       # take profit = 2 x risk
# Telegram (optional): environment variables
TG_TOKEN = os.getenv("TELEGRAM_TOKEN")
TG_CHAT = os.getenv("TELEGRAM_CHAT_ID")
# -----------------------------------------------------


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ema20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["ema50"] = df["Close"].ewm(span=50, adjust=False).mean()
    delta = df["Close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rs = gain / loss.replace(0, 1e-12)
    df["rsi"] = 100 - 100 / (1 + rs)
    tr = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - df["Close"].shift()).abs(),
            (df["Low"] - df["Close"].shift()).abs(),
        ],
        axis=1,
    ).max(axis=1)
    df["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    return df


def analyze(df: pd.DataFrame):
    """Last CLOSED candle check karta hai. Signal dict ya None return karta hai."""
    df = add_indicators(df).dropna()
    if len(df) < 60:
        return None
    prev, last = df.iloc[-3], df.iloc[-2]  # -1 abhi ban rahi candle hai
    crossed_up = prev["ema20"] <= prev["ema50"] and last["ema20"] > last["ema50"]
    crossed_dn = prev["ema20"] >= prev["ema50"] and last["ema20"] < last["ema50"]
    price, atr, rsi = float(last["Close"]), float(last["atr"]), float(last["rsi"])
    risk = atr * ATR_MULT
    if crossed_up and 50 <= rsi <= 70:
        side, sl, tp = "BUY", price - risk, price + risk * RISK_REWARD
    elif crossed_dn and 30 <= rsi <= 50:
        side, sl, tp = "SELL", price + risk, price - risk * RISK_REWARD
    else:
        return None
    return {
        "side": side,
        "entry": price,
        "sl": sl,
        "tp": tp,
        "rsi": rsi,
        "sl_pct": abs(price - sl) / price * 100,
        "time": df.index[-2],
    }


def fetch(ticker: str) -> pd.DataFrame:
    df = yf.download(ticker, period=PERIOD, interval=INTERVAL,
                     progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def notify(text: str):
    print(text, flush=True)
    if TG_TOKEN and TG_CHAT:
        try:
            requests.post(
                f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                data={"chat_id": TG_CHAT, "text": text},
                timeout=15,
            )
        except Exception as e:
            print("Telegram error:", e)


def main():
    last_sent = {}
    notify(f"Signal bot started ({INTERVAL}). Pairs: {', '.join(SYMBOLS)}")
    while True:
        for name, ticker in SYMBOLS.items():
            try:
                sig = analyze(fetch(ticker))
                if sig and last_sent.get(name) != sig["time"]:
                    last_sent[name] = sig["time"]
                    notify(
                        f"{'🟢' if sig['side']=='BUY' else '🔴'} {name} {sig['side']} ({INTERVAL})\n"
                        f"Entry: {sig['entry']:.5f}\n"
                        f"Stop Loss: {sig['sl']:.5f} ({sig['sl_pct']:.2f}% door)\n"
                        f"Take Profit: {sig['tp']:.5f}\n"
                        f"RSI: {sig['rsi']:.0f}\n"
                        f"Risk: apne balance ka sirf 1-2% rakhein. Guarantee nahi."
                    )
            except Exception as e:
                print(f"{name} error: {e}")
        time.sleep(CHECK_EVERY_SEC)


if __name__ == "__main__":
    main()
