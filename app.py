from flask import Flask, render_template_string, request, jsonify
import yfinance as yf
import numpy as np
import random
import json
import requests
import os
import time
from datetime import datetime

app = Flask(__name__)

# 🌟 Environment Variable मधून Key
API_KEY = os.getenv('GEMINI_API_KEY')
MEMORY_FILE = 'trade_memory.json'

# 🌟 कॅशे (5 मिनिटे) - ॲप स्मूथ चालण्यासाठी
CACHE = {}
CACHE_TIME = {}

def get_cached(key, fetch_func, ttl=300):
    now = time.time()
    if key in CACHE and (now - CACHE_TIME.get(key, 0)) < ttl:
        return CACHE[key]
    data = fetch_func()
    CACHE[key] = data
    CACHE_TIME[key] = now
    return data

# 🌟 टॉप ३ स्टॉक्स आणि त्यांची स्ट्रॅटेजी
TOP_STOCKS = [
    {"symbol": "RELIANCE.NS", "name": "Reliance", "strategy": "Breakout above ₹2500, SL ₹2450, Target ₹2600"},
    {"symbol": "TCS.NS", "name": "TCS", "strategy": "Pullback to ₹3800 support, SL ₹3750, Target ₹3950"},
    {"symbol": "HDFCBANK.NS", "name": "HDFC Bank", "strategy": "Momentum buy above ₹1700, SL ₹1670, Target ₹1760"}
]

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {"total_signals": 0, "successful_calls": 0, "strategy_notes": ["सुरुवातीची तयारी चालू आहे..."]}

def save_memory(memory):
    try:
        with open(MEMORY_FILE, 'w') as f:
            json.dump(memory, f, indent=4)
    except:
        pass

def fetch_stock_data(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="5d", interval="1h")
        if data.empty or len(data) < 20:
            return None
        prices = data['Close'].values
        volumes = data['Volume'].values
        current_price = round(prices[-1], 2)
        momentum = prices[-1] - prices[-5]
        deltas = np.diff(prices[-15:])
        up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
        down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
        rsi = 100 - (100 / (1 + (up/down)))
        macd = "Bullish" if np.mean(prices[-12:]) > np.mean(prices[-26:]) else "Bearish"
        st = "BUY" if momentum > 0 else "SELL"
        vol = "High" if volumes[-1] > np.mean(volumes[-20:]) * 1.5 else "Normal"
        score = 0
        if momentum > 0: score += 1
        else: score -= 1
        if rsi < 30: score += 1
        elif rsi > 70: score -= 1
        if macd == "Bullish": score += 1
        else: score -= 1
        if vol == "High": score += 1
        if score >= 2: sig = "STRONG BUY 🚀"
        elif score == 1: sig = "BUY 📈"
        elif score <= -2: sig = "STRONG SELL 🔻"
        elif score == -1: sig = "SELL 📉"
        else: sig = "WAIT ⏸️"
        strategy = next((s['strategy'] for s in TOP_STOCKS if s['symbol'] == symbol), "स्ट्रॅटेजी लोड होत आहे...")
        return {
            "symbol": symbol, "price": current_price, "score": score,
            "rsi": round(rsi, 1), "macd": macd, "st": st, "vol": vol,
            "signal": sig, "strategy": strategy,
            "chart_data": [round(p, 2) for p in prices[-10:]]
        }
    except:
        return None

def get_top_3():
    results = []
    memory = load_memory()
    for stock in TOP_STOCKS:
        data = get_cached(stock['symbol'], lambda s=stock['symbol']: fetch_stock_data(s), ttl=300)
        if data:
            data['name'] = stock['name']
            results.append(data)
    if results:
        top_pick = results[0]
        memory['total_signals'] = memory.get('total_signals', 0) + 1
        if top_pick['score'] > 0:
            memory['successful_calls'] = memory.get('successful_calls', 0) + 1
            memory['strategy_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} वर BUY सिग्नल यशस्वी.")
        else:
            memory['strategy_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} मध्ये WAIT सिग्नल.")
        memory['strategy_notes'] = memory['strategy_notes'][-5:]
        save_memory(memory)
    if not results:
        return [{"symbol": "RELIANCE.NS", "name": "Reliance", "price": 2500.0, "score": 0, "signal": "WAIT ⏸️", "strategy": "डेटा लोड होत आहे...", "chart_data": [2500]*10}]
    return results

def get_market_data(symbol):
    data = get_cached(symbol, lambda s=symbol: fetch_stock_data(s), ttl=300)
    if not data:
        return 100.0, 0, "WAIT ⏸️", "wait-signal", 50.0, "N/A", "N/A", "N/A", [100.0]*10
    return data['price'], data['score'], data['signal'], ("buy-signal" if "BUY" in data['signal'] else ("sell-signal" if "SELL" in data['signal'] else "wait-signal")), data['rsi'], data['st'], data['macd'], data['vol'], data['chart_data']

def calculate_targets(price, signal):
    if "BUY" in signal: return round(price * 1.02, 2), round(price * 0.99, 2)
    elif "SELL" in signal: return round(price * 0.98, 2), round(price * 1.01, 2)
    else: return price, price

def get_index_data(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="1d", interval="5m")
        if data.empty: return "N/A"
        return str(round(data['Close'].iloc[-1], 2))
    except: return "N/A"

TRADING_QUOTES = ["नियम १: २% पेक्षा जास्त रिस्क घेऊ नका.", "नियम २: Stop-Loss लावल्याशिवाय ट्रेड करू नका.", "नियम ३: भावनांना बळी पडू नका."]

# 🌟 चॅट रूट (फास्ट + रिट्राय)
@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    msg = data.get('message', '')
    if not API_KEY:
     url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={API_KEY}"   return jsonify({"error": "API Key नाही"})
    
    payload = {
        "contents": [{"parts": [{"text": msg}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 300}
    }
    for attempt in range(3):
        try:
            res = requests.post(url, json=payload, timeout=15)
            if res.status_code == 200:
                res_data = res.json()
                if 'candidates' in res_data and len(res_data['candidates']) > 0:
                    parts = res_data['candidates'][0].get('content', {}).get('parts', [])
                    if parts and 'text' in parts[0]:
                        return jsonify({"reply": parts[0]['text']})
            elif res.status_code == 503 and attempt < 2:
                time.sleep(2)
                continue
        except:
            if attempt < 2:
                time.sleep(2)
                continue
            return jsonify({"error": "सर्व्हर व्यस्त. पुन्हा प्रयत्न करा."})
    return jsonify({"error": "AI ने उत्तर दिलं नाही."})

@app.route('/data', methods=['GET'])
def get_data():
    symbol = request.args.get('symbol', 'RELIANCE.NS')
    price, score, signal, signal_class, rsi, st, macd, vol, chart_data = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    return jsonify({"symbol": symbol, "price": price, "score": score, "signal": signal, "target": target, "stop_loss": stop_loss, "rsi": rsi, "st": st, "macd": macd, "vol": vol, "chart_data": chart_data})

@app.route('/', methods=['GET', 'POST'])
def home():
    symbol = 'RELIANCE.NS'
    price, score, signal, signal_class, rsi, st, macd, vol, chart_data = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    top_stocks = get_top_3()
    nifty = get_cached("NIFTY", lambda: get_index_data("^NSEI"))
    banknifty = get_cached("BANKNIFTY", lambda: get_index_data("^NSEBANK"))
    sensex = get_cached("SENSEX", lambda: get_index_data("^BSESN"))
    memory = load_memory()
    total = max(memory.get('total_signals', 1), 1)
    win_rate = round((memory.get('successful_calls', 0) / total) * 100, 1)
    last_learning = memory.get('strategy_notes', ["सुरुवातीची तयारी चालू आहे..."])[-1]
    return render_template_string(HTML_TEMPLATE, price=price, score=score, signal=signal, signal_class=signal_class,
                                  symbol=symbol, quote=random.choice(TRADING_QUOTES), target=target, stop_loss=stop_loss,
                                  top_stocks=top_stocks, top_stocks_json=json.dumps(top_stocks),
                                  rsi_val=rsi, st_val=st, macd_val=macd, vol_val=vol,
                                  nifty=nifty, banknifty=banknifty, sensex=sensex,
                                  chart_data=json.dumps(chart_data),
                                  memory=memory, win_rate=win_rate, last_learning=last_learning)

# 🌟 HTML TEMPLATE (तुमचा आधीचा स्मूथ डिझाईन)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>VARDAN 2.0</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
body{background:#071633;color:#eef4ff;font-family:sans-serif;margin:0;padding:15px;padding-bottom:100px}
.card{background:#11295c;border:1px solid #2a4a8c;border-radius:12px;padding:12px;margin-bottom:10px}
.live-bar{display:flex;justify-content:space-around;background:#0d2250;padding:8px;font-size:12px;border-radius:8px;margin-bottom:10px}
.green{color:#10B981}.red{color:#EF4444}.org{color:#ff8a1f}
button{background:#ff8a1f;color:#000;border:0;border-radius:20px;padding:10px 20px;font-weight:bold;cursor:pointer}
input{background:#071633;color:#fff;border:1px solid #2a4a8c;border-radius:20px;padding:10px;width:70%}
#log{max-height:200px;overflow-y:auto;border-top:1px solid #2a4a8c;padding-top:10px}
.strategy{font-size:12px;color:#6fb1ff;margin-top:5px}
</style>
</head>
<body>
<div class="live-bar">
  <div>NIFTY<br><b>{{ nifty }}</b></div>
  <div>BANKNIFTY<br><b>{{ banknifty }}</b></div>
  <div>SENSEX<br><b>{{ sensex }}</b></div>
</div>
<div class="card">
  <h3>🏆 टॉप ३ गोल्डन चान्स</h3>
  {% for s in top_stocks %}
  <div style="border-bottom:1px solid #2a4a8c;padding:8px 0">
    <b>{{ loop.index }}. {{ s.name }}</b> - ₹{{ s.price }}
    <span class="{{ 'green' if s.score > 0 else 'red' }}">(Score: {{ s.score }})</span>
    <div class="strategy">स्ट्रॅटेजी: {{ s.strategy }}</div>
  </div>
  {% endfor %}
</div>
<div class="card">
  <h3>💬 VARDAN AI</h3>
  <div id="log"><div>Hello Boss! काय विचारताय?</div></div>
  <div style="margin-top:10px;display:flex;gap:5px">
    <input id="in" placeholder="बॉस, काय विचारताय?">
    <button onclick="send()">➤</button>
  </div>
</div>
<script>
async function send() {
  const input = document.getElementById('in');
  const msg = input.value.trim();
  if(!msg) return;
  const log = document.getElementById('log');
  log.innerHTML += '<div><b>तू:</b> ' + msg + '</div>';
  input.value = '';
  log.scrollTop = log.scrollHeight;
  try {
    const res = await fetch('/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message: msg})});
    const data = await res.json();
    log.innerHTML += '<div><b>VARDAN:</b> ' + (data.reply || data.error || 'उत्तर नाही') + '</div>';
    log.scrollTop = log.scrollHeight;
  } catch(e) {
    log.innerHTML += '<div style="color:red">कनेक्शन एरर</div>';
  }
}
</script>
</body>
</html>
"""

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
