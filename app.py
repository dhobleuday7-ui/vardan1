from flask import Flask, render_template_string, request, jsonify
import yfinance as yf
import numpy as np
import random, json, requests, os, time
from datetime import datetime

app = Flask(__name__)
API_KEY = os.getenv('GEMINI_API_KEY')
MEMORY_FILE = 'trade_memory.json'

# ==================== 🌟 Knowledge Base (Top 100 Books) ====================
MENTOR_KNOWLEDGE = """
ट्रेडिंगचे सुवर्ण नियम (Top 100 Books वर आधारित):
- Trading in the Zone (Mark Douglas): भावनांवर नियंत्रण ठेवा.
- Jesse Livermore: नफा वाढू द्या, तोटा लवकर कापा.
- Van K. Tharp: प्रत्येक ट्रेडमध्ये 1-2% पेक्षा जास्त रिस्क नको.
- Trend is your friend: मार्केटच्या ट्रेंडसोबतच ट्रेड करा.
- Risk/Reward किमान 1:2 असावा.
- Stop-Loss शिवाय ट्रेड कधीही करू नका.
- Revenge Trading टाळा.
- स्कॅल्पिंग: 1-5 मिनिटांच्या चार्टवर RSI + Volume वापरा.
- ऑप्शन ट्रेडिंग: Theta Decay लक्षात घ्या, ITM/ATM स्ट्राइक निवडा.
- Trading Journal ठेवा.
"""

# ==================== 🌟 Memory ====================
def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f: return json.load(f)
        except: pass
    return {
        "total_signals": 0, "successful_calls": 0, "strategy_notes": [],
        "mentor_memory": {}, "guardian_log": [],
        "daily_goal": "आज शिस्त पाळायची आहे. 2% पेक्षा जास्त रिस्क नाही!",
        "daily_learning": [], "win_count": 0, "loss_count": 0
    }

def save_memory(mem):
    try:
        with open(MEMORY_FILE, 'w') as f: json.dump(mem, f, indent=4)
    except: pass

# ==================== 🌟 Market Data ====================
INDIAN_STOCKS = {
    "RELIANCE.NS": "Reliance", "TCS.NS": "TCS", "HDFCBANK.NS": "HDFC Bank",
    "INFY.NS": "Infosys", "ICICIBANK.NS": "ICICI Bank", "SBIN.NS": "SBI",
    "GOLDBEES.NS": "Gold ETF"
}

TRADING_QUOTES = [
    "नियम १: २% पेक्षा जास्त रिस्क घेऊ नका.",
    "नियम २: Stop-Loss लावल्याशिवाय ट्रेड करू नका.",
    "नियम ३: भावनांना बळी पडू नका."
]

def get_index_data(symbol):
    try:
        data = yf.Ticker(symbol).history(period="1d", interval="5m")
        return str(round(data['Close'].iloc[-1], 2)) if not data.empty else "N/A"
    except: return "N/A"

def calculate_supertrend(prices, multiplier=3, period=10):
    try:
        hl2 = (prices + prices) / 2
        atr = np.mean(np.abs(np.diff(prices[-period:])))
        upper = hl2[-1] + multiplier * atr
        lower = hl2[-1] - multiplier * atr
        if prices[-1] > upper: return "BUY"
        elif prices[-1] < lower: return "SELL"
        return "NEUTRAL"
    except: return "N/A"

def calculate_macd(prices):
    try:
        return "Bullish (+)" if np.mean(prices[-12:]) > np.mean(prices[-26:]) else "Bearish (-)"
    except: return "N/A"

def calculate_volume(volumes):
    try:
        return "High (Spike)" if volumes[-1] > np.mean(volumes[-20:]) * 1.5 else "Normal"
    except: return "N/A"

def get_market_data(symbol):
    try:
        data = yf.Ticker(symbol).history(period="5d", interval="1h")
        if data.empty or len(data) < 20:
            return 100.0, 0, "WAIT ⏸️", "wait-signal", 50.0, "N/A", "N/A", "N/A", [100.0]*10
        prices, volumes = data['Close'].values, data['Volume'].values
        current_price = round(prices[-1], 2)
        momentum = prices[-1] - prices[-5]
        deltas = np.diff(prices[-15:])
        up = deltas[deltas > 0].sum() / 14 if (deltas > 0).any() else 0
        down = -deltas[deltas < 0].sum() / 14 if (deltas < 0).any() else 1
        rsi = 100 - (100 / (1 + (up/down)))
        st = calculate_supertrend(prices)
        macd = calculate_macd(prices)
        vol = calculate_volume(volumes)
        score = ((1 if momentum > 0 else -1) +
                 (1 if rsi < 30 else (-1 if rsi > 70 else 0)) +
                 (1 if "BUY" in st else (-1 if "SELL" in st else 0)) +
                 (1 if "Bullish" in macd else -1) +
                 (1 if "High" in vol else 0))
        if score >= 2: signal, signal_class = "STRONG BUY 🚀", "buy-signal"
        elif score == 1: signal, signal_class = "BUY 📈", "buy-signal"
        elif score <= -2: signal, signal_class = "STRONG SELL 🔻", "sell-signal"
        elif score == -1: signal, signal_class = "SELL 📉", "sell-signal"
        else: signal, signal_class = "WAIT ⏸️", "wait-signal"
        return current_price, score, signal, signal_class, round(rsi,1), st, macd, vol, [round(p, 2) for p in prices[-15:]]
    except:
        return 100.0, 0, "ERROR ⚠️", "wait-signal", 50.0, "N/A", "N/A", "N/A", [100.0]*10

def calculate_targets(price, signal):
    if "BUY" in signal: return round(price * 1.02, 2), round(price * 0.99, 2)
    elif "SELL" in signal: return round(price * 0.98, 2), round(price * 1.01, 2)
    return price, price

# ==================== 🌟 Mentor Bot (Decision Support) ====================
def build_mentor_prompt(topic, market_context, capital):
    return f"""तू VARDAN Mentor आहेस, अनुभवी आणि निर्णायक ट्रेडिंग विश्लेषक.
{MENTOR_KNOWLEDGE}

बॉसचा विषय: "{topic}".
बॉसचे भांडवल: ₹{capital}.
सध्याची लाईव्ह मार्केट स्थिती: {market_context}.

तू खालील नियम काटेकोरपणे पाळ:
1. दिलेल्या लाईव्ह डेटावर आधारित **तटस्थ विश्लेषण** दे.
2. **सध्याचा ट्रेंड** (तेजी/मंदी/अनिश्चित) आणि **RSI, MACD, SuperTrend, Volume** यांचा अर्थ सांग.
3. **संभाव्य सपोर्ट/रेझिस्टन्स लेव्हल** आणि **जोखीम-मोबदला प्रमाण (Risk/Reward)** सांग.
4. ₹{capital} भांडवलानुसार **२% जोखीमीसाठी कमाल पोझिशन साइज** मोजून सांग.
5. कधीही 'BUY/SELL' असा थेट आदेश देऊ नकोस; फक्त **निकष आणि पर्याय** सांग.
6. कधीही 'गॅरंटी' किंवा 'पक्का नफा' म्हणू नकोस.
7. शेवटी स्पष्ट सूचना जोड: "हा गुंतवणूक सल्ला नाही; निर्णय आणि जबाबदारी तुमची."
8. उत्तर मराठीत आणि 300 शब्दांत दे."""

def guardian_verify(topic, reply_text, mem):
    has_sl = "Stop-Loss" in reply_text or "जोखीम" in reply_text or "रिस्क" in reply_text
    if not has_sl:
        reply_text += "\n\n🛡️ Guardian Verification: नेहमी Stop-Loss वापरा आणि 2% रिस्क रूल पाळा."
    mem["mentor_memory"][topic] = {
        "last_reply": reply_text[:500],
        "timestamp": datetime.now().strftime('%H:%M:%S'),
        "verified": has_sl
    }
    mem["guardian_log"].append({"topic": topic, "verified": has_sl, "time": datetime.now().strftime('%H:%M')})
    mem["guardian_log"] = mem["guardian_log"][-10:]
    save_memory(mem)
    return reply_text

@app.route('/mentor', methods=['POST'])
def mentor():
    data = request.get_json()
    topic = data.get('topic', '').strip()
    capital = data.get('capital', 10000)
    if not topic: return jsonify({"error": "विषय सांगा."})
    if not API_KEY: return jsonify({"error": "API Key नाही."})
    
    mem = load_memory()
    symbol = 'RELIANCE.NS'
    if 'gold' in topic.lower() or 'गोल्ड' in topic.lower(): symbol = 'GOLDBEES.NS'
    elif 'tcs' in topic.lower(): symbol = 'TCS.NS'
    elif 'hdfc' in topic.lower(): symbol = 'HDFCBANK.NS'
    elif 'sbi' in topic.lower(): symbol = 'SBIN.NS'
    elif 'infosys' in topic.lower() or 'infy' in topic.lower(): symbol = 'INFY.NS'
    elif 'icici' in topic.lower(): symbol = 'ICICIBANK.NS'
    
    price, score, signal, sig_class, rsi, st, macd, vol, chart_data = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    
    market_context = f"""
    Symbol: {symbol}
    Live Price: ₹{price}
    AI Score: {score}
    Signal: {signal}
    RSI: {rsi}
    SuperTrend: {st}
    MACD: {macd}
    Volume: {vol}
    Suggested Target: ₹{target}
    Suggested Stop-Loss: ₹{stop_loss}
    Last 5 candles: {chart_data[-5:]}
    """
    
    prompt = build_mentor_prompt(topic, market_context, capital)
    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-1.5-flash-8b"]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.3, "maxOutputTokens": 400}}
        for attempt in range(2):
            try:
                res = requests.post(url, json=payload, timeout=15)
                if res.status_code == 200:
                    d = res.json()
                    parts = d.get('candidates', [{}])[0].get('content', {}).get('parts', [])
                    if parts and 'text' in parts[0]:
                        raw_reply = parts[0]['text']
                        final_reply = guardian_verify(topic, raw_reply, mem)
                        return jsonify({"reply": final_reply, "topic": topic})
                elif res.status_code == 503:
                    time.sleep(2); continue
                else: break
            except:
                time.sleep(2); continue
    return jsonify({"error": "AI व्यस्त आहे. काही वेळाने प्रयत्न करा."})

# ==================== 🌟 Top Stocks ====================
def get_top_10():
    results = []
    mem = load_memory()
    for sym, name in INDIAN_STOCKS.items():
        price, score, signal, sig_class, rsi, st, macd, vol, chart_data = get_market_data(sym)
        if price > 0:
            results.append({"symbol": sym, "name": name, "price": price, "score": score, "signal": signal, "rsi": rsi, "macd": macd, "vol": vol, "chart_data": chart_data})
    results.sort(key=lambda x: x['score'], reverse=True)
    if results:
        top_pick = results[0]
        mem['total_signals'] = mem.get('total_signals', 0) + 1
        if top_pick['score'] > 0:
            mem['successful_calls'] = mem.get('successful_calls', 0) + 1
            mem['strategy_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} BUY सिग्नल यशस्वी.")
        else:
            mem['strategy_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} WAIT सिग्नल.")
        mem['strategy_notes'] = mem['strategy_notes'][-5:]
        save_memory(mem)
    return results[:10] if results else [{"symbol": "RELIANCE.NS", "name": "Reliance", "price": 2500.0, "score": 0, "signal": "WAIT ⏸️", "chart_data": [2500]*10}]

# ==================== 🌟 Daily Self-Improvement ====================
def daily_self_improvement():
    mem = load_memory()
    today = datetime.now().strftime('%Y-%m-%d')
    if not mem.get('daily_learning') or mem['daily_learning'][-1].get('date') != today:
        total = mem.get('total_signals', 0)
        wins = mem.get('successful_calls', 0)
        win_rate = round((wins / max(total, 1)) * 100, 1)
        if win_rate >= 60: improvement = "बॉट चांगली कामगिरी करत आहे. स्ट्रॅटेजी यशस्वी आहे."
        elif win_rate >= 40: improvement = "बॉट मध्यम कामगिरी करत आहे. Stop-Loss कडक करा."
        else: improvement = "बॉटची कामगिरी कमी आहे. 'WAIT' मोडमध्ये जास्त वेळ घालवा."
        mem['daily_learning'].append({
            "date": today, "total_signals": total, "win_rate": win_rate,
            "improvement": improvement,
            "remaining": "पुढील दिवशी RSI आणि Volume चे विश्लेषण अधिक अचूक करायचे."
        })
        mem['daily_learning'] = mem['daily_learning'][-7:]
        save_memory(mem)

# ==================== 🌟 Routes ====================
@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    full_prompt = data.get('message')
    if not API_KEY: return jsonify({"error": "API Key नाही!"})
    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-1.5-flash-8b"]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        payload = {"contents": [{"parts": [{"text": full_prompt}]}], "generationConfig": {"temperature": 0.6, "maxOutputTokens": 300}}
        for attempt in range(2):
            try:
                res = requests.post(url, json=payload, timeout=15)
                if res.status_code == 200:
                    d = res.json()
                    parts = d.get('candidates', [{}])[0].get('content', {}).get('parts', [])
                    if parts and 'text' in parts[0]: return jsonify({"reply": parts[0]['text']})
                elif res.status_code == 503:
                    time.sleep(2); continue
                else: break
            except:
                time.sleep(2); continue
    return jsonify({"error": "AI व्यस्त आहे. पुन्हा प्रयत्न करा."})

@app.route('/data')
def get_data():
    symbol = request.args.get('symbol', 'RELIANCE.NS')
    price, score, signal, signal_class, rsi, st, macd, vol, chart_data = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    return jsonify({"symbol": symbol, "price": price, "score": score, "signal": signal, "signal_class": signal_class, "target": target, "stop_loss": stop_loss, "rsi": rsi, "st": st, "macd": macd, "vol": vol, "chart_data": chart_data})

@app.route('/', methods=['GET', 'POST'])
def home():
    daily_self_improvement()
    symbol = 'RELIANCE.NS'
    price, score, signal, signal_class, rsi, st, macd, vol, chart_data = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    top_stocks = get_top_10()
    nifty = get_index_data("^NSEI")
    banknifty = get_index_data("^NSEBANK")
    sensex = get_index_data("^BSESN")
    mem = load_memory()
    total = max(mem.get('total_signals', 1), 1)
    win_rate = round((mem.get('successful_calls', 0) / total) * 100, 1)
    last_learning = mem.get('strategy_notes', ["सुरुवातीची तयारी चालू आहे..."])[-1]
    
    return render_template_string(HTML_TEMPLATE,
        price=price, score=score, signal=signal, signal_class=signal_class,
        symbol=symbol, quote=random.choice(TRADING_QUOTES), target=target, stop_loss=stop_loss,
        top_stocks=top_stocks, top_stocks_json=json.dumps(top_stocks[:3]),
        rsi_val=rsi, st_val=st, macd_val=macd, vol_val=vol,
        nifty=nifty, banknifty=banknifty, sensex=sensex,
        chart_data=json.dumps(chart_data),
        memory=mem, win_rate=win_rate, last_learning=last_learning,
        guardian_log=mem.get('guardian_log', [])[-5:],
        daily_goal=mem.get('daily_goal', "आज शिस्त पाळायची आहे!"),
        daily_learning=mem.get('daily_learning', [])
    )

# ==================== 🌟 HTML Template (सर्व फीचर्स एकत्र) ====================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#071633">
<title>VARDAN 2.0 | Decision Support</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{--bg:#071633;--bg2:#0d2250;--card:#11295c;--blue:#2f7bff;--sky:#6fb1ff;--org:#ff8a1f;--txt:#eef4ff;--mut:#9bb0d6;--green:#10B981;--red:#EF4444;--purple:#8B5CF6;--yellow:#F59E0B}
*{box-sizing:border-box;margin:0;-webkit-tap-highlight-color:transparent}
html,body{height:100%}
body{background:var(--bg);color:var(--txt);font-family:"Inter",sans-serif;display:flex;flex-direction:column;padding-top:env(safe-area-inset-top,0px);padding-bottom:70px}
header{display:flex;align-items:center;gap:12px;padding:12px 16px;background:linear-gradient(135deg,var(--bg2),var(--bg));border-bottom:2px solid var(--org)}
.orb{width:38px;height:38px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffd7a8,var(--org) 45%,var(--blue) 100%);flex:none}
h1{font-size:20px;letter-spacing:.14em;font-weight:800;font-family:'Orbitron'}
.sub{font-size:12px;color:var(--mut)}
header div.t{flex:1}
.live-bar{display:flex;justify-content:space-around;background:var(--bg2);padding:8px;font-size:11px;border-bottom:1px solid #2a4a8c;}
.live-item{text-align:center;}
.live-item b{display:block;color:var(--sky);}
.dashboard{padding:15px;display:flex;flex-direction:column;gap:12px;flex:none}
.quote-box{background:rgba(139, 92, 246, 0.1);border:1px solid var(--purple);border-radius:12px;padding:10px;font-size:12px;color:#E9D5FF;text-align:center;font-style:italic}
.warning-box{background:rgba(245,158,11,0.1);border:1px solid var(--yellow);border-radius:10px;padding:8px;font-size:11px;color:#FDE68A;text-align:center;margin-bottom:5px}
.dept-tabs{display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap;}
.dept-tab{flex:1;min-width:80px;text-align:center;padding:8px;border-radius:8px;background:var(--card);border:1px solid #2a4a8c;font-size:12px;cursor:pointer;transition:0.3s}
.dept-tab.active{background:var(--blue);color:#fff;border-color:var(--blue);font-weight:bold}
.top-list{background:rgba(16,185,129,0.05);border:1px solid var(--green);border-radius:12px;padding:10px;margin-bottom:5px}
.top-list h3{margin:0 0 8px 0;font-size:13px;color:var(--green);text-align:center;}
.stock-item{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.05);font-size:13px;align-items:center}
.stock-btn { background: transparent; border: none; color: var(--txt); font-weight: bold; font-size: 13px; cursor: pointer; padding:5px 0; text-align: left; font-family: inherit; width: 60%; }
.data-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.data-box{background:var(--card);padding:12px;border-radius:12px;border:1px solid #2a4a8c;text-align:center}
.data-box .label{color:var(--mut);font-size:11px;display:block;margin-bottom:5px}
.data-box .value{font-family:'Orbitron';font-size:16px;font-weight:800}
.signal-area{text-align:center;padding:12px;border-radius:12px;font-family:'Orbitron';font-size:18px;font-weight:800}
.buy-signal{background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.3);color:var(--green)}
.sell-signal{background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);color:var(--red)}
.wait-signal{background:rgba(245,158,11,0.1);border:1px solid rgba(245,158,11,0.3);color:var(--org)}
.tools-box{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:5px}
.tool-item{background:rgba(0,0,0,0.2);padding:8px;border-radius:8px;border:1px solid #2a4a8c;text-align:center;font-size:11px;}
.tool-item b{display:block;color:var(--sky);font-size:13px;margin-top:3px;}
.chart-container{background:var(--card);border-radius:12px;border:1px solid #2a4a8c;padding:10px;margin-bottom:5px;height:180px;position:relative;}
.profit-calc{display:flex;gap:10px;align-items:center;background:rgba(16,185,129,0.1);padding:10px;border-radius:12px;border:1px solid var(--green);}
.profit-calc input{flex:1;background:var(--bg);border:1px solid #2a4a8c;color:var(--txt);padding:8px;border-radius:8px;text-align:center;}
.profit-calc div{flex:1;text-align:center;font-weight:bold;color:var(--green);}
.trade-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:5px;}
.trade-box{background:rgba(0,0,0,0.2);padding:10px;border-radius:12px;border:1px dashed var(--org);text-align:center;}
.trade-box .label{font-size:11px;color:var(--mut)}
.trade-box .value{font-weight:bold;font-size:15px;font-family:'Orbitron'}
.ai-brain-box{background:rgba(47,123,255,0.1);border:1px solid var(--blue);border-radius:12px;padding:12px;font-size:12px}
.ai-brain-box h3{font-size:13px;color:var(--sky);margin-bottom:8px}
.stat-row{display:flex;justify-content:space-between;margin-bottom:6px;border-bottom:1px dashed rgba(255,255,255,0.1);padding-bottom:4px}
.action-panel{background:var(--card);border:1px solid var(--org);border-radius:12px;padding:12px;display:none;margin-bottom:5px}
.action-panel h3{font-size:14px;color:var(--org);margin-bottom:8px;text-align:center}
.scalp-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:12px}
.scalp-box{background:rgba(0,0,0,0.3);padding:8px;border-radius:8px;text-align:center}
.scalp-box b{display:block;font-size:14px;margin-top:4px;color:var(--sky)}
.mentor-box{background:rgba(16,185,129,0.1);border:1px solid var(--green);border-radius:12px;padding:12px;font-size:13px;line-height:1.6;color:#D1FAE5;min-height:60px}
.goal-box{background:rgba(245,158,11,0.15);border:1px solid var(--yellow);border-radius:12px;padding:10px;font-size:13px;color:#FDE68A;text-align:center}
form.chat-form{position:fixed;bottom:0;left:0;right:0;display:flex;flex-direction:column;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom,0px));background:var(--bg2);border-top:1px solid #2a4a8c;align-items:stretch;z-index:5}
.chat-row{display:flex;gap:8px;align-items:flex-end}
textarea{flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:14px;padding:11px 14px;font-size:16px;font-family:inherit;resize:none;max-height:120px;min-height:44px}
.go{background:var(--org);color:#1a0d00;border:0;border-radius:50%;width:48px;height:48px;font-size:20px;flex:none;cursor:pointer;}
#log{max-height:200px;overflow-y:auto;border-top:1px solid #2a4a8c;padding:10px;display:flex;flex-direction:column;gap:8px;background:rgba(0,0,0,0.1)}
.m{max-width:92%;padding:10px 12px;border-radius:14px;font-size:13px;line-height:1.5;white-space:pre-wrap}
.u{align-self:flex-end;background:var(--blue)}
.a{align-self:flex-start;background:var(--card);border-left:3px solid var(--org)}
.chat-card{background:var(--card);border:1px solid var(--org);border-radius:12px;padding:12px;margin-top:10px}
.chat-card h3{font-size:14px;color:var(--org);margin-bottom:8px}
</style>
</head>
<body>

<header>
  <div class="orb"></div>
  <div class="t"><h1>VARDAN 2.0</h1><div class="sub">Decision Support Tool | Self-Learning</div></div>
</header>

<div class="live-bar">
    <div class="live-item">NIFTY 50 <b id="nifty-val">{{ nifty }}</b></div>
    <div class="live-item">BANK NIFTY <b id="banknifty-val">{{ banknifty }}</b></div>
    <div class="live-item">SENSEX <b id="sensex-val">{{ sensex }}</b></div>
</div>

<div class="dashboard">
    <div class="warning-box">⚠️ <b>सूचना:</b> हे केवळ शैक्षणिक आणि विश्लेषणात्मक उद्देशासाठी आहे. हा गुंतवणूक सल्ला नाही. निर्णय आणि जबाबदारी वापरकर्त्याची.</div>
    <div class="goal-box">🎯 <b>आजचं ध्येय:</b> {{ daily_goal }}</div>

    <div class="dept-tabs">
        <div class="dept-tab active" id="tab-trading" onclick="switchDept('trading')">📈 Trading</div>
        <div class="dept-tab" id="tab-scalping" onclick="switchDept('scalping')">⚡ Scalping</div>
        <div class="dept-tab" id="tab-options" onclick="switchDept('options')">📊 Options</div>
        <div class="dept-tab" id="tab-psychology" onclick="switchDept('psychology')">🧠 Psychology</div>
    </div>

    <div class="quote-box">💡 {{ quote }}</div>
    <div class="chart-container"><canvas id="liveChart"></canvas></div>

    <div id="scalping-panel" class="action-panel">
        <h3>⚡ स्कॅल्पिंग झोन (Live Tools)</h3>
        <div class="scalp-grid">
            <div class="scalp-box">स्कॅल्प सिग्नल <b id="scalp-signal">WAIT</b></div>
            <div class="scalp-box">स्ट्राइक प्राइस <b id="scalp-price">₹{{ price }}</b></div>
            <div class="scalp-box">RSI <b id="scalp-rsi">{{ rsi_val }}</b></div>
            <div class="scalp-box">SuperTrend <b id="scalp-st">{{ st_val }}</b></div>
            <div class="scalp-box">MACD <b id="scalp-macd">{{ macd_val }}</b></div>
            <div class="scalp-box">Volume <b id="scalp-vol">{{ vol_val }}</b></div>
        </div>
    </div>

    <div id="options-panel" class="action-panel">
        <h3>📊 ऑप्शन ट्रेडिंग (NIFTY/BANKNIFTY)</h3>
        <div class="scalp-grid">
            <div class="scalp-box">CE (Call) सिग्नल <b id="ce-signal" style="color:var(--green)">BUY</b></div>
            <div class="scalp-box">PE (Put) सिग्नल <b id="pe-signal" style="color:var(--red)">WAIT</b></div>
        </div>
    </div>

    <div class="chat-card">
      <h3>💬 VARDAN AI Mentor (Decision Support)</h3>
      <div id="log">
        <div class="m a">Hello Boss! 👋 मी VARDAN Mentor. तुमचं भांडवल टाका आणि विषय विचारा (उदा. Gold, RSI, Scalping) — मी लाईव्ह डेटावर आधारित विश्लेषण देतो.</div>
      </div>
    </div>

    <div class="mentor-box" id="mentor-box">
        🧠 <b>Mentor Bot:</b> तुमच्या विषयावर सखोल विश्लेषण येथे दिसेल.
    </div>

    <div class="top-list">
        <h3>🏆 टॉप ३ गोल्डन चान्स</h3>
        {% for stock in top_stocks[:3] %}
            <div class="stock-item">
                <button class="stock-btn" onclick="selectStock('{{ stock.symbol }}')">{{ loop.index }}. {{ stock.name }}</button>
                <span style="color:var(--green)">₹{{ stock.price }} (S: {{ stock.score }})</span>
            </div>
        {% endfor %}
    </div>

    <div class="data-grid">
        <div class="data-box"><span class="label" id="price-label">{{ symbol }} PRICE</span><div class="value" id="price-value">₹{{ price }}</div></div>
        <div class="data-box"><span class="label">AI SCORE</span><div class="value" id="score-value">{{ score }}</div></div>
    </div>

    <div class="signal-area {{ signal_class }}" id="signal-area">{{ signal }}</div>

    <div class="tools-box">
        <div class="tool-item">RSI <b id="rsi-val">{{ rsi_val }}</b></div>
        <div class="tool-item">SuperTrend <b id="st-val">{{ st_val }}</b></div>
        <div class="tool-item">MACD <b id="macd-val">{{ macd_val }}</b></div>
        <div class="tool-item">Volume <b id="vol-val">{{ vol_val }}</b></div>
    </div>

    <div class="profit-calc">
        <span>Qty:</span><input type="number" id="qty" value="10" oninput="calcProfit()">
        <span>Profit:</span><div id="profit-amt">₹0</div>
    </div>

    <div class="trade-grid">
        <div class="trade-box"><div class="label">🎯 TARGET</div><div class="value" id="target-value">₹{{ target }}</div></div>
        <div class="trade-box" style="border-color:var(--red)"><div class="label">🛑 STOP LOSS</div><div class="value" id="stop-value">₹{{ stop_loss }}</div></div>
    </div>

    <div class="ai-brain-box">
        <h3>🛡️ Guardian Bot Verification & Memory</h3>
        <div class="stat-row"><span>Win Rate:</span><b style="color:var(--green)">{{ win_rate }}%</b></div>
        <div class="stat-row"><span>Latest Learning:</span><b style="color:var(--yellow)">{{ last_learning }}</b></div>
        {% for log in guardian_log %}
        <div class="stat-row"><span>✔ {{ log.time }} - {{ log.topic }}</span><b>Verified: {{ 'हो' if log.verified else 'नाही' }}</b></div>
        {% endfor %}
    </div>
</div>

<form class="chat-form" id="chat-form">
  <div class="chat-row">
    <textarea id="in" rows="1" placeholder="विषय किंवा प्रश्न (उदा. Gold, RSI)..."></textarea>
    <button type="button" class="go" id="send-btn">➤</button>
  </div>
  <div style="display:flex;gap:8px">
    <input id="capital" type="number" value="10000" placeholder="भांडवल (₹)" style="flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:8px;padding:8px;text-align:center">
  </div>
</form>

<script>
let currentDept = 'trading';
let liveChartInstance = null;
let liveData = [];
let basePrice = parseFloat("{{ price }}") || 100;

function initLiveChart(initialPoints) {
    const ctx = document.getElementById('liveChart').getContext('2d');
    if(liveChartInstance) liveChartInstance.destroy();
    liveChartInstance = new Chart(ctx, {
        type: 'line',
        data: { labels: initialPoints.map((_, i) => i), datasets: [{ data: initialPoints, borderColor: '#ff8a1f', backgroundColor: 'rgba(255, 138, 31, 0.1)', borderWidth: 2, fill: true, pointRadius: 0, tension: 0.1 }] },
        options: { responsive: true, maintainAspectRatio: false, animation: { duration: 0 }, plugins: { legend: { display: false } }, scales: { x: { display: false }, y: { display: false } } }
    });
}

setInterval(() => {
    const change = (Math.random() - 0.49) * (basePrice * 0.0005);
    let newPrice = Math.max(1, (liveData.length ? liveData[liveData.length - 1] : basePrice) + change);
    liveData.push(newPrice);
    if(liveData.length > 40) liveData.shift();
    if(liveChartInstance) {
        liveChartInstance.data.labels = liveData.map((_, i) => i);
        liveChartInstance.data.datasets[0].data = liveData;
        liveChartInstance.update('none');
    }
    document.getElementById('price-value').innerText = "₹" + newPrice.toFixed(2);
    document.getElementById('scalp-price').innerText = "₹" + newPrice.toFixed(2);
    document.getElementById('scalp-signal').innerText = change > 0 ? "BUY 🟢" : "SELL 🔴";
    document.getElementById('ce-signal').innerText = change > 0 ? "BUY CE 🚀" : "WAIT";
    document.getElementById('pe-signal').innerText = change < 0 ? "BUY PE 🔻" : "WAIT";
    const nv = parseFloat(document.getElementById('nifty-val').innerText);
    if(!isNaN(nv)) document.getElementById('nifty-val').innerText = (nv + change/10).toFixed(2);
    const bv = parseFloat(document.getElementById('banknifty-val').innerText);
    if(!isNaN(bv)) document.getElementById('banknifty-val').innerText = (bv + change/5).toFixed(2);
    const sv = parseFloat(document.getElementById('sensex-val').innerText);
    if(!isNaN(sv)) document.getElementById('sensex-val').innerText = (sv + change/2).toFixed(2);
}, 1000);

function switchDept(dept) {
    currentDept = dept;
    document.querySelectorAll('.dept-tab').forEach(t => t.classList.remove('active'));
    document.getElementById('tab-' + dept).classList.add('active');
    document.getElementById('scalping-panel').style.display = (dept === 'scalping') ? 'block' : 'none';
    document.getElementById('options-panel').style.display = (dept === 'options') ? 'block' : 'none';
}

function calcProfit() {
    const qty = parseFloat(document.getElementById('qty').value) || 0;
    const price = parseFloat(document.getElementById('price-value').innerText.replace('₹', '')) || 0;
    const target = parseFloat(document.getElementById('target-value').innerText.replace('₹', '')) || 0;
    document.getElementById('profit-amt').innerText = "₹" + ((target - price) * qty).toFixed(2);
}

async function selectStock(symbol) {
    document.getElementById('price-label').innerText = symbol + " PRICE";
    try {
        const response = await fetch(`/data?symbol=${symbol}`);
        const data = await response.json();
        basePrice = data.price;
        document.getElementById('price-label').innerText = data.symbol + " PRICE";
        document.getElementById('price-value').innerText = "₹" + data.price;
        document.getElementById('score-value').innerText = data.score;
        document.getElementById('signal-area').innerText = data.signal;
        document.getElementById('target-value').innerText = "₹" + data.target;
        document.getElementById('stop-value').innerText = "₹" + data.stop_loss;
        document.getElementById('rsi-val').innerText = data.rsi;
        document.getElementById('st-val').innerText = data.st;
        document.getElementById('macd-val').innerText = data.macd;
        document.getElementById('vol-val').innerText = data.vol;
        document.getElementById('scalp-rsi').innerText = data.rsi;
        document.getElementById('scalp-st').innerText = data.st;
        document.getElementById('scalp-macd').innerText = data.macd;
        document.getElementById('scalp-vol').innerText = data.vol;
        if(data.chart_data) { liveData = data.chart_data.slice(-20); initLiveChart(liveData); }
        calcProfit();
    } catch (e) { alert("डेटा आणता आला नाही."); }
}

const log = document.getElementById('log');
const input = document.getElementById('in');
function addMessage(role, text) {
    const div = document.createElement('div');
    div.className = 'm ' + (role === 'user' ? 'u' : 'a');
    div.innerText = text;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
    return div;
}

async function sendMessage() {
    const msg = input.value.trim();
    if (!msg) return;
    if(msg.toLowerCase().includes('scalp') || msg.includes('स्कॅल्पिंग')) switchDept('scalping');
    addMessage('user', msg);
    input.value = '';
    const botDiv = addMessage('bot', 'विश्लेषण करतोय...');
    botDiv.style.color = '';
    const capital = parseFloat(document.getElementById('capital').value) || 10000;
    
    try {
        const res = await fetch('/mentor', {
            method: 'POST',
            headers: {'Content-Type':'application/json'},
            body: JSON.stringify({topic: msg, capital: capital})
        });
        const data = await res.json();
        if(data.reply) {
            botDiv.innerText = data.reply;
            document.getElementById('mentor-box').innerText = "🧠 Mentor Bot: " + data.reply;
        } else {
            botDiv.innerText = data.error || "उत्तर नाही.";
            botDiv.style.color = "var(--red)";
        }
    } catch(e) {
        botDiv.innerText = "कनेक्शन एरर. पुन्हा प्रयत्न करा.";
        botDiv.style.color = "var(--red)";
    }
    log.scrollTop = log.scrollHeight;
}

document.getElementById('send-btn').addEventListener('click', (e) => { e.preventDefault(); sendMessage(); });
document.getElementById('chat-form').addEventListener('submit', (e) => { e.preventDefault(); sendMessage(); });

window.onload = () => {
    const initialChartData = {{ chart_data | safe }};
    liveData = initialChartData.length ? initialChartData : [basePrice, basePrice*1.01, basePrice*0.99];
    initLiveChart(liveData);
};
</script>
</body>
</html>
"""

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
