from flask import Flask, render_template_string, request, jsonify
import yfinance as yf
import numpy as np
import random
import json
import requests
import os

app = Flask(__name__)

# 🌟 Render च्या Environment Variable मधून Key वाचणार
API_KEY = os.getenv('GEMINI_API_KEY') 

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#071633">
<meta http-equiv="refresh" content="30">
<title>VARDAN 2.0 | World's Best AI</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{--bg:#071633;--bg2:#0d2250;--card:#11295c;--blue:#2f7bff;--sky:#6fb1ff;--org:#ff8a1f;--txt:#eef4ff;--mut:#9bb0d6;--green:#10B981;--red:#EF4444;--purple:#8B5CF6}
*{box-sizing:border-box;margin:0;-webkit-tap-highlight-color:transparent}
html,body{height:100%}
body{background:var(--bg);color:var(--txt);font-family:"Inter",sans-serif;display:flex;flex-direction:column;padding-top:env(safe-area-inset-top,0px)}
header{display:flex;align-items:center;gap:12px;padding:12px 16px;background:linear-gradient(135deg,var(--bg2),var(--bg));border-bottom:2px solid var(--org)}
.orb{width:38px;height:38px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffd7a8,var(--org) 45%,var(--blue) 100%);flex:none}
h1{font-size:20px;letter-spacing:.14em;font-weight:800;font-family:'Orbitron'}
.sub{font-size:12px;color:var(--mut)}
header div.t{flex:1}
.ib{background:var(--card);border:1px solid #2a4a8c;color:var(--txt);border-radius:12px;width:42px;height:42px;font-size:19px;cursor:pointer}

.live-bar{display:flex;justify-content:space-around;background:var(--bg2);padding:8px;font-size:11px;border-bottom:1px solid #2a4a8c;}
.live-item{text-align:center;}
.live-item b{display:block;color:var(--sky);}

.dashboard{padding:15px;display:flex;flex-direction:column;gap:12px;flex:none}
.quote-box{background:rgba(139, 92, 246, 0.1);border:1px solid var(--purple);border-radius:12px;padding:10px;font-size:12px;color:#E9D5FF;text-align:center;font-style:italic}

.dept-tabs{display:flex;gap:8px;margin-bottom:10px;}
.dept-tab{flex:1;text-align:center;padding:8px;border-radius:8px;background:var(--card);border:1px solid #2a4a8c;font-size:12px;cursor:pointer;transition:0.3s}
.dept-tab.active{background:var(--blue);color:#fff;border-color:var(--blue);font-weight:bold}

.top-list{background:rgba(16,185,129,0.05);border:1px solid var(--green);border-radius:12px;padding:10px;margin-bottom:5px}
.top-list h3{margin:0 0 8px 0;font-size:13px;color:var(--green);text-align:center;display:flex;justify-content:space-between;align-items:center}
.stock-item{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.05);font-size:13px;align-items:center}
.stock-item:last-child{border-bottom:none}
.stock-btn { background: transparent; border: none; color: var(--txt); font-weight: bold; font-size: 13px; cursor: pointer; padding: 5px 0; text-align: left; font-family: inherit; width: 60%; }
.stock-btn:hover { color: var(--sky); }
.stock-item .up{color:var(--green); font-weight:bold;}

.data-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.data-box{background:var(--card);padding:12px;border-radius:12px;border:1px solid #2a4a8c;text-align:center}
.data-box .label{color:var(--mut);font-size:11px;display:block;margin-bottom:5px}
.data-box .value{font-family:'Orbitron';font-size:16px;font-weight:800}
.signal-area{text-align:center;padding:12px;border-radius:12px;font-family:'Orbitron';font-size:18px;font-weight:800}
.buy-signal{background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.3);color:var(--green)}
.sell-signal{background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);color:var(--red)}
.wait-signal{background:rgba(245,158,11,0.1);border:1px solid rgba(245,158,11,0.3);color:var(--org)}
from flask import Flask, render_template_string, request, jsonify
import yfinance as yf
import numpy as np
import random
import json
import requests
import os

app = Flask(__name__)

# 🌟 Render च्या Environment Variable मधून Key वाचणार
API_KEY = os.getenv('GEMINI_API_KEY') 

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#071633">
<meta http-equiv="refresh" content="30">
<title>VARDAN 2.0 | World's Best AI</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{--bg:#071633;--bg2:#0d2250;--card:#11295c;--blue:#2f7bff;--sky:#6fb1ff;--org:#ff8a1f;--txt:#eef4ff;--mut:#9bb0d6;--green:#10B981;--red:#EF4444;--purple:#8B5CF6}
*{box-sizing:border-box;margin:0;-webkit-tap-highlight-color:transparent}
html,body{height:100%}
body{background:var(--bg);color:var(--txt);font-family:"Inter",sans-serif;display:flex;flex-direction:column;padding-top:env(safe-area-inset-top,0px)}
header{display:flex;align-items:center;gap:12px;padding:12px 16px;background:linear-gradient(135deg,var(--bg2),var(--bg));border-bottom:2px solid var(--org)}
.orb{width:38px;height:38px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffd7a8,var(--org) 45%,var(--blue) 100%);flex:none}
h1{font-size:20px;letter-spacing:.14em;font-weight:800;font-family:'Orbitron'}
.sub{font-size:12px;color:var(--mut)}
header div.t{flex:1}
.ib{background:var(--card);border:1px solid #2a4a8c;color:var(--txt);border-radius:12px;width:42px;height:42px;font-size:19px;cursor:pointer}

.live-bar{display:flex;justify-content:space-around;background:var(--bg2);padding:8px;font-size:11px;border-bottom:1px solid #2a4a8c;}
.live-item{text-align:center;}
.live-item b{display:block;color:var(--sky);}

.dashboard{padding:15px;display:flex;flex-direction:column;gap:12px;flex:none}
.quote-box{background:rgba(139, 92, 246, 0.1);border:1px solid var(--purple);border-radius:12px;padding:10px;font-size:12px;color:#E9D5FF;text-align:center;font-style:italic}

.dept-tabs{display:flex;gap:8px;margin-bottom:10px;}
.dept-tab{flex:1;text-align:center;padding:8px;border-radius:8px;background:var(--card);border:1px solid #2a4a8c;font-size:12px;cursor:pointer;transition:0.3s}
.dept-tab.active{background:var(--blue);color:#fff;border-color:var(--blue);font-weight:bold}

.top-list{background:rgba(16,185,129,0.05);border:1px solid var(--green);border-radius:12px;padding:10px;margin-bottom:5px}
.top-list h3{margin:0 0 8px 0;font-size:13px;color:var(--green);text-align:center;display:flex;justify-content:space-between;align-items:center}
.stock-item{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.05);font-size:13px;align-items:center}
.stock-item:last-child{border-bottom:none}
.stock-btn { background: transparent; border: none; color: var(--txt); font-weight: bold; font-size: 13px; cursor: pointer; padding: 5px 0; text-align: left; font-family: inherit; width: 60%; }
.stock-btn:hover { color: var(--sky); }
.stock-item .up{color:var(--green); font-weight:bold;}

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

.chart-container{background:var(--card);border-radius:12px;border:1px solid #2a4a8c;padding:10px;margin-bottom:5px;height:150px;position:relative;}

.profit-calc{display:flex;gap:10px;align-items:center;background:rgba(16,185,129,0.1);padding:10px;border-radius:12px;border:1px solid var(--green);}
.profit-calc input{flex:1;background:var(--bg);border:1px solid #2a4a8c;color:var(--txt);padding:8px;border-radius:8px;text-align:center;}
.profit-calc div{flex:1;text-align:center;font-weight:bold;color:var(--green);}

.trade-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:5px;}
.trade-box{background:rgba(0,0,0,0.2);padding:10px;border-radius:12px;border:1px dashed var(--org);text-align:center;}
.trade-box .label{font-size:11px;color:var(--mut)}
.trade-box .value{font-weight:bold;font-size:15px;font-family:'Orbitron'}

#log{flex:1;overflow-y:auto;padding:10px 14px;display:flex;flex-direction:column;gap:10px;min-height:200px;border-top:1px solid #2a4a8c;background:rgba(0,0,0,0.1);}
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
  <div class="t"><h1>VARDAN 2.0</h1><div class="sub">World's Best AI</div></div>
  <button class="ib" onclick="document.getElementById('set').classList.add('open')">⚙️</button>
</header>

<div class="live-bar">
    <div class="live-item">NIFTY 50 <b>{{ nifty }}</b></div>
    <div class="live-item">BANK NIFTY <b>{{ banknifty }}</b></div>
    <div class="live-item">SENSEX <b>{{ sensex }}</b></div>
</div>

<div class="dashboard">
    <div class="dept-tabs">
        <div class="dept-tab active" id="tab-trading" onclick="switchDept('trading')">📈 Trading</div>
        <div class="dept-tab" id="tab-psychology" onclick="switchDept('psychology')">🧠 Psychology</div>
    </div>

    <div class="quote-box">💡 {{ quote }}</div>

    <div class="chart-container">
        <canvas id="liveChart"></canvas>
    </div>

    <div class="top-list">
        <h3>🏆 टॉप १० गोल्डन चान्स
            <a href="/?refresh=true" style="text-decoration:none;background:var(--green);padding:4px 8px;border-radius:5px;font-size:10px;color:#000;">🔄</a>
        </h3>
        {% for stock in top_stocks %}
            <div class="stock-item">
                <button class="stock-btn" onclick="selectStock('{{ stock.symbol }}')">{{ loop.index }}. {{ stock.name }}</button>
                <span class="{{ 'up' if stock.score > 0 else 'wait' }}">₹{{ stock.price }} (S: {{ stock.score }})</span>
            </div>
        {% endfor %}
    </div>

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

    <div class="tools-box">
        <div class="tool-item">RSI <b id="rsi-val" style="color:var(--org)">{{ rsi_val }}</b></div>
        <div class="tool-item">SuperTrend <b id="st-val" style="color:var(--sky)">{{ st_val }}</b></div>
        <div class="tool-item">MACD <b id="macd-val" style="color:var(--green)">{{ macd_val }}</b></div>
        <div class="tool-item">Volume <b id="vol-val" style="color:var(--purple)">{{ vol_val }}</b></div>
    </div>
    
    <div class="profit-calc">
        <span style="font-size:12px;color:var(--mut)">Qty:</span>
        <input type="number" id="qty" value="10" oninput="calcProfit()">
        <span style="font-size:12px;color:var(--mut)">Profit:</span>
        <div id="profit-amt">₹0</div>
    </div>

    <div class="trade-grid">
        <div class="trade-box">
            <div class="label">🎯 TARGET</div>
            <div class="value" id="target-value" style="color: var(--green);">₹{{ target }}</div>
        </div>
        <div class="trade-box" style="border-color: var(--red);">
            <div class="label">🛑 STOP LOSS</div>
            <div class="value" id="stop-value" style="color: var(--red);">₹{{ stop_loss }}</div>
        </div>
    </div>
</div>

<div id="log">
    <div class="m a">Hello Boss! 👋 मी VARDAN 2.0. जगातला सर्वोत्तम AI ट्रेडिंग पार्टनर. तू मला विचार, मी तुला नक्की सांगेन!</div>
</div>

<form class="chat-form" id="f" onsubmit="event.preventDefault(); sendMessage();">
  <textarea id="in" rows="1" placeholder="बॉस, काय विचारताय?"></textarea>
  <button type="button" class="go" onclick="sendMessage()">➤</button>
</form>

<div id="set">
  <div class="sheet">
    <h2>सेटिंग्ज</h2>
    <label>API Key सर्व्हरवर सुरक्षित आहे.</label>
    <div class="row">
      <button onclick="document.getElementById('set').classList.remove('open')">बंद</button>
    </div>
  </div>
</div>

<script>
let currentDept = 'trading';
let chatHistory = [];

function switchDept(dept) {
    currentDept = dept;
    document.querySelectorAll('.dept-tab').forEach(t => t.classList.remove('active'));
    document.getElementById('tab-' + dept).classList.add('active');
    
    let botMsg = "";
    if(dept === 'trading') botMsg = "📈 बॉस, आता आपण ट्रेडिंग विभागात आहोत. स्टॉक सिग्नल आणि स्ट्रॅटेजी विचारा.";
    else botMsg = "🧠 बॉस, आता आपण सायकॉलॉजी विभागात आहोत. मनोधैर्य आणि नियम विचारा.";
    
    addMessage('bot', botMsg);
    chatHistory = [];
}

let chart;
const ctx = document.getElementById('liveChart').getContext('2d');
function updateChart(dataPoints) {
    if(chart) chart.destroy();
    chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dataPoints.map((_, i) => i),
            datasets: [{
                data: dataPoints,
                borderColor: '#ff8a1f',
                backgroundColor: 'rgba(255, 138, 31, 0.1)',
                borderWidth: 2,
                fill: true,
                pointRadius: 0,
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { display: false }, y: { display: false } }
        }
    });
}

let currentPrice = {{ price }};
updateChart([currentPrice, currentPrice*1.01, currentPrice*0.99, currentPrice, currentPrice*1.02]);

function calcProfit() {
    const qty = parseFloat(document.getElementById('qty').value) || 0;
    const price = parseFloat(document.getElementById('price-value').innerText.replace('₹', '')) || 0;
    const target = parseFloat(document.getElementById('target-value').innerText.replace('₹', '')) || 0;
    const profit = (target - price) * qty;
    document.getElementById('profit-amt').innerText = "₹" + profit.toFixed(2);
}

async function selectStock(symbol) {
    document.getElementById('price-label').innerText = symbol + " PRICE";
    document.getElementById('price-value').innerText = "...";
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
        document.getElementById('rsi-val').innerText = data.rsi;
        document.getElementById('st-val').innerText = data.st;
        document.getElementById('macd-val').innerText = data.macd;
        document.getElementById('vol-val').innerText = data.vol;
        
        updateChart(data.chart_data);
        calcProfit();
        
    } catch (e) {
        alert("डेटा आणता आला नाही.");
    }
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
    
    addMessage('user', msg);
    input.value = '';
    const botDiv = addMessage('bot', 'विचार करतोय...');
    
    chatHistory.push({"role": "user", "text": msg});
    if(chatHistory.length > 5) chatHistory.shift();
    
    let sysPrompt = "";
    if(currentDept === 'trading') {
        sysPrompt = `तू VARDAN 2.0 आहेस, बॉसचा सुपर AI ट्रेडिंग पार्टनर. तू फक्त स्टॉक मार्केट, सिग्नल, Stop-Loss आणि स्ट्रॅटेजीबद्दल बोलतोस. तू नेहमी मराठीत उत्तर देतोस. तुझ्याकडे स्वतःची स्ट्रॅटेजी आहे. तू जगातल्या टॉप ट्रेडर्ससारखा विचार कर.`;
    } else {
        sysPrompt = `तू VARDAN 2.0 आहेस, बॉसचा सुपर AI सायकॉलॉजिस्ट. तू फक्त ट्रेडिंगची भीती, लोभ, आणि मानसिकता याबद्दल बोलतोस. तू नेहमी मराठीत उत्तर देतोस. तू बॉसला शांत राहायला सांगतोस.`;
    }
    
    let historyStr = chatHistory.map(h => `${h.role}: ${h.text}`).join("\n");
    let fullPrompt = `${sysPrompt}\n\nआधीची चॅट:\n${historyStr}\n\nबॉसचा नवीन प्रश्न: ${msg}`;
    
    try {
        const res = await fetch(`/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: fullPrompt })
        });
        const data = await res.json();
        
        if(data.reply) {
            botDiv.innerText = data.reply;
            chatHistory.push({"role": "bot", "text": data.reply});
        } else {
            botDiv.innerText = data.error || "API ने रिकामं उत्तर दिलं.";
        }
    } catch (e) {
        botDiv.innerText = "AI शी कनेक्ट होता आलं नाही.";
        botDiv.style.color = "var(--red)";
    }
}
</script>
</body>
</html>
"""

# --- BACKEND ---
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

TRADING_QUOTES = ["नियम १: २% पेक्षा जास्त रिस्क घेऊ नका.", "नियम २: Stop-Loss लावल्याशिवाय ट्रेड करू नका.", "नियम ३: भावनांना बळी पडू नका."]

def get_psychology_quote(): return random.choice(TRADING_QUOTES)

def get_index_data(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="1d", interval="5m")
        if data.empty: return "N/A"
        return str(round(data['Close'].iloc[-1], 2))
    except: return "N/A"

def calculate_supertrend(prices, multiplier=3, period=10):
    try:
        hl2 = (prices + prices) / 2
        atr = np.mean(np.abs(np.diff(prices[-period:])))
        upper_band = hl2[-1] + multiplier * atr
        lower_band = hl2[-1] - multiplier * atr
        if prices[-1] > upper_band: return "BUY"
        elif prices[-1] < lower_band: return "SELL"
        else: return "NEUTRAL"
    except: return "N/A"

def calculate_macd(prices):
    try:
        ema12 = np.mean(prices[-12:])
        ema26 = np.mean(prices[-26:])
        macd = ema12 - ema26
        if macd > 0: return "Bullish (+)"
        else: return "Bearish (-)"
    except: return "N/A"

def calculate_volume(volumes):
    try:
        avg_vol = np.mean(volumes[-20:])
        current_vol = volumes[-1]
        if current_vol > avg_vol * 1.5: return "High (Spike)"
        else: return "Normal"
    except: return "N/A"

def analyze_stock(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="5d", interval="1h")
        if data.empty or len(data) < 20: return None
        prices = data['Close'].values
        volumes = data['Volume'].values
        current_price = round(prices[-1], 2)
        momentum = prices[-1] - prices[-5]
        deltas = np.diff(prices[-15:])
        up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
        down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
        rsi = 100 - (100 / (1 + (up/down)))
        st = calculate_supertrend(prices)
        macd = calculate_macd(prices)
        vol = calculate_volume(volumes)
        score = 0
        if momentum > 0: score += 1
        else: score -= 1
        if rsi > 70: score -= 1
        elif rsi < 30: score += 1
        if "BUY" in st: score += 1
        elif "SELL" in st: score -= 1
        if "Bullish" in macd: score += 1
        elif "Bearish" in macd: score -= 1
        if "High" in vol: score += 1
        return {"symbol": symbol, "price": current_price, "score": score, "rsi": round(rsi,1), "st": st, "macd": macd, "vol": vol}
    except: return None

def get_top_10():
    results = []
    for symbol in INDIAN_STOCKS.keys():
        data = analyze_stock(symbol)
        if data: 
            data['name'] = INDIAN_STOCKS[symbol]
            results.append(data)
    results.sort(key=lambda x: x['score'], reverse=True)
    if not results: return [{"symbol": "RELIANCE.NS", "name": "Reliance", "price": 2500.0, "score": 0}]
    return results[:10]

def get_market_data(symbol):
    stock = yf.Ticker(symbol)
    data = stock.history(period="5d", interval="1h")
    if data.empty or len(data) < 20: 
        return 0, 0, "WAIT ⏸️", "wait-signal", 0, "N/A", "N/A", "N/A", [0,0,0,0,0]
    prices = data['Close'].values
    volumes = data['Volume'].values
    current_price = round(prices[-1], 2)
    momentum = prices[-1] - prices[-5]
    deltas = np.diff(prices[-15:])
    up = deltas[deltas > 0].sum() / 14 if len(deltas[deltas > 0]) > 0 else 0
    down = -deltas[deltas < 0].sum() / 14 if len(deltas[deltas < 0]) > 0 else 1
    rsi = 100 - (100 / (1 + (up/down)))
    st = calculate_supertrend(prices)
    macd = calculate_macd(prices)
    vol = calculate_volume(volumes)
    score = 0
    if momentum > 0: score += 1
    else: score -= 1
    if rsi > 70: score -= 1
    elif rsi < 30: score += 1
    if "BUY" in st: score += 1
    elif "SELL" in st: score -= 1
    if "Bullish" in macd: score += 1
    elif "Bearish" in macd: score -= 1
    if "High" in vol: score += 1
    if score >= 2: signal, signal_class = "STRONG BUY 🚀", "buy-signal"
    elif score == 1: signal, signal_class = "BUY 📈", "buy-signal"
    elif score <= -2: signal, signal_class = "STRONG SELL 🔻", "sell-signal"
    elif score == -1: signal, signal_class = "SELL 📉", "sell-signal"
    else: signal, signal_class = "WAIT ⏸️", "wait-signal"
    chart_data = [round(p, 2) for p in prices[-10:]]
    return current_price, score, signal, signal_class, round(rsi,1), st, macd, vol, chart_data

def calculate_targets(price, signal):
    if "BUY" in signal: return round(price * 1.02, 2), round(price * 0.99, 2)
    elif "SELL" in signal: return round(price * 0.98, 2), round(price * 1.01, 2)
    else: return price, price

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    full_prompt = data.get('message')
    
    # 🌟 Key थेट Environment Variable मधून वाचली
    if not API_KEY:
        return jsonify({"error": "API Key सर्व्हरवर सेट केलेली नाही!"})
    
    try:
        res = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={API_KEY}", 
            headers={"Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": full_prompt}]}]}
        )
        res_data = res.json()
        if 'candidates' in res_data:
            reply = res_data['candidates'][0]['content']['parts'][0]['text']
            return jsonify({"reply": reply})
        else:
            return jsonify({"error": res_data.get('error', {}).get('message', 'API Error')})
    except Exception as e:
        return jsonify({"error": "बॉस, सध्या AI शी कनेक्ट होता येत नाही. कृपया थोड्या वेळाने प्रयत्न करा."})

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
    quote = get_psychology_quote()
    top_stocks = get_top_10()
    nifty = get_index_data("^NSEI")
    banknifty = get_index_data("^NSEBANK")
    sensex = get_index_data("^BSESN")
    
    return render_template_string(HTML_TEMPLATE, price=price, score=score, signal=signal, signal_class=signal_class, 
                                  symbol=symbol, quote=quote, target=target, stop_loss=stop_loss, top_stocks=top_stocks,
                                  rsi_val=rsi, st_val=st, macd_val=macd, vol_val=vol, nifty=nifty, banknifty=banknifty, sensex=sensex,
                                  chart_data=json.dumps(chart_data))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
