from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import requests

app = Flask(__name__)

def get_gold_signal():
    try:
        r = requests.get("https://data-asg.gold-api.com/api/XAU/USD", timeout=10)
        price = r.json()["price"]
        url = "https://api.binance.com/api/v3/klines?symbol=PAXGUSDT&interval=15m&limit=50"
        data = requests.get(url, timeout=10).json()
        closes = [float(c[4]) for c in data]
        opens = [float(c[1]) for c in data]
        ma20 = sum(closes[-20:]) / 20
        ma50 = sum(closes[-50:]) / 50
        last_up = closes[-1] > opens[-1]
        if ma20 > ma50 and last_up:
            signal = "🟢 BUY"
            entry = price
            sl = price - 8
            tp = price + 16
            conf = "78%"
        elif ma20 < ma50 and not last_up:
            signal = "🔴 SELL"
            entry = price
            sl = price + 8
            tp = price - 16
            conf = "75%"
        else:
            signal = "🟡 WAIT"
            entry = price
            sl = price
            tp = price
            conf = "50%"
        return f"🏆 GOLD BOT PRO\n\nPrice: ${price:.2f}\nSignal: {signal}\nConfidence: {conf}\n\nEntry: ${entry:.2f}\nSL: ${sl:.2f}\nTP: ${tp:.2f}\n\nType 'signal' again for update"
    except Exception as e:
        return f"⚠️ Error: {e}. Try again in 1 min."

@app.route("/whatsapp", methods=["POST"])
def whatsapp():
    msg = request.form.get("Body", "").strip().lower()
    resp = MessagingResponse()
    if "signal" in msg or "gold" in msg or "hi" in msg or "hello" in msg:
        resp.message(get_gold_signal())
    else:
        resp.message("🏆 GOLD BOT PRO\n\nType *signal* to get Gold BUY/SELL/WAIT\nType *price* for price only")
    return str(resp)

@app.route("/")
def home():
    return "GOLD BOT PRO is running ✅"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
