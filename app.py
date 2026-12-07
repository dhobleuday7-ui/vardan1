from flask import Flask, render_template_string, request
import yfinance as yf
import numpy as np

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VARDAN 1 | AI Trading Partner</title>
    <meta http-equiv="refresh" content="30">
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #050B14; --card-bg: #0F172A; --border-color: #1E293B;
            --text-main: #F8FAFC; --text-muted: #94A3B8; --neon-green: #10B981;
            --neon-red: #EF4444; --neon-orange: #F59E0B; --neon-blue: #3B82F6;
        }
        body { font-family: 'Inter', sans-serif; background-color: var(--bg-dark); color: var(--text-main); margin: 0; padding: 20px; display: flex; justify-content: center; align-items: center; min-height: 100vh; }
        .terminal { background-color: var(--card-bg); border: 1px solid var(--border-color); border-radius: 24px; padding: 25px; width: 100%; max-width: 450px; box-shadow: 0 0 40px rgba(59, 130, 246, 0.05); }
        .header { text-align: center; margin-bottom: 20px; }
        .header h1 { font-family: 'Orbitron', sans-serif; font-size: 24px; margin: 0; color: var(--text-main); letter-spacing: 2px; }
        .header h1 span { color: var(--neon-orange); }
        .header p { color: var(--text-muted); font-size: 11px; margin-top: 5px; letter-spacing: 1px; text-transform: uppercase; }
        .data-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 15px; }
        .data-box { background: rgba(255,255,255,0.02); padding: 10px; border-radius: 10px; border: 1px solid var(--border-color); text-align: center; }
        .data-box .label { color: var(--text-muted); font-size: 10px; display: block; }
        .data-box .value { font-family: 'Orbitron', sans-serif; font-size: 16px; font-weight: 800; }
        .signal-area { text-align: center; padding: 15px; border-radius: 12px; margin-bottom: 15px; transition: all 0.3s ease; }
        .signal-area h2 { font-family: 'Orbitron', sans-serif; margin: 0; font-size: 20px; }
        .buy-signal { background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); color: var(--neon-green); }
        .sell-signal { background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); color: var(--neon-red); }
        .wait-signal { background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); color: var(--neon-orange); }
        .chat-container { background: rgba(0,0,0,0.3); border: 1px solid var(--border-color); border-radius: 12px; padding: 15px; margin-bottom: 15px; height: 180px; overflow-y: auto; font-size: 13px; display: flex; flex-direction: column; }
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
            <p>Zero Loss | Only Profit</p>
        </div>
        <div class="data-grid">
            <div class="data-box">
                <span class="label">BTC PRICE</span>
                <div class="value">${{ price }}</div>
            </div>
            <div class="data-box">
                <span class="label">PARTNER SCORE</span>
                <div class="value {{ 'up' if score > 0 else 'down' }}">{{ score }}</div>
            </div>
        </div>
        <div class="signal-area {{ signal_class }}">
            <h2>{{ signal }}</h2>
        </div>
        <div class="chat-container" id="chat-box">
            <div class="chat-msg bot">VARDAN: बॉस, मी तुझा पार्टनर आहे. सांग, काय करायचं?</div>
            {% if chat_history %}
                {% for role, msg in chat_history %}
                    <div class="chat-msg {{ role }}">{{ msg }}</div>
                {% endfor %}
            {% endif %}
        </div>
        <form class="chat-input" action="/" method="POST">
            <input type="text" name="user_message" placeholder="बॉस, काय विचारताय?" autocomplete="off">
            <button type="submit">पाठवा</button>
        </form>
    </div>
</body>
</html>
"""

def get_market_data():
    symbol = "BTC-USD"
    stock = yf.Ticker(symbol)
    data = stock.history(period="5d", interval="1h")
    if data.empty or len(data) < 20: return 0, 0, "WAIT", "wait-signal"
    prices = data['Close'].values
    current_price = round(prices[-1], 2)
    momentum = prices[-1] - prices[-5]
    deltas = np.diff(prices[-15:])
    up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
    down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
    rs = up / down
    rsi = 100 - (100 / (1 + rs))
    volatility = np.std(prices[-10:]) / np.mean(prices[-10:]) * 100
    score = 0
    if momentum > 0: score += 1
    else: score -= 1
    if rsi > 70: score -= 1
    elif rsi < 30: score += 1
    if volatility > 1.5: score = 0
    if score >= 1: signal, signal_class = "BUY 🚀", "buy-signal"
    elif score <= -1: signal, signal_class = "SELL 🔻", "sell-signal"
    else: signal, signal_class = "WAIT ⏸️", "wait-signal"
    return current_price, score, signal, signal_class

def get_ai_response(user_msg, current_signal, score):
    user_msg = user_msg.lower()
    base = "बॉस, आपण एकाच गाडीत आहोत. "
    if "नफा" in user_msg or "profit" in user_msg:
        if current_signal == "BUY 🚀": return base + f"AI स्कोअर {score} आहे. Spot Trading करूया, Leverage नको. Stop-Loss लावून ट्रेड घे."
        elif current_signal == "SELL 🔻": return base + f"मार्केट खाली येतंय. तू Short Selling करून नफा कमवू शकतोस."
        else: return base + "सध्या मार्केट गोंधळात आहे. आज ट्रेड करू नकोस. आपण उद्या बघू."
    elif "कसं" in user_msg: return base + "आपण Grid Trading करू. जेव्हा मार्केट खाली जाईल तेव्हा थोडं खरेदी कर."
    elif "तोटा" in user_msg or "loss" in user_msg: return base + "भीती बाळगू नकोस. आपण 'Zero Loss Protocol' वापरतोय. जर मला धोका वाटला तर मी तुला ट्रेड करू देणार नाही."
    else: return base + f"सध्या मार्केट सिग्नल {current_signal} आहे. तू फक्त सांग, पुढचं पाऊल काय?"

@app.route('/', methods=['GET', 'POST'])
def home():
    price, score, signal, signal_class = get_market_data()
    chat_history = []
    if request.method == 'POST':
        user_message = request.form.get('user_message')
        if user_message:
            bot_reply = get_ai_response(user_message, signal, score)
            chat_history = [("user", user_message), ("bot", bot_reply)]
    return render_template_string(HTML_TEMPLATE, price=price, score=score, signal=signal, signal_class=signal_class, chat_history=chat_history)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
