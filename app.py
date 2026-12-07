from flask import Flask, render_template_string, request, jsonify
import yfinance as yf
import numpy as np
import random

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#071633">
<!-- 🔥 ३० सेकंदाला पेज ऑटो-रिफ्रेश होईल (रिअल-टाईम साठी) -->
<meta http-equiv="refresh" content="30">
<title>VARDAN 1 | Real-Time Market</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--bg:#071633;--bg2:#0d2250;--card:#11295c;--blue:#2f7bff;--sky:#6fb1ff;--org:#ff8a1f;--txt:#eef4ff;--mut:#9bb0d6;--green:#10B981;--red:#EF4444}
*{box-sizing:border-box;margin:0;-webkit-tap-highlight-color:transparent}
html,body{height:100%}
body{background:var(--bg);color:var(--txt);font-family:"Inter",sans-serif;display:flex;flex-direction:column;padding-top:env(safe-area-inset-top,0px)}
header{display:flex;align-items:center;gap:12px;padding:12px 16px;background:linear-gradient(135deg,var(--bg2),var(--bg));border-bottom:2px solid var(--org)}
.orb{width:38px;height:38px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffd7a8,var(--org) 45%,var(--blue) 100%);flex:none}
h1{font-size:20px;letter-spacing:.14em;font-weight:800;font-family:'Orbitron'}
.sub{font-size:12px;color:var(--mut)}
header div.t{flex:1}
.ib{background:var(--card);border:1px solid #2a4a8c;color:var(--txt);border-radius:12px;width:42px;height:42px;font-size:19px;cursor:pointer}

/* Live Market Bar */
.live-bar{display:flex;justify-content:space-around;background:var(--bg2);padding:8px;font-size:11px;border-bottom:1px solid #2a4a8c;}
.live-item{text-align:center;}
.live-item b{display:block;color:var(--sky);}

.dashboard{padding:15px;display:flex;flex-direction:column;gap:12px;flex:none}
.quote-box{background:rgba(139, 92, 246, 0.1);border:1px solid #8B5CF6;border-radius:12px;padding:10px;font-size:12px;color:#E9D5FF;text-align:center;font-style:italic}

.top-list{background:rgba(16,185,129,0.05);border:1px solid var(--green);border-radius:12px;padding:10px;margin-bottom:5px}
.top-list h3{margin:0 0 8px 0;font-size:13px;color:var(--green);text-align:center;display:flex;justify-content:space-between;align-items:center}
.stock-item{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.05);font-size:13px;align-items:center}
.stock-item:last-child{border-bottom:none}
.stock-btn { background: transparent; border: none; color: var(--txt); font-weight: bold; font-size: 13px; cursor: pointer; padding: 0; text-align: left; font-family: inherit; }
.stock-btn:hover { color: var(--sky); }
.stock-item .up{color:var(--green); font-weight:bold;}
.stock-item .wait{color:var(--org); font-weight:bold;}

.data-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.data-box{background:var(--card);padding:12px;border-radius:12px;border:1px solid #2a4a8c;text-align:center}
.data-box .label{color:var(--mut);font-size:11px;display:block;margin-bottom:5px}
.data-box .value{font-family:'Orbitron';font-size:16px;font-weight:800}
.signal-area{text-align:center;padding:12px;border-radius:12px;font-family:'Orbitron';font-size:18px;font-weight:800}
.buy-signal{background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.3);color:var(--green)}
.sell-signal{background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);color:var(--red)}
.wait-signal{background:rgba(245,158,11,0.1);border:1px solid rgba(245,158,11,0.3);color:var(--org)}

/* Advanced Tools Box */
.tools-box{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:5px}
.tool-item{background:rgba(0,0,0,0.2);padding:8px;border-radius:8px;border:1px solid #2a4a8c;text-align:center;font-size:11px;}
.tool-item b{display:block;color:var(--sky);font-size:13px;margin-top:3px;}

#log{flex:1;overflow-y:auto;padding:8px 14px;display:flex;flex-direction:column;gap:10px;max-height:150px;}
.m{max-width:92%;padding:11px 14px;border-radius:16px;line-height:1.6;font-size:14px;white-space:pre-wrap;word-wrap:break-word}
.u{align-self:flex-end;background:var(--blue);border-bottom-right-radius:4px}
.a{align-self:flex-start;background:var(--card);border-left:3px solid var(--org);border-bottom-left-radius:4px}
form.chat-form{display:flex;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom,0px));background:var(--bg2);border-top:1px solid #2a4a8c;align-items:flex-end}
textarea{flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:14px;padding:11px 14px;font-size:16px;font-family:inherit;resize:none;max-height:120px;min-height:44px}
.go{background:var(--org);color:#1a0d00;border:0;border-radius:50%;width:48px;height:48px;font-size:20px;flex:none;cursor:pointer}

#set{position:fixed;inset:0;background:rgba(3,8,22,.88);display:none;align-items:flex-end;z-index:9}
#set.open{display:flex}
.sheet{background:var(--bg2);width:100%;border-radius:20px 20px 0 0;padding:18px 18px calc(18px + env(safe-area-inset-bottom,0px));border-top:3px solid var(--org);max-height:88%;overflow-y:auto}
.sheet h2{font-size:18px;margin-bottom:10px}
.sheet label{display:block;font-size:13px;color:var(--mut);margin:12px 0 5px}
.sheet input[type=password],.sheet input[type=text]{width:100%;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:12px;padding:12px;font-size:16px}
.row{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.row button{flex:1;min-width:120px;padding:12px;border-radius:12px;border:1px solid var(--blue);background:var(--card);color:var(--txt);font-family:inherit;font-size:14px;cursor:pointer}
.row .pri{background:var(--org);border-color:var(--org);color:#1a0d00;font-weight:700}
</style>
</head>
<body>

<header>
  <div class="orb"></div>
  <div class="t"><h1>VARDAN 1</h1><div class="sub">Real-Time Trading</div></div>
  <button class="ib" onclick="document.getElementById('set').classList.add('open')">⚙️</button>
</header>

<!-- 🔥 Live Market Ticker -->
<div class="live-bar">
    <div class="live-item">NIFTY 50 <b>{{ nifty }}</b></div>
    <div class="live-item">BANK NIFTY <b>{{ banknifty }}</b></div>
    <div class="live-item">SENSEX <b>{{ sensex }}</b></div>
</div>

<div class="dashboard">
    <div class="quote-box">
        💡 {{ quote }}
    </div>

    <div class="top-list">
        <h3>🏆 टॉप १० गोल्डन चान्स (Auto-Scanned)
            <a href="/?refresh=true" class="refresh-btn" style="text-decoration:none;background:var(--green);padding:4px 8px;border-radius:5px;font-size:10px;color:#000;">🔄</a>
        </h3>
        {% for stock in top_stocks %}
            <div class="stock-item">
                <button class="stock-btn" onclick="selectStock('{{ stock.symbol }}')">{{ loop.index }}. {{ stock.name }}</button>
                <span class="{{ 'up' if stock.score > 0 else 'wait' }}">₹{{ stock.price }} (S: {{ stock.score }})</span>
            </div>
        {% else %}
            <div style="text-align:center; font-size:12px; color:var(--mut); padding:10px;">
                सध्या मार्केटमध्ये गोंधळ आहे.
            </div>
        {% endfor %}
    </div>

    <!-- Selected Stock Analysis -->
    <div class="data-grid">
        <div class="data-box">
            <span class="label" id="price-label">{{ symbol }} PRICE</span>
            <div class="value" id="price-value">₹{{ price }}</div>
        </div>
        <div class="data-box">
            <span class="label">AI SCORE</span>
            <div class="value" id="score-value" style="color: var(--green)">{{ score }}</div>
        </div>
    </div>

    <div class="signal-area {{ signal_class }}" id="signal-area">
        {{ signal }}
    </div>

    <!-- 🔥 Advanced Trading Tools -->
    <div class="tools-box">
        <div class="tool-item">RSI (14) <b id="rsi-val" style="color:var(--org)">{{ rsi_val }}</b></div>
        <div class="tool-item">Volatility <b id="vol-val" style="color:var(--sky)">{{ vol_val }}</b></div>
    </div>
    
    <div class="trade-grid" style="margin-top:5px;">
        <div class="trade-box" style="background:rgba(0,0,0,0.2);padding:10px;border-radius:12px;border:1px dashed var(--org);text-align:center;">
            <div class="label">🎯 TARGET</div>
            <div class="value" id="target-value" style="color: var(--green);">₹{{ target }}</div>
        </div>
        <div class="trade-box" style="background:rgba(0,0,0,0.2);padding:10px;border-radius:12px;border:1px dashed var(--red);text-align:center;">
            <div class="label">🛑 STOP LOSS</div>
            <div class="value" id="stop-value" style="color: var(--red);">₹{{ stop_loss }}</div>
        </div>
    </div>
</div>

<div id="log">
    <div class="m a">नमस्कार बॉस, मी VARDAN 1. मार्केट स्कॅन करतोय. खाली चॅटमध्ये काहीही विचार.</div>
</div>

<form class="chat-form" id="f" onsubmit="event.preventDefault(); sendMessage();">
  <textarea id="in" rows="1" placeholder="बॉस, काय विचारताय?"></textarea>
  <button type="button" class="go" onclick="sendMessage()">➤</button>
</form>

<div id="set">
  <div class="sheet">
    <h2>सेटिंग्ज</h2>
    <label for="key">Gemini API Key</label>
    <input type="password" id="key" autocomplete="off" placeholder="AIza...">
    <div class="row">
      <button class="pri" onclick="saveKey()">सेव्ह करा</button>
      <button onclick="document.getElementById('set').classList.remove('open')">बंद</button>
    </div>
  </div>
</div>

<script>
// === Stock Selection JS ===
async function selectStock(symbol) {
    document.getElementById('price-label').innerText = symbol + " PRICE";
    document.getElementById('price-value').innerText = "...";
    document.getElementById('score-value').innerText = "...";
    document.getElementById('rsi-val').innerText = "...";
    document.getElementById('vol-val').innerText = "...";
    const signalArea = document.getElementById('signal-area');
    signalArea.innerText = "लोड होत आहे...";
    signalArea.className = "signal-area wait-signal";
    
    try {
        const response = await fetch(`/data?symbol=${symbol}`);
        const data = await response.json();
        
        document.getElementById('price-label').innerText = data.symbol + " PRICE";
        document.getElementById('price-value').innerText = "₹" + data.price;
        document.getElementById('score-value').innerText = data.score;
        document.getElementById('score-value').style.color = data.score > 0 ? "var(--green)" : "var(--red)";
        
        signalArea.innerText = data.signal;
        signalArea.className = "signal-area " + (data.signal.includes('BUY') ? 'buy-signal' : (data.signal.includes('SELL') ? 'sell-signal' : 'wait-signal'));
        
        document.getElementById('target-value').innerText = "₹" + data.target;
        document.getElementById('stop-value').innerText = "₹" + data.stop_loss;
        
        // Tools Update
        document.getElementById('rsi-val').innerText = data.rsi;
        document.getElementById('vol-val').innerText = data.vol + "%";
        
    } catch (e) {
        alert("डेटा आणता आला नाही.");
    }
}

// === Chat JS ===
const keyInput = document.getElementById('key');
keyInput.value = localStorage.getItem('geminiKey') || '';

function saveKey() {
    localStorage.setItem('geminiKey', keyInput.value.trim());
    document.getElementById('set').classList.remove('open');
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
    
    const apiKey = localStorage.getItem('geminiKey');
    if (!apiKey) {
        alert("आधी ⚙️ मध्ये Gemini API Key टाका, बॉस!");
        document.getElementById('set').classList.add('open');
        return;
    }
    
    addMessage('user', msg);
    input.value = '';
    input.style.height = 'auto';
    
    const botDiv = addMessage('bot', 'विचार करतोय...');
    
    const sysPrompt = `तू VARDAN 1 आहेस, बॉसचा AI ट्रेडिंग पार्टनर. तू फक्त भारतीय स्टॉक मार्केट, ट्रेडिंग स्ट्रॅटेजी, Stop-Loss, आणि नफा कमवण्याबद्दल बोलतोस. तू नेहमी मराठीत उत्तर देतोस. थोडक्यात आणि ठराविक उत्तर दे.`;
    
    try {
        const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=${apiKey}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                contents: [{ parts: [{ text: sysPrompt + "\n\nबॉसचा प्रश्न: " + msg }] }]
            })
        });
        const data = await res.json();
        const reply = data.candidates[0].content.parts[0].text;
        botDiv.innerText = reply;
    } catch (e) {
        botDiv.innerText = "AI शी कनेक्ट होता आलं नाही. API Key तपासा.";
        botDiv.style.color = "var(--red)";
    }
}

input.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
});
</script>

</body>
</html>
"""

INDIAN_STOCKS = {
    "RELIANCE.NS": "Reliance", "TCS.NS": "TCS", "HDFCBANK.NS": "HDFC Bank",
    "INFY.NS": "Infosys", "ICICIBANK.NS": "ICICI Bank", "SBIN.NS": "SBI",
    "BHARTIARTL.NS": "Airtel", "ITC.NS": "ITC", "LT.NS": "L&T",
    "HINDUNILVR.NS": "HUL", "AXISBANK.NS": "Axis Bank", "KOTAKBANK.NS": "Kotak",
    "TATAMOTORS.NS": "Tata Motors", "WIPRO.NS": "Wipro", "SUNPHARMA.NS": "Sun Pharma",
    "BAJFINANCE.NS": "Bajaj Finance", "MARUTI.NS": "Maruti", "M&M.NS": "M&M",
    "TITAN.NS": "Titan", "ASIANPAINT.NS": "Asian Paints", "ULTRACEMCO.NS": "UltraTech",
    "POWERGRID.NS": "Power Grid", "NTPC.NS": "NTPC", "ONGC.NS": "ONGC", "COALINDIA.NS": "Coal India"
}

TRADING_QUOTES = [
    "नियम १: १% पेक्षा जास्त रिस्क घेऊ नका.",
    "नियम २: Stop-Loss लावल्याशिवाय ट्रेड करू नका.",
    "नियम ३: भावनांना बळी पडू नका.",
    "नियम ४: जास्त ट्रेड करू नका.",
    "नियम ५: तोटा झाल्यावर बदला घ्यायची घाई करू नका."
]

def get_psychology_quote():
    return random.choice(TRADING_QUOTES)

def get_index_data(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="1d", interval="5m")
        if data.empty: return 0.0
        return round(data['Close'].iloc[-1], 2)
    except:
        return 0.0

def analyze_stock(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="5d", interval="1h")
        if data.empty or len(data) < 20: return None
        
        prices = data['Close'].values
        current_price = round(prices[-1], 2)
        momentum = prices[-1] - prices[-5]
        
        deltas = np.diff(prices[-15:])
        up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
        down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
        rsi = 100 - (100 / (1 + (up/down)))
        vol = np.std(prices[-10:]) / np.mean(prices[-10:]) * 100

        score = 0
        if momentum > 0: score += 1
        else: score -= 1
        if rsi > 70: score -= 1
        elif rsi < 30: score += 1
        if vol > 1.5: score = 0
            
        return {"symbol": symbol, "price": current_price, "score": score, "rsi": round(rsi,1), "vol": round(vol,2)}
    except:
        return None

def get_top_10():
    results = []
    for symbol in INDIAN_STOCKS.keys():
        data = analyze_stock(symbol)
        if data: 
            data['name'] = INDIAN_STOCKS[symbol]
            results.append(data)
    
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:10]

def get_market_data(symbol):
    stock = yf.Ticker(symbol)
    data = stock.history(period="5d", interval="1h")
    if data.empty or len(data) < 20: 
        return 0, 0, "WAIT ⏸️", "wait-signal", 0, 0
        
    prices = data['Close'].values
    current_price = round(prices[-1], 2)
    momentum = prices[-1] - prices[-5]
    
    deltas = np.diff(prices[-15:])
    up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
    down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
    rsi = 100 - (100 / (1 + (up/down)))
    vol = np.std(prices[-10:]) / np.mean(prices[-10:]) * 100

    score = 0
    if momentum > 0: score += 1
    else: score -= 1
    if rsi > 70: score -= 1
    elif rsi < 30: score += 1
    if vol > 1.5: score = 0
        
    if score >= 1:
        signal, signal_class = "BUY 🚀", "buy-signal"
    elif score <= -1:
        signal, signal_class = "SELL 🔻", "sell-signal"
    else:
        signal, signal_class = "WAIT ⏸️", "wait-signal"
        
    return current_price, score, signal, signal_class, round(rsi,1), round(vol,2)

def calculate_targets(price, signal):
    if "BUY" in signal:
        target = round(price * 1.02, 2)
        stop_loss = round(price * 0.99, 2)
    elif "SELL" in signal:
        target = round(price * 0.98, 2)
        stop_loss = round(price * 1.01, 2)
    else:
        target = price
        stop_loss = price
    return target, stop_loss

@app.route('/data', methods=['GET'])
def get_data():
    symbol = request.args.get('symbol', 'RELIANCE.NS')
    price, score, signal, signal_class, rsi, vol = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    
    return jsonify({
        "symbol": symbol,
        "price": price,
        "score": score,
        "signal": signal,
        "target": target,
        "stop_loss": stop_loss,
        "rsi": rsi,
        "vol": vol
    })

@app.route('/', methods=['GET', 'POST'])
def home():
    symbol = 'RELIANCE.NS'
    price, score, signal, signal_class, rsi, vol = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)
    quote = get_psychology_quote()
    top_stocks = get_top_10()
    
    # Live Index Data
    nifty = get_index_data("^NSEI")
    banknifty = get_index_data("^NSEBANK")
    sensex = get_index_data("^BSESN")

    return render_template_string(HTML_TEMPLATE, price=price, score=score, signal=signal, signal_class=signal_class, 
                                  symbol=symbol, quote=quote, target=target, stop_loss=stop_loss, top_stocks=top_stocks,
                                  rsi_val=rsi, vol_val=vol, nifty=nifty, banknifty=banknifty, sensex=sensex)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
