# Forex + Crypto Signal Bot

Sirf signals deta hai (auto trade nahi). Strategy: EMA20/50 crossover + RSI + ATR stop loss.

## Chalane ka tareeka
    pip install -r requirements.txt
    python signal_bot.py

## Telegram alerts (optional)
1. Telegram par @BotFather se bot banayen, token lein.
2. Apna chat id lein (@userinfobot).
3. Run karne se pehle:
       export TELEGRAM_TOKEN="your_token"
       export TELEGRAM_CHAT_ID="your_chat_id"

Data Yahoo Finance se aata hai, is liye prices Bitunix se thori mukhtalif ho sakti hain.
Order Bitunix app mein khud lagayen. Pehle demo/chhote amount par test karein.
Disclaimer: educational tool, financial advice nahi, profit ki guarantee nahi.

## Dashboard app (phone par kholne ke liye)
1. Ye saari files GitHub repo mein upload karein.
2. share.streamlit.io par GitHub se login karein, New app > repo chunen > Main file: `app.py` > Deploy.
3. Aap ko ek link milega, usay phone ke browser mein kholein (Home screen par add kar sakte hain).
Computer par: `pip install -r requirements.txt` phir `streamlit run app.py`
