from flask import Flask, render_template_string, request
import yfinance as yf
import numpy as np
import random

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VARDAN | Pro Trader Mindset</title>
    <meta http-equiv="refresh" content="60">
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #050B14; --card-bg: #0F172A; --border-color: #1E293B;
            --text-main: #F8FAFC; --text-muted: #94A3B8; --neon-green: #10B981;
            --neon-red: #EF4444; --neon-orange: #F59E0B; --neon-blue: #3B82F6;
            --neon-purple: #8B5CF6;
        }
        body { font-family: 'Inter', sans-serif; background-color: var(--bg-dark); color: var(--text-main); margin: 0; padding: 20px; display: flex; justify-content: center; align-items: flex-start; min-height: 100vh; }
        .terminal { background-color: var(--card-bg); border: 1px solid var(--border-color); border-radius: 24px; padding: 20px; width: 100%; max-width: 450px; box-shadow: 0 0 40px rgba(59, 130, 246, 0.05); }
        .header { text-align: center; margin-bottom: 15px; }
        .header h1 { font-family: 'Orbitron', sans-serif; font-size: 26px; margin: 0; color: var(--text-main); letter-spacing: 2px; }
        .header h1 span { color: var(--neon-orange); }
        .header p { color: var(--text-muted); font-size: 11px; margin-top: 5px; text-transform: uppercase; }
        
        .psychology-box { background: rgba(139, 92, 246, 0.1); border: 1px solid var(--neon-purple); border-radius: 12px; padding: 15px; margin-bottom: 15px; font-size: 13px; color: #E9D5FF; text-align: center; font-style: italic; }

        .data-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 15px; }
        .data-box { background: rgba(255,255,255,0.02); padding: 10px; border-radius: 10px; border: 1px solid var(--border-color); text-align: center; }
        .data-box .label { color: var(--text-muted); font-size: 10px; display: block; }
        .data-box .value { font-family: 'Orbitron', sans-serif; font-size: 16px; font-weight: 800; }

        .trade-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 15px; }
        .trade-box { background: rgba(0,0,0,0.2); padding: 10px; border-radius: 10px; border: 1px dashed var(--neon-orange); text-align: center; }
        .trade-box .label { font-size: 11px; color: var(--text-muted); }
        .trade-box .value { font-weight: bold; font-size: 15px; color: var(--neon-green); }

        .signal-area { text-align: center; padding: 15px; border-radius: 12px; margin-bottom: 15px; }
        .signal-area h2 { font-family: 'Orbitron', sans-serif; margin: 0; font-size: 20px; }
        .buy-signal { background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); color: var(--neon-green); }
        .sell-signal { background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); color: var(--neon-red); }
        .wait-signal { background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); color: var(--neon-orange); }

        .analysis-box { background: rgba(0,0,0,0.2); border-left: 3px solid var(--neon-orange); padding: 10px; border-radius: 6px; font-size: 12px; color: var(--text-muted); margin-bottom: 15px; }
        .analysis-box b { color: var(--text-main); display: block; margin-bottom: 4px; }

        .chat-container { background: rgba(0,0,0,0.3); border: 1px solid var(--border-color); border-radius: 12px; padding: 15px; margin-bottom: 15px; height: 160px; overflow-y: auto; font-size: 13px; display: flex; flex-direction: column; }
        .chat-msg { margin-bottom: 10px; padding: 8px 12px; border-radius: 10px; max-width: 85%; }
        .chat-msg.bot { background: rgba(59, 130, 246, 0.1); color: var(--neon-blue); align-self: flex-start; }
        .chat-msg.user { background: rgba(245, 158, 11, 0.1); color: var(--text-main); align-self: flex-end; }

        .chat-input { display: flex; gap: 8px; }
        .chat-input input { flex: 1; background: var(--bg-dark); border: 1px solid var(--border-color); color: var(--text-main); padding: 10px; border-radius: 8px; }
        .chat-input button { background: var(--neon-orange); color: #000; border: none; padding: 10px 15px; border-radius: 8px; font-weight: bold; cursor: pointer; }
    </style>
</head>
<body>
    <div class="terminal">
        <div class="header">
            <h1>VARDAN <span>1</span></h1>
            <p>Pro Trader | Zero Loss</p>
        </div>

        <div class="psychology-box">
            💡 {{ quote }}
        </div>

        <!-- Capital Input Section -->
        <form class="capital-box" action="/" method="POST">
            <label>तुमचं भांडवल (Capital) टाका (₹)</label>
            <input type="number" name="capital" value="{{ capital or 10000 }}" step="1000" min="100">
            <input type="hidden" name="action" value="set_capital">
            <input type="hidden" name="symbol" value="{{ symbol }}">
            <button type="submit">भांडवल सेट करा</button>
        </form>

        <div class="data-grid">
            <div class="data-box">
                <span class="label">{{ symbol }} PRICE</span>
                <div class="value">₹{{ price }}</div>
            </div>
            <div class="data-box">
                <span class="label">PARTNER SCORE</span>
                <div class="value {{ 'up' if score > 0 else 'down' }}">{{ score }}</div>
            </div>
        </div>

        <div class="signal-area {{ signal_class }}">
            <h2>{{ signal }}</h2>
        </div>
        
        <!-- Trading Strategy Box (Target & Stop-Loss) -->
        <div class="trade-grid">
            <div class="trade-box">
                <div class="label">🎯 TARGET (नफा)</div>
                <div class="value">₹{{ target }}</div>
            </div>
            <div class="trade-box" style="border-color: var(--neon-red);">
                <div class="label">🛑 STOP LOSS (तोटा)</div>
                <div class="value" style="color: var(--neon-red);">₹{{ stop_loss }}</div>
            </div>
        </div>
        
        <div class="analysis-box">
            <b>💡 प्लॅन (Trade Plan):</b> {{ bot_plan }}
        </div>

        <div class="chat-container" id="chat-box">
            <div class="chat-msg bot">VARDAN: बॉस, मी तुझा पार्टनर आहे. ट्रेडिंग हे मेंदूचं खेळ आहे. सांग, काय करायचं?</div>
            {% if chat_history %}
                {% for role, msg in chat_history %}
                    <div class="chat-msg {{ role }}">{{ msg }}</div>
                {% endfor %}
            {% endif %}
        </div>

        <form class="chat-input" action="/" method="POST">
            <input type="text" name="user_message" placeholder="बॉस, काय विचारताय?" autocomplete="off">
            <input type="hidden" name="symbol" value="{{ symbol }}">
            <button type="submit">पाठवा</button>
        </form>
    </div>
</body>
</html>
"""

# जगातल्या टॉप ट्रेडिंग पुस्तकांमधले सुवर्ण नियम
TRADING_QUOTES = [
    "नियम १: तुमच्या भांडवलाच्या १% किंवा २% पेक्षा जास्त एका ट्रेडमध्ये लावू नका (Risk Management).",
    "नियम २: Stop-Loss लावल्याशिवाय तुम्ही कधीही ट्रेड करू नये. ही तुमची लाईफलाईन आहे.",
    "नियम ३: भावनांना (Emotions) बळी पडू नका. जर तुम्ही घाबरत असाल किंवा खूप उत्साहित असाल, तर ट्रेड करू नका.",
    "नियम ४: जास्त ट्रेड करू नका (Overtrading). जेव्हा योग्य संधी असेल तेव्हाच ट्रेड करा, नाहीतर 'WAIT' करा.",
    "नियम ५: तोटा झाल्यावर बदला घ्यायची घाई करू नका. मार्केट आपलं काम करतंय, आपण शांत राहा.",
    "नियम ६: बातम्या (News) आणि मार्केटचा ट्रेंड यांच्याशी जुळवून घ्या. विरुद्ध दिशेने जाऊ नका.",
    "नियम ७: ट्रेडिंग हा अनुभवाचा खेळ आहे. रोज शिका, चुका सुधारा आणि पुढे जा."
]

def get_psychology_quote():
    return random.choice(TRADING_QUOTES)

def get_market_data(symbol):
    stock = yf.Ticker(symbol)
    data = stock.history(period="5d", interval="1h")
    if data.empty or len(data) < 20: 
        return 0, 0, "WAIT", "wait-signal", "No Plan"
        
    prices = data['Close'].values
    current_price = round(prices[-1], 2)
    momentum = prices[-1] - prices[-5]
    
    deltas = np.diff(prices[-15:])
    up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
    down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
    rsi = 100 - (100 / (1 + (up/down)))
    volatility = np.std(prices[-10:]) / np.mean(prices[-10:]) * 100

    score = 0
    if momentum > 0: score += 1
    else: score -= 1
    if rsi > 70: score -= 1
    elif rsi < 30: score += 1
    if volatility > 1.5: score = 0
        
    if score >= 1:
        signal, signal_class = "BUY 🚀", "buy-signal"
        bot_plan = f"बॉस, {symbol} साठी मार्केट वर जाण्याची चिन्हं आहेत. पण लक्षात ठेव, Stop-Loss लावल्याशिवाय खरेदी करू नकोस."
    elif score <= -1:
        signal, signal_class = "SELL 🔻", "sell-signal"
        bot_plan = f"बॉस, {symbol} मध्ये मार्केट खाली येतंय. ही वेळ आहे सावध राहण्याची."
    else:
        signal, signal_class = "WAIT ⏸️", "wait-signal"
        bot_plan = "बॉस, मार्केट गोंधळात आहे. प्रो ट्रेडर कधीच गोंधळलेल्या मार्केटमध्ये ट्रेड करत नाही."
        
    return current_price, score, signal, signal_class, bot_plan

def calculate_targets(price, signal):
    if "BUY" in signal:
        target = round(price * 1.02, 2)
        stop_loss = round(price * 0.99, 2)
    elif "SELL" in signal:
        target = round(price * 0.98, 2)
        stop_loss = round(price * 1.01, 2)
    else:
        target = 0
        stop_loss = 0
    return target, stop_loss

def get_ai_response(user_msg, current_signal, capital, symbol):
    user_msg = user_msg.lower()
    base = "बॉस, आपण एकाच गाडीत आहोत. "
    
    if "नफा" in user_msg or "profit" in user_msg:
        if "BUY" in current_signal: 
            profit = capital * 0.05
            return base + f"तुझं भांडवल ₹{capital} आहे. {symbol} साठी मी ₹{round(profit,2)} चा टार्गेट ठेवतो. Stop-Loss लावून ट्रेड घे."
        else: 
            return base + "सध्या मार्केट गुंतागुंतीचं आहे. आज ट्रेड करू नकोस."
    elif "नियम" in user_msg or "rule" in user_msg or "सायकॉलॉजी" in user_msg:
        return base + "ट्रेडिंगचा पहिला नियम म्हणजे 'Stop-Loss'. तुझं नुकसान २% पेक्षा जास्त होऊ देऊ नकोस. भावनांवर नियंत्रण ठेव."
    elif "तोटा" in user_msg or "loss" in user_msg: 
        return base + "भीती बाळगू नकोस. आपण 'Zero Loss Protocol' वापरतोय. प्रत्येक ट्रेडमध्ये Stop-Loss लावणं बंधनकारक आहे."
    else: 
        return base + f"सध्या {symbol} चा मार्केट सिग्नल {current_signal} आहे. पुढचं पाऊल काय?"

@app.route('/', methods=['GET', 'POST'])
def home():
    symbol = request.args.get('symbol', 'RELIANCE.NS')
    capital = 10000
    chat_history = []
    
    quote = get_psychology_quote()
    
    if request.method == 'POST':
        symbol = request.form.get('symbol', 'RELIANCE.NS')
        if 'action' in request.form and request.form['action'] == 'set_capital':
            capital = float(request.form.get('capital', 10000))
        elif 'user_message' in request.form:
            user_message = request.form.get('user_message')
            _, _, signal, _, _ = get_market_data(symbol)
            if user_message:
                bot_reply = get_ai_response(user_message, signal, capital, symbol)
                chat_history = [("user", user_message), ("bot", bot_reply)]

    price, score, signal, signal_class, bot_plan = get_market_data(symbol)
    target, stop_loss = calculate_targets(price, signal)

    return render_template_string(HTML_TEMPLATE, price=price, score=score, signal=signal, signal_class=signal_class, 
                                  bot_plan=bot_plan, chat_history=chat_history, capital=capital, symbol=symbol, 
                                  quote=quote, target=target, stop_loss=stop_loss)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
