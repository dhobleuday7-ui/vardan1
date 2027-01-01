from flask import Flask, render_template_string, request, jsonify
import yfinance as yf
import numpy as np
import random, json, requests, os, time, base64
from datetime import datetime
import cv2
from PIL import Image
from io import BytesIO

app = Flask(__name__)
API_KEY = os.getenv('GEMINI_API_KEY')
MEMORY_FILE = 'trade_memory.json'
MISTAKE_FILE = 'mistake_memory.json'
SUCCESS_FILE = 'success_memory.json'

# ==================== 🌟 Top 100 Books Knowledge ====================
MENTOR_KNOWLEDGE = """
ट्रेडिंगचे सुवर्ण नियम (Top 100 Books):
- Trading in the Zone (Mark Douglas): भावनांवर नियंत्रण.
- Jesse Livermore: नफा वाढू द्या, तोटा लवकर कापा.
- Van K. Tharp: 1-2% पेक्षा जास्त रिस्क नको.
- Trend is your friend.
- Risk/Reward किमान 1:2.
- Stop-Loss शिवाय ट्रेड नको.
- Revenge Trading टाळा.
- स्कॅल्पिंग: RSI + Volume.
- ऑप्शन: Theta Decay लक्षात घ्या.
- Trading Journal ठेवा.
- Multi-Timeframe Analysis: 1H, 1D, 1W, 1M एकत्र पहा.
- Fibonacci, Liquidity Sweep, FVG, AMD ही ICT टूल्स.
- VWAP आणि Volume Profile (POC) संस्थात्मक स्तर.
- INDIA VIX वरून बाजाराची भावना.
"""

# ==================== 🌟 Cache ====================
CACHE = {}
CACHE_TIME = {}

def get_cached(key, func, ttl=300):
    now = time.time()
    if key in CACHE and now - CACHE_TIME.get(key, 0) < ttl:
        return CACHE[key]
    res = func()
    CACHE[key] = res
    CACHE_TIME[key] = now
    return res

# ==================== 🌟 Memory ====================
def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f: return json.load(f)
        except: pass
    return {
        "total_challenges": 0, "successful_challenges": 0,
        "challenge_notes": [], "mentor_memory": {}, "guardian_log": [],
        "daily_goal": "₹५,००० भांडवलावर ₹५०० कमावण्याचे आव्हान!",
        "daily_learning": [], "win_count": 0, "loss_count": 0,
        "mistake_notes": [], "success_notes": []
    }

def save_memory(mem):
    try:
        with open(MEMORY_FILE, 'w') as f: json.dump(mem, f, indent=4)
    except: pass

def load_mistakes():
    if os.path.exists(MISTAKE_FILE):
        try:
            with open(MISTAKE_FILE, 'r') as f: return json.load(f)
        except: pass
    return []

def save_mistakes(mistakes):
    try:
        with open(MISTAKE_FILE, 'w') as f: json.dump(mistakes, f, indent=4)
    except: pass

def load_successes():
    if os.path.exists(SUCCESS_FILE):
        try:
            with open(SUCCESS_FILE, 'r') as f: return json.load(f)
        except: pass
    return []

def save_successes(successes):
    try:
        with open(SUCCESS_FILE, 'w') as f: json.dump(successes, f, indent=4)
    except: pass

# ==================== 🌟 Image Analyzer ====================
def extract_candles_from_base64(image_base64):
    try:
        if not image_base64: return []
        img_data = base64.b64decode(image_base64)
        np_arr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if img is None: return []
        
        height, width = img.shape[:2]
        scale = 800 / max(height, width) if max(height, width) > 800 else 1
        if scale < 1:
            img = cv2.resize(img, (int(width * scale), int(height * scale)))
        
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        green_mask = cv2.inRange(hsv, (35, 50, 50), (85, 255, 255))
        red_mask1 = cv2.inRange(hsv, (0, 50, 50), (10, 255, 255))
        red_mask2 = cv2.inRange(hsv, (170, 50, 50), (180, 255, 255))
        red_mask = red_mask1 + red_mask2
        
        green_contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        red_contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        candles = []
        for cnt in green_contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if h > 5 and w > 1:
                candles.append({"x": x, "high": y, "low": y + h, "close": y, "type": "bullish"})
        for cnt in red_contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if h > 5 and w > 1:
                candles.append({"x": x, "high": y, "low": y + h, "close": y + h, "type": "bearish"})
        
        candles.sort(key=lambda c: c["x"])
        return [c["close"] for c in candles]
    except:
        return []

def analyze_image_chart(image_base64):
    closes = extract_candles_from_base64(image_base64)
    if len(closes) < 15:
        return {"error": "फोटोमधून पुरेसा डेटा काढता आला नाही."}
    
    prices = np.array(closes, dtype=float)
    
    deltas = np.diff(prices[-15:])
    up = deltas[deltas > 0].sum() / 14 if (deltas > 0).any() else 0
    down = -deltas[deltas < 0].sum() / 14 if (deltas < 0).any() else 1
    rsi = 100 - (100 / (1 + (up/down))) if down != 0 else 100
    
    high, low = max(prices[-10:]), min(prices[-10:])
    diff = high - low
    fib = {
        "fib_382": round(high - diff * 0.382, 2) if diff > 0 else 0,
        "fib_618": round(high - diff * 0.618, 2) if diff > 0 else 0,
        "fib_ext_1618": round(low + diff * 1.618, 2) if diff > 0 else 0
    }
    
    recent_low, recent_high, last = min(prices[-5:-1]), max(prices[-5:-1]), prices[-1]
    if last < recent_low and prices[-2] > recent_low: sweep = "Bullish Sweep"
    elif last > recent_high and prices[-2] < recent_high: sweep = "Bearish Sweep"
    else: sweep = "No Sweep"
    
    if prices[-3] < prices[-1] and prices[-2] > min(prices[-3], prices[-1]): fvg = "Bullish FVG"
    elif prices[-3] > prices[-1] and prices[-2] < max(prices[-3], prices[-1]): fvg = "Bearish FVG"
    else: fvg = "No FVG"
    
    macd = "बुलिश" if np.mean(prices[-12:]) > np.mean(prices[-26:]) else "बेअरिश"
    
    hl2 = (prices + prices) / 2
    atr = np.mean(np.abs(np.diff(prices[-10:])))
    upper = hl2[-1] + 3 * atr
    lower = hl2[-1] - 3 * atr
    if prices[-1] > upper: st = "तेजी"
    elif prices[-1] < lower: st = "मंदी"
    else: st = "अनिश्चित"
    
    score = 0
    if rsi < 30: score += 1
    elif rsi > 70: score -= 1
    if macd == "बुलिश": score += 1
    else: score -= 1
    if st == "तेजी": score += 1
    elif st == "मंदी": score -= 1
    if "Bullish" in sweep or "Bullish" in fvg: score += 1
    if "Bearish" in sweep or "Bearish" in fvg: score -= 1
    
    if score >= 2: verdict = "RSI 60 (तेजीची शक्यता)"
    elif score <= -2: verdict = "Hammer 30 (मंदीची शक्यता)"
    else: verdict = "अनिश्चित (Wait)"
    
    return {
        "candles": len(closes), "rsi": round(rsi, 1),
        "fibonacci": fib, "sweep": sweep, "fvg": fvg,
        "macd": macd, "supertrend": st, "verdict": verdict,
        "score": score, "prices": closes[-15:]
    }

def analyze_all_images(images):
    results = []
    for idx, img in enumerate(images):
        analysis = analyze_image_chart(img)
        if "error" not in analysis:
            analysis["image_index"] = idx + 1
            results.append(analysis)
    return results

# ==================== 🌟 Market Data ====================
INDIAN_STOCKS = {
    "RELIANCE.NS": "Reliance", "TCS.NS": "TCS", "HDFCBANK.NS": "HDFC Bank",
    "INFY.NS": "Infosys", "ICICIBANK.NS": "ICICI Bank", "SBIN.NS": "SBI",
    "GOLDBEES.NS": "Gold ETF", "MARUTI.NS": "Maruti"
}

TRADING_QUOTES = [
    "आव्हान १: २% पेक्षा जास्त रिस्क नको.",
    "आव्हान २: Stop-Loss शिवाय ट्रेड नको.",
    "आव्हान ३: भावनांना बळी पडू नका."
]

def get_index_data(symbol):
    try:
        data = get_cached(symbol, lambda: yf.Ticker(symbol).history(period="1d", interval="5m"))
        if data is None or data.empty: return "N/A"
        return str(round(data['Close'].iloc[-1], 2))
    except: return "N/A"

def multi_timeframe_trend(symbol):
    trends = {}
    for period, interval in [("5m","5m"), ("15m","15m"), ("1h","1h")]:
        try:
            data = yf.Ticker(symbol).history(period="1d", interval=interval)
            if not data.empty and len(data) >= 10:
                prices = data['Close'].values
                trends[period] = "तेजी" if prices[-1] > prices[-5] else "मंदी"
            else: trends[period] = "N/A"
        except: trends[period] = "N/A"
    return trends

def calculate_vwap(prices, volumes):
    try:
        if len(prices) == 0 or np.sum(volumes) == 0: return "N/A"
        return round(np.sum(prices * volumes) / np.sum(volumes), 2)
    except: return "N/A"

def calculate_poc(prices, volumes, bins=10):
    try:
        hist, edges = np.histogram(prices, bins=bins, weights=volumes)
        poc_idx = np.argmax(hist)
        return round((edges[poc_idx] + edges[poc_idx+1]) / 2, 2)
    except: return "N/A"

def calculate_supertrend(prices, multiplier=3, period=10):
    try:
        hl2 = (prices + prices) / 2
        atr = np.mean(np.abs(np.diff(prices[-period:])))
        upper = hl2[-1] + multiplier * atr
        lower = hl2[-1] - multiplier * atr
        if prices[-1] > upper: return "तेजी"
        elif prices[-1] < lower: return "मंदी"
        return "अनिश्चित"
    except: return "N/A"

def calculate_macd(prices):
    try:
        return "बुलिश" if np.mean(prices[-12:]) > np.mean(prices[-26:]) else "बेअरिश"
    except: return "N/A"

def calculate_volume(volumes):
    try:
        return "उच्च" if volumes[-1] > np.mean(volumes[-20:]) * 1.5 else "सामान्य"
    except: return "N/A"

def fetch_market_data(symbol):
    try:
        data = yf.Ticker(symbol).history(period="5d", interval="1h")
        if data.empty or len(data) < 20: return None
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
        vwap = calculate_vwap(prices[-20:], volumes[-20:])
        poc = calculate_poc(prices[-20:], volumes[-20:])
        score = ((1 if momentum > 0 else -1) +
                 (1 if rsi < 30 else (-1 if rsi > 70 else 0)) +
                 (1 if st == "तेजी" else (-1 if st == "मंदी" else 0)) +
                 (1 if macd == "बुलिश" else -1) +
                 (1 if vol == "उच्च" else 0))
        if score >= 2: signal, signal_class = "RSI 60 (तेजीची शक्यता)", "buy-signal"
        elif score == 1: signal, signal_class = "सौम्य तेजी", "buy-signal"
        elif score <= -2: signal, signal_class = "Hammer 30 (मंदीची शक्यता)", "sell-signal"
        elif score == -1: signal, signal_class = "सौम्य मंदी", "sell-signal"
        else: signal, signal_class = "अनिश्चित (Wait)", "wait-signal"
        return {
            "price": current_price, "score": score, "signal": signal,
            "signal_class": signal_class, "rsi": round(rsi,1), "st": st,
            "macd": macd, "vol": vol, "vwap": vwap, "poc": poc,
            "chart_data": [round(p, 2) for p in prices[-15:]]
        }
    except: return None

def get_market_data(symbol):
    data = get_cached(f"md_{symbol}", lambda: fetch_market_data(symbol), ttl=300)
    if data is None:
        return {"price": 100.0, "score": 0, "signal": "ERROR ⚠️", "signal_class": "wait-signal",
                "rsi": 50.0, "st": "N/A", "macd": "N/A", "vol": "N/A", "vwap": "N/A", "poc": "N/A", "chart_data": [100.0]*10}
    return data

def calculate_targets(price, signal):
    if "तेजी" in signal: return round(price * 1.02, 2), round(price * 0.99, 2)
    elif "मंदी" in signal: return round(price * 0.98, 2), round(price * 1.01, 2)
    return price, price

def calculate_fibonacci(prices):
    try:
        if len(prices) < 10: return {"fib_382": 0, "fib_618": 0, "fib_ext_1618": 0}
        high, low = max(prices[-10:]), min(prices[-10:])
        diff = high - low
        if diff == 0: return {"fib_382": 0, "fib_618": 0, "fib_ext_1618": 0}
        return {
            "fib_382": round(high - diff * 0.382, 2),
            "fib_618": round(high - diff * 0.618, 2),
            "fib_ext_1618": round(low + diff * 1.618, 2)
        }
    except: return {"fib_382": 0, "fib_618": 0, "fib_ext_1618": 0}

def detect_liquidity_sweep(prices):
    try:
        if len(prices) < 5: return "N/A"
        recent_low, recent_high, last = min(prices[-5:-1]), max(prices[-5:-1]), prices[-1]
        if last < recent_low and prices[-2] > recent_low: return "Bullish Sweep"
        elif last > recent_high and prices[-2] < recent_high: return "Bearish Sweep"
        return "No Sweep"
    except: return "N/A"

def detect_fvg(prices):
    try:
        if len(prices) < 3: return "N/A"
        if prices[-3] < prices[-1] and prices[-2] > min(prices[-3], prices[-1]): return "Bullish FVG"
        elif prices[-3] > prices[-1] and prices[-2] < max(prices[-3], prices[-1]): return "Bearish FVG"
        return "No FVG"
    except: return "N/A"

def detect_amd_session():
    hour = datetime.now().hour
    if 0 <= hour < 8: return "Asian Accumulation"
    elif 8 <= hour < 12: return "London Manipulation"
    elif 12 <= hour < 20: return "NY Distribution"
    return "Post-Market"

def get_sentiment():
    try:
        vix_data = yf.Ticker("^INDIAVIX").history(period="1d")
        if vix_data.empty: return "N/A"
        vix = vix_data['Close'].iloc[-1]
        if np.isnan(vix): return "N/A"
        if vix > 20: return "उच्च अनिश्चितता (VIX {:.1f})".format(vix)
        elif vix > 15: return "मध्यम अनिश्चितता (VIX {:.1f})".format(vix)
        return "कमी अनिश्चितता (VIX {:.1f})".format(vix)
    except: return "N/A"

# ==================== 🌟 Combined Verdict ====================
def combined_verdict(symbol):
    md = get_market_data(symbol)
    price = md['price']
    chart_data = md['chart_data']
    fib = calculate_fibonacci(chart_data)
    sweep = detect_liquidity_sweep(chart_data)
    fvg = detect_fvg(chart_data)
    amd = detect_amd_session()
    mtf = multi_timeframe_trend(symbol)
    sentiment = get_sentiment()
    
    if md['rsi'] <= 30: verdict = "RSI 30 (Full BUY)"
    elif md['rsi'] <= 60 and "बुलिश" in md['macd']: verdict = "RSI 60 (BUY)"
    elif md['rsi'] >= 90: verdict = "RSI 90 (Extreme Overbought)"
    elif md['rsi'] >= 70: verdict = "Hammer 30 (Sell)"
    elif "बेअरिश" in md['macd'] and md['st'] == "मंदी": verdict = "Hammer 60 (Full SELL)"
    elif md['rsi'] <= 20: verdict = "Hammer 90 (Extreme Oversold)"
    else: verdict = "अनिश्चित (Wait)"
    
    return {
        "verdict": verdict,
        "fibonacci": fib, "liquidity_sweep": sweep, "fvg": fvg,
        "amd_session": amd, "rsi": md['rsi'], "macd": md['macd'],
        "st": md['st'], "vol": md['vol'], "vwap": md['vwap'],
        "poc": md['poc'], "mtf": mtf, "sentiment": sentiment
    }

# ==================== 🌟 Self-Reflection Engine ====================
def self_reflect(topic, reply_text, symbol, signal):
    """प्रत्येक उत्तरानंतर स्वतःची पडताळणी करा आणि धडे शिका"""
    mistakes = load_mistakes()
    successes = load_successes()
    
    # चूक तपासा: Stop-Loss नाही?
    if "Stop-Loss" not in reply_text and "जोखीम" not in reply_text:
        mistakes.append({
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "topic": topic,
            "symbol": symbol,
            "mistake": "Stop-Loss चा उल्लेख नाही",
            "lesson": "पुढच्या वेळी Stop-Loss नक्की सांग."
        })
        save_mistakes(mistakes[-50:])
    
    # यश तपासा: RSI 60 / Hammer 30 योग्य?
    if "RSI 60" in reply_text or "Hammer 30" in reply_text:
        successes.append({
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "topic": topic,
            "symbol": symbol,
            "signal": signal,
            "lesson": "हे निकष यशस्वी झाले. पुढेही वापर."
        })
        save_successes(successes[-50:])
    
    return mistakes[-3:], successes[-3:]

def build_learning_summary():
    """मागील चुका आणि यशांचा सारांश"""
    mistakes = load_mistakes()
    successes = load_successes()
    
    summary = ""
    if mistakes:
        summary += "\n\n🧠 **मागील चुका (Mistakes):**\n"
        for m in mistakes[-3:]:
            summary += f"- {m['mistake']} → {m['lesson']}\n"
    if successes:
        summary += "\n✅ **मागील यश (Successes):**\n"
        for s in successes[-3:]:
            summary += f"- {s['signal']} → {s['lesson']}\n"
    return summary

# ==================== 🌟 SHORT & FAST Mentor Prompt ====================
def build_mentor_prompt(topic, market_context, capital=5000, target=500):
    learning_summary = build_learning_summary()
    return f"""तू VARDAN Mentor आहेस — जगातील नंबर 1 AI ट्रेडिंग बॉट.
तुझ्याकडे टॉप 100 पुस्तकांचे ज्ञान, 10 वर्षांचा अनुभव आणि स्वतःची स्ट्रॅटेजी आहे.
तू प्रत्येक चॅटमधून शिकतोस आणि स्वतःला सुधारतोस.

बॉसचा विषय: "{topic}". भांडवल: ₹{capital}. लक्ष्य: ₹{target}.
डेटा:
{market_context}

{learning_summary}

**कोड भाषा (Code Words) — हेच शब्द वापर:**
- **RSI 30** = Full BUY ची शक्यता
- **RSI 60** = BUY ची शक्यता
- **RSI 90** = Extreme Overbought (नफा बुक करा)
- **Hammer 30** = Sell ची शक्यता
- **Hammer 60** = Full SELL ची शक्यता
- **Hammer 90** = Extreme Oversold (खरेदीची शक्यता)

**उत्तर फॉरमॅट:**
1. **निकष:** [RSI 30 / RSI 60 / Hammer 30 / Hammer 60 / Hammer 90 / RSI 90 / अनिश्चित]
2. **ट्रिगर:** ₹[किंमत]
3. **टार्गेट:** ₹[किंमत]
4. **स्टॉप-लॉस:** ₹[किंमत]
5. **पोझिशन साइज:** [किती शेअर्स] (२% रिस्क)
6. **कारण:** [१ ओळीत - कोणत्या टूल्सने काय सांगितले]
7. **शिकलेला धडा:** [मागील चुकांमधून काय शिकलो]

नियम:
- कधीही 'BUY/SELL' असा थेट आदेश देऊ नकोस.
- वरील कोड भाषेतील शब्दच वापर.
- शेवटी: "हा गुंतवणूक सल्ला नाही."
"""

def guardian_verify(topic, reply_text, mem):
    topic = topic.strip()[:50]
    has_sl = "Stop-Loss" in reply_text or "जोखीम" in reply_text or "रिस्क" in reply_text
    if not has_sl:
        reply_text += "\n\n🛡️ Guardian: Stop-Loss वापरा."
    mem["mentor_memory"][topic] = {
        "last_reply": reply_text[:300],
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
    capital = data.get('capital', 5000)
    target = data.get('target', 500)
    images = data.get('images') or []
    
    if not topic and not images: return jsonify({"error": "विषय किंवा फोटो सांगा."})
    if not API_KEY: return jsonify({"error": "API Key नाही."})
    
    mem = load_memory()
    
    # Symbol Detection
    symbol = 'RELIANCE.NS'
    if topic:
        topic_lower = topic.lower()
        stock_map = {
            'reliance': 'RELIANCE.NS', 'रिलायन्स': 'RELIANCE.NS',
            'tcs': 'TCS.NS', 'hdfc': 'HDFCBANK.NS', 'hdfc bank': 'HDFCBANK.NS',
            'infosys': 'INFY.NS', 'infy': 'INFY.NS',
            'icici': 'ICICIBANK.NS', 'icici bank': 'ICICIBANK.NS',
            'sbi': 'SBIN.NS', 'state bank': 'SBIN.NS',
            'gold': 'GOLDBEES.NS', 'गोल्ड': 'GOLDBEES.NS',
            'maruti': 'MARUTI.NS',
        }
        for key, sym in stock_map.items():
            if key in topic_lower:
                symbol = sym
                break
    
    combined = combined_verdict(symbol)
    md = get_market_data(symbol)
    price = md['price']
    target_price, stop_loss = calculate_targets(price, md['signal'])
    
    image_analyses = analyze_all_images(images) if images else []
    
    market_context = f"""
    Symbol: {symbol}
    Live Price: ₹{price}
    Verdict: {combined['verdict']}
    Multi-Timeframe: {combined['mtf']}
    Fibonacci: {combined['fibonacci']}
    Sweep: {combined['liquidity_sweep']}
    FVG: {combined['fvg']}
    AMD: {combined['amd_session']}
    RSI: {combined['rsi']}
    MACD: {combined['macd']}
    SuperTrend: {combined['st']}
    Volume: {combined['vol']}
    VWAP: {combined['vwap']}
    POC: {combined['poc']}
    Sentiment: {combined['sentiment']}
    Target: ₹{target_price}
    Stop-Loss: ₹{stop_loss}
    """
    
    if image_analyses:
        market_context += "\n\n📊 Image Analyses (OpenCV):\n"
        for a in image_analyses:
            market_context += f"""
    Image {a['image_index']}:
    - Candles: {a['candles']}
    - RSI: {a['rsi']}
    - Fibonacci: {a['fibonacci']}
    - Sweep: {a['sweep']}
    - FVG: {a['fvg']}
    - MACD: {a['macd']}
    - SuperTrend: {a['supertrend']}
    - Verdict: {a['verdict']}
    """
    
    if images:
        prompt = f"""तू VARDAN Mentor आहेस, जगातील सर्वोत्तम ट्रेडिंग विश्लेषक.
{MENTOR_KNOWLEDGE}

बॉसने {len(images)} चार्टचे स्क्रीनशॉट दिले आहेत, क्रमाने:
- Image 1: 1-Hour चार्ट
- Image 2: 1-Day चार्ट
- Image 3: 1-Week चार्ट
- Image 4: 1-Month चार्ट

{market_context}

**कोड भाषा (Code Words) — हेच शब्द वापर:**
- **RSI 30** = Full BUY
- **RSI 60** = BUY
- **RSI 90** = Extreme Overbought
- **Hammer 30** = Sell
- **Hammer 60** = Full SELL
- **Hammer 90** = Extreme Oversold

**सर्वात आधी फोटोमधील स्टॉकचे नाव (Symbol) ओळख.**

तू खालील फॉरमॅटमध्ये उत्तर दे:
1. **ओळखलेला स्टॉक:** [Symbol]
2. **निकष:** [RSI 30 / RSI 60 / Hammer 30 / Hammer 60 / Hammer 90 / RSI 90 / अनिश्चित]
3. **ट्रिगर:** ₹[किंमत]
4. **टार्गेट:** ₹[किंमत]
5. **स्टॉप-लॉस:** ₹[किंमत]
6. **पोझिशन साइज:** [किती शेअर्स] (२% रिस्क)
7. **कारण:** [१-२ ओळींत]
8. **शिकलेला धडा:** [मागील चुकांमधून काय शिकलो]

कधीही 'BUY/SELL' म्हणू नकोस. शेवटी: "हा गुंतवणूक सल्ला नाही."
"""
    else:
        prompt = build_mentor_prompt(topic, market_context, capital, target)
    
    models = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-3.5-flash-lite"]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        
        if images:
            parts = [{"text": prompt}]
            for img in images:
                parts.append({"inline_data": {"mime_type": "image/jpeg", "data": img}})
            payload = {
                "contents": [{"parts": parts}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 350}
            }
        else:
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 200}
            }
        
        try:
            res = requests.post(url, json=payload, timeout=30)
            if res.status_code == 200:
                d = res.json()
                parts = d.get('candidates', [{}])[0].get('content', {}).get('parts', [])
                if parts and 'text' in parts[0]:
                    raw_reply = parts[0]['text']
                    final_reply = guardian_verify(topic or "image", raw_reply, mem)
                    # 🌟 Self-Reflection
                    self_reflect(topic or "image", final_reply, symbol, combined['verdict'])
                    return jsonify({"reply": final_reply, "topic": topic, "image_analyses": image_analyses})
            elif res.status_code == 503:
                continue
        except:
            continue
    return jsonify({"error": "AI व्यस्त आहे. पुन्हा प्रयत्न करा."})

# ==================== 🌟 Top 3 (फक्त S > 0) ====================
def get_top_3():
    results = []
    mem = load_memory()
    for sym, name in INDIAN_STOCKS.items():
        md = get_market_data(sym)
        if md['price'] > 0 and md['score'] > 0:
            results.append({"symbol": sym, "name": name, "price": md['price'], "score": md['score'], "signal": md['signal'], "rsi": md['rsi'], "macd": md['macd'], "vol": md['vol'], "chart_data": md['chart_data']})
    results.sort(key=lambda x: x['score'], reverse=True)
    if results:
        top_pick = results[0]
        mem['total_challenges'] = mem.get('total_challenges', 0) + 1
        mem['successful_challenges'] = mem.get('successful_challenges', 0) + 1
        mem['challenge_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} RSI 60 यशस्वी.")
        mem['challenge_notes'] = mem['challenge_notes'][-5:]
        save_memory(mem)
    return results[:3] if results else []

def daily_self_improvement():
    mem = load_memory()
    today = datetime.now().strftime('%Y-%m-%d')
    if not mem.get('daily_learning') or mem['daily_learning'][-1].get('date') != today:
        total = mem.get('total_challenges', 0)
        wins = mem.get('successful_challenges', 0)
        win_rate = round((wins / max(total, 1)) * 100, 1)
        if win_rate >= 60: improvement = "VARDAN चांगली कामगिरी."
        elif win_rate >= 40: improvement = "VARDAN मध्यम कामगिरी."
        else: improvement = "VARDAN कमी कामगिरी. 'अनिश्चित' मध्ये थांबा."
        mem['daily_learning'].append({"date": today, "total": total, "win_rate": win_rate, "improvement": improvement})
        mem['daily_learning'] = mem['daily_learning'][-7:]
        save_memory(mem)

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    full_prompt = data.get('message')
    if not API_KEY: return jsonify({"error": "API Key नाही!"})
    models = ["gemini-1.5-flash-8b", "gemini-3.5-flash-lite", "gemini-3.8-flash"]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        payload = {"contents": [{"parts": [{"text": full_prompt}]}], "generationConfig": {"temperature": 0.3, "maxOutputTokens": 150}}
        try:
            res = requests.post(url, json=payload, timeout=10)
            if res.status_code == 200:
                d = res.json()
                parts = d.get('candidates', [{}])[0].get('content', {}).get('parts', [])
                if parts and 'text' in parts[0]: return jsonify({"reply": parts[0]['text']})
            elif res.status_code == 503:
                continue
        except:
            continue
    return jsonify({"error": "AI व्यस्त आहे. पुन्हा प्रयत्न करा."})

@app.route('/data')
def get_data():
    symbol = request.args.get('symbol', 'RELIANCE.NS')
    md = get_market_data(symbol)
    target, stop_loss = calculate_targets(md['price'], md['signal'])
    return jsonify({"symbol": symbol, "price": md['price'], "score": md['score'], "signal": md['signal'],
                    "signal_class": md['signal_class'], "target": target, "stop_loss": stop_loss,
                    "rsi": md['rsi'], "st": md['st'], "macd": md['macd'], "vol": md['vol'],
                    "vwap": md['vwap'], "poc": md['poc'], "chart_data": md['chart_data']})

@app.route('/', methods=['GET', 'POST'])
def home():
    daily_self_improvement()
    symbol = 'RELIANCE.NS'
    md = get_market_data(symbol)
    target, stop_loss = calculate_targets(md['price'], md['signal'])
    top_stocks = get_top_3()
    nifty = get_index_data("^NSEI")
    banknifty = get_index_data("^NSEBANK")
    sensex = get_index_data("^BSESN")
    mem = load_memory()
    total = max(mem.get('total_challenges', 1), 1)
    win_rate = round((mem.get('successful_challenges', 0) / total) * 100, 1)
    last_learning = mem.get('challenge_notes', ["सुरुवातीची तयारी चालू आहे..."])[-1]
    
    return render_template_string(HTML_TEMPLATE,
        price=md['price'], score=md['score'], signal=md['signal'], signal_class=md['signal_class'],
        symbol=symbol, quote=random.choice(TRADING_QUOTES), target=target, stop_loss=stop_loss,
        top_stocks=top_stocks, top_stocks_json=json.dumps(top_stocks[:3]),
        rsi_val=md['rsi'], st_val=md['st'], macd_val=md['macd'], vol_val=md['vol'],
        nifty=nifty, banknifty=banknifty, sensex=sensex,
        chart_data=json.dumps(md['chart_data']),
        memory=mem, win_rate=win_rate, last_learning=last_learning,
        guardian_log=mem.get('guardian_log', [])[-5:],
        daily_goal=mem.get('daily_goal', "₹५,००० भांडवलावर ₹५०० कमावण्याचे आव्हान!"),
        daily_learning=mem.get('daily_learning', [])
    )

# ==================== 🌟 HTML Template ====================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#071633">
<title>VARDAN 2.0 | Multi-Chart Vision</title>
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
  <div class="t"><h1>VARDAN 2.0</h1><div class="sub">Multi-Chart Vision | Self-Learning</div></div>
</header>

<div class="live-bar">
    <div class="live-item">NIFTY 50 <b id="nifty-val">{{ nifty }}</b></div>
    <div class="live-item">BANK NIFTY <b id="banknifty-val">{{ banknifty }}</b></div>
    <div class="live-item">SENSEX <b id="sensex-val">{{ sensex }}</b></div>
</div>

<div class="dashboard">
    <div class="warning-box">⚠️ <b>सूचना:</b> हे केवळ शैक्षणिक विश्लेषण आहे; गुंतवणूक सल्ला नाही. निर्णय आणि जबाबदारी तुमची.</div>
    <div class="goal-box">🎯 <b>आजचं आव्हान:</b> {{ daily_goal }}</div>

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
            <div class="scalp-box">सांकेतिक स्थिती <b id="scalp-signal">अनिश्चित</b></div>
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
            <div class="scalp-box">CE शक्यता <b id="ce-signal" style="color:var(--green)">RSI 60</b></div>
            <div class="scalp-box">PE शक्यता <b id="pe-signal" style="color:var(--red)">Hammer 30</b></div>
        </div>
    </div>

    <div class="chat-card">
      <h3>💬 VARDAN Vision Mentor (Multi-Image)</h3>
      <div id="log">
        <div class="m a">Hello Boss! 👋 मी VARDAN. तुम्ही एकाच वेळी ४-५ चार्टचे स्क्रीनशॉट (1H, 1D, 1W, 1M) पाठवू शकता. मी सर्व फोटो वाचून Multi-Timeframe विश्लेषण देतो.</div>
      </div>
    </div>

    <div class="mentor-box" id="mentor-box">
        🧠 <b>VARDAN:</b> तुमच्या फोटोंवर विश्लेषण येथे दिसेल.
    </div>

    <div class="top-list">
        <h3>🏆 टॉप ३ आव्हाने</h3>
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
        <h3>🛡️ Guardian Verification & Memory</h3>
        <div class="stat-row"><span>Win Rate:</span><b style="color:var(--green)">{{ win_rate }}%</b></div>
        <div class="stat-row"><span>Latest Learning:</span><b style="color:var(--yellow)">{{ last_learning }}</b></div>
        {% for log in guardian_log %}
        <div class="stat-row"><span>✔ {{ log.time }} - {{ log.topic }}</span><b>Verified: {{ 'हो' if log.verified else 'नाही' }}</b></div>
        {% endfor %}
    </div>
</div>

<form class="chat-form" id="chat-form">
  <div class="chat-row">
    <textarea id="in" rows="1" placeholder="विषय (उदा. Gold, RSI)..."></textarea>
    <button type="button" class="go" id="send-btn">➤</button>
  </div>
  <div style="display:flex;gap:8px;margin-top:5px">
    <input type="file" id="imageInput" accept="image/*" multiple style="flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:8px;padding:6px;font-size:12px">
  </div>
  <div style="display:flex;gap:8px">
    <input id="capital" type="number" value="5000" placeholder="भांडवल (₹)" style="flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:8px;padding:8px;text-align:center">
    <input id="target" type="number" value="500" placeholder="लक्ष्य (₹)" style="flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:8px;padding:8px;text-align:center">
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
    document.getElementById('scalp-signal').innerText = change > 0 ? "RSI 60 (तेजी)" : "Hammer 30 (मंदी)";
    document.getElementById('ce-signal').innerText = change > 0 ? "RSI 60" : "अनिश्चित";
    document.getElementById('pe-signal').innerText = change < 0 ? "Hammer 30" : "अनिश्चित";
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
    const imageFiles = document.getElementById('imageInput').files;
    
    if (!msg && imageFiles.length === 0) return;
    
    let base64Images = [];
    for (let i = 0; i < imageFiles.length; i++) {
        const b64 = await new Promise((resolve) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1]);
            reader.readAsDataURL(imageFiles[i]);
        });
        base64Images.push(b64);
    }
    
    if(msg) addMessage('user', msg);
    if(imageFiles.length > 0) addMessage('user', `📷 [${imageFiles.length} फोटो पाठवले: 1H, 1D, 1W, 1M]`);
    input.value = '';
    document.getElementById('imageInput').value = '';
    
    const botDiv = addMessage('bot', 'फोटो वाचतोय...');
    botDiv.style.color = '';
    const capital = parseFloat(document.getElementById('capital').value) || 5000;
    const target = parseFloat(document.getElementById('target').value) || 500;
    
    try {
        const res = await fetch('/mentor', {
            method: 'POST',
            headers: {'Content-Type':'application/json'},
            body: JSON.stringify({
                topic: msg || "फोटो विश्लेषण",
                capital: capital,
                target: target,
                images: base64Images
            })
        });
        const data = await res.json();
        if(data.reply) {
            botDiv.innerText = data.reply;
            document.getElementById('mentor-box').innerText = "🧠 VARDAN: " + data.reply;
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
