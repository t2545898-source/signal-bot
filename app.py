"""Signal Dashboard (Streamlit). Sirf signals + analysis, auto trade nahi."""
import pandas as pd
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import signal_bot as sb

st.set_page_config(page_title="Signal Dashboard", page_icon="📈", layout="centered")
st.title("📈 Signal Dashboard")
st.caption("Forex + Gold + Crypto | EMA20/50 + RSI + ATR | Educational, guarantee nahi")

PERIODS = {"5m": "2d", "15m": "5d", "30m": "5d", "1h": "30d"}

with st.sidebar:
    st.header("Settings")
    interval = st.selectbox("Timeframe", list(PERIODS), index=1)
    pair = st.selectbox("Chart ke liye pair", list(sb.SYMBOLS))
    balance = st.number_input("Mera balance (USDT)", min_value=1.0, value=10.0, step=1.0)
    risk_pct = st.slider("Har trade mein risk %", 0.5, 5.0, 1.0, 0.5)
    if st.button("🔄 Refresh"):
        st.cache_data.clear()


@st.cache_data(ttl=60)
def load(ticker: str, interval: str) -> pd.DataFrame:
    df = yf.download(ticker, period=PERIODS[interval], interval=interval,
                     progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def recent_signal(df: pd.DataFrame, n: int = 12):
    for k in range(len(df), max(len(df) - n, 60), -1):
        sig = sb.analyze(df.iloc[:k])
        if sig:
            return sig
    return None


# ---------- Overview ----------
rows, data = [], {}
with st.spinner("Market data load ho raha hai..."):
    for name, ticker in sb.SYMBOLS.items():
        try:
            df = load(ticker, interval)
            d = sb.add_indicators(df).dropna()
            last = d.iloc[-2]
            sig = recent_signal(df)
            data[name] = (df, sig)
            rows.append({
                "Pair": name,
                "Price": round(float(last["Close"]), 5),
                "Trend": "⬆️ Up" if last["ema20"] > last["ema50"] else "⬇️ Down",
                "RSI": round(float(last["rsi"]), 0),
                "Signal": (("🟢 BUY" if sig["side"] == "BUY" else "🔴 SELL") if sig else "—"),
            })
        except Exception:
            rows.append({"Pair": name, "Price": None, "Trend": "no data", "RSI": None, "Signal": "—"})

st.subheader("Sab pairs")
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

# ---------- Selected pair ----------
st.subheader(f"{pair} ({interval})")
if pair in data:
    df, sig = data[pair]
    if sig:
        color = "green" if sig["side"] == "BUY" else "red"
        st.markdown(f"### :{color}[{sig['side']}] signal  \n"
                    f"Waqt: {sig['time']}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Entry", f"{sig['entry']:.5f}")
        c2.metric("Stop Loss", f"{sig['sl']:.5f}")
        c3.metric("Take Profit", f"{sig['tp']:.5f}")

        risk_amt = balance * risk_pct / 100
        notional = risk_amt / (sig["sl_pct"] / 100)
        lev = notional / balance
        st.info(f"Agar SL lage to nuqsan ≈ **{risk_amt:.2f} USDT** ({risk_pct}%). "
                f"Position size ≈ **{notional:.1f} USDT**, leverage ≈ **{lev:.1f}x**.")
        if lev > 10:
            st.warning("Leverage bohat zyada hai. Risk % kam karein ya is trade ko skip karein.")
    else:
        st.write("Abhi koi taza signal nahi. Intezar karein, zabardasti trade na lein.")

    d = sb.add_indicators(df).dropna().tail(120)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"],
                                   low=d["Low"], close=d["Close"], name="Price"))
    fig.add_scatter(x=d.index, y=d["ema20"], name="EMA20", line=dict(width=1.5))
    fig.add_scatter(x=d.index, y=d["ema50"], name="EMA50", line=dict(width=1.5))
    if sig:
        fig.add_hline(y=sig["entry"], line_dash="dot", annotation_text="Entry")
        fig.add_hline(y=sig["sl"], line_color="red", annotation_text="SL")
        fig.add_hline(y=sig["tp"], line_color="green", annotation_text="TP")
    fig.update_layout(height=420, xaxis_rangeslider_visible=False,
                      margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")
else:
    st.error("Is pair ka data nahi mila.")

st.caption("Data Yahoo Finance se (thora delay), Bitunix se prices mukhtalif ho sakti hain. "
           "Order Bitunix app mein khud lagayen. Financial advice nahi.")
