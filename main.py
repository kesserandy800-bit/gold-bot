# whatsapp_bot.py - APA MT5 WhatsApp Bot
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from PIL import Image
import pytesseract
import re
import requests
import threading
import time
from datetime import datetime, timezone
import MetaTrader5 as mt5

app = Flask(__name__)

# MT5 Settings
MT5_LOGIN = 12345678
MT5_PASSWORD = "your_password"
MT5_SERVER = "YourBroker-Server"
SYMBOL = "XAUUSD"

LOT = 0.01
RISK_REWARD = 2.0

asia_high = 3646.85
asia_low = 3641.00
last_update = "Not yet"

def connect_mt5():
    if not mt5.initialize(login=MT5_LOGIN, password=MT5_PASSWORD, server=MT5_SERVER):
        print("MT5 connect failed:", mt5.last_error())
        return False
    print("MT5 connected")
    return True

def get_current_price():
    tick = mt5.symbol_info_tick(SYMBOL)
    return tick.bid if tick else None

def update_asia_range():
    global asia_high, asia_low, last_update
    now = datetime.now(timezone.utc)
    if now.hour < 7:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        rates = mt5.copy_rates_range(SYMBOL, mt5.TIMEFRAME_M15, start, now)
        if rates is not None and len(rates) > 0:
            asia_high = max(rates['high'])
            asia_low = min(rates['low'])
            last_update = f"Asia updating - High {asia_high:.2f} Low {asia_low:.2f} at {now.strftime('%H:%M')} GMT"
    else:
        last_update = f"Asia locked - High {asia_high:.2f} Low {asia_low:.2f} at {now.strftime('%H:%M')} GMT"

def auto_update_loop():
    while True:
        update_asia_range()
        time.sleep(15 * 60)

def apa_analyze(price, closed_below, closed_above):
    if closed_below and price < asia_low:
        sl = asia_high
        risk = sl - price
        tp = price - (risk * RISK_REWARD)
        return f"APA SELL\nA: Below Asia Low {asia_low:.2f}\nP: Lot {LOT}, SL {sl:.2f}\nA: Entry {price:.2f}, TP {tp:.2f}\nUpdated: {last_update}"
    if closed_above and price > asia_high:
        sl = asia_low
        risk = price - sl
        tp = price + (risk * RISK_REWARD)
        return f"APA BUY\nA: Above Asia High {asia_high:.2f}\nP: Lot {LOT}, SL {sl:.2f}\nA: Entry {price:.2f}, TP {tp:.2f}\nUpdated: {last_update}"
    return f"APA WAIT\nA: Price {price:.2f} inside {asia_low:.2f} - {asia_high:.2f}\nP: No trade\nA: Wait for 15m CLOSE outside range\nUpdated: {last_update}"

def analyze_chart(image_path):
    text = pytesseract.image_to_string(Image.open(image_path))
    prices = re.findall(r"36\d\d\.\d\d", text)
    if not prices:
        return "Could not read price. Send clearer screenshot."
    price = float(prices[0])
    closed_below = price < asia_low
    closed_above = price > asia_high
    return apa_analyze(price, closed_below, closed_above)

@app.route("/whatsapp", methods=["POST"])
def whatsapp_webhook():
    resp = MessagingResponse()
    msg = resp.message()

    body = request.form.get("Body", "").strip().lower()
    num_media = int(request.form.get("NumMedia", 0))

    if body == "asia":
        price = get_current_price()
        msg.body(f"Asia High: {asia_high:.2f}\nAsia Low: {asia_low:.2f}\nCurrent Price: {price}\n{last_update}")
        return str(resp)

    if num_media > 0:
        media_url = request.form.get("MediaUrl0")
        # Download image from Twilio
        img_data = requests.get(media_url).content
        with open("chart.jpg", "wb") as f:
            f.write(img_data)
        result = analyze_chart("chart.jpg")
        msg.body(result)
        return str(resp)

    msg.body("Send a chart screenshot for APA signal, or send 'asia' for Asia High/Low")
    return str(resp)

if __name__ == "__main__":
    connect_mt5()
    update_asia_range()
    threading.Thread(target=auto_update_loop, daemon=True).start()
    app.run(port=5000)