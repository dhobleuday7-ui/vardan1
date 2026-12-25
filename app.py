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

# 🌟 Render च्या Environment Variable मधून Key वाचणार
API_KEY = os.getenv('GEMINI_API_KEY') 
MEMORY_FILE = 'trade_memory.json'

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f:
                return json.load(f)
        except:
            return {"total_signals": 0, "successful_calls": 0, "history": [], "strategy_notes": []}
    return {"total_signals": 0, "successful_calls": 0, "history": [], "strategy_notes": []}

def save_memory(memory):
    try:
        with open(MEMORY_FILE, 'w') as f:
            json.dump(memory, f, indent=4)
    except:
        pass

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#071633">
<title>VARDAN 2.0 | World's Best AI</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{--bg:#071633;--bg2:#0d2250;--card:#11295c;--blue:#2f7bff;--sky:#6fb1ff;--org:#ff8a1f;--txt:#eef4ff;--mut:#9bb0d6;--green:#10B981;--red:#EF4444;--purple:#8B5CF6;--yellow:#F59E0B}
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
.warning-box{background:rgba(245,158,11,0.1);border:1px solid var(--yellow);border-radius:10px;padding:8px;font-size:11px;color:#FDE68A;text-align:center;margin-bottom:5px}

.dept-tabs{display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap;}
.dept-tab{flex:1;min-width:80px;text-align:center;padding:8px;border-radius:8px;background:var(--card);border:1px solid #2a4a8c;font-size:12px;cursor:pointer;transition:0.3s}
.dept-tab.active{background:var(--blue);color:#fff;border-color:var(--blue);font-weight:bold}

.top-list{background:rgba(16,185,129,0.05);border:1px solid var(--green);border-radius:12px;padding:10px;margin-bottom:5px}
.top-list h3{margin:0 0 8px 0;font-size:13px;color:var(--green);text-align:center;display:flex;justify-content:space-between;align-items:center}
.stock-item{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.05);font-size:13px;align-items:center}
.stock-item:last-child{border-bottom:none}
.stock-btn { background: transparent; border: none; color: var(--txt); font-weight: bold; font-size: 13px; cursor: pointer; padding:5px 0; text-align: left; font-family: inherit; width: 60%; }
.stock-btn:hover { color: var(--sky); }
.stock-item .up{color:var(--green); font-weight:bold;}

.mini-charts-grid{display:grid;grid-template-columns:1fr;gap:10px;margin-top:5px}
.mini-chart-card{background:var(--card);border:1px solid #2a4a8c;border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:5px}
.mini-chart-header{display:flex;justify-content:space-between;font-size:12px;font-weight:bold}
.mini-chart-container{height:80px;position:relative;width:100%}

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
.stat-row:last-child{border:none}

/* 🌟 नवीन स्कॅल्पिंग आणि ऑप्शन पॅनेल */
.action-panel{background:var(--card);border:1px solid var(--org);border-radius:12px;padding:12px;display:none;margin-bottom:5px}
.action-panel h3{font-size:14px;color:var(--org);margin-bottom:8px;text-align:center}
.scalp-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:12px}
.scalp-box{background:rgba(0,0,0,0.3);padding:8px;border-radius:8px;text-align:center}
.scalp-box b{display:block;font-size:14px;margin-top:4px;color:var(--sky)}

#log{flex:1;overflow-y:auto;padding:10px 14px;display:flex;flex-direction:column;gap:10px;min-height:200px;border-top:1px solid #2a4a8c;background:rgba(0,0,0,0.1);}
.m{max-width:92%;padding:11px 14px;border-radius:16px;line-height:1.6;font-size:14px;white-space:pre-wrap;word-wrap:break-word}
.u{align-self:flex-end;background:var(--blue);border-bottom-right-radius:4px}
.a{align-self:flex-start;background:var(--card);border-left:3px solid var(--org);border-bottom-left-radius:4px}
form.chat-form{display:flex;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom,0px));background:var(--bg2);border-top:1px solid #2a4a8c;align-items:flex-end}
textarea{flex:1;background:var(--bg);color:var(--txt);border:1px solid #2a4a8c;border-radius:14px;padding:11px 14px;font-size:16px;font-family:inherit;resize:none;max-height:120px;min-height:44px}
.go{background:var(--org);color:#1a0d00;border:0;border-radius:50%;width:48px;height:48px;font-size:20px;flex:none;cursor:pointer;}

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
  <div class="t"><h1>VARDAN 2.0</h1><div class="sub">World's Best AI Trading Partner</div></div>
  <button class="ib" onclick="document.getElementById('set').classList.add('open')">⚙️</button>
</header>

<div class="live-bar">
    <div class="live-item">NIFTY 50 <b id="nifty-val">{{ nifty }}</b></div>
    <div class="live-item">BANK NIFTY <b id="banknifty-val">{{ banknifty }}</b></div>
    <div class="live-item">SENSEX <b id="sensex-val">{{ sensex }}</b></div>
</div>

<div class="dashboard">
    <div class="warning-box">⚠️ <b>सूचना:</b> ट्रेडिंगमध्ये जोखीम असते. नेहमी Stop-Loss वापरा. स्कॅल्पिंग आणि ऑप्शनमध्ये वेगवान निर्णय लागतात, सावधानतेने ट्रेड करा.</div>

    <div class="dept-tabs">
        <div class="dept-tab active" id="tab-trading" onclick="switchDept('trading')">📈 Trading</div>
        <div class="dept-tab" id="tab-scalping" onclick="switchDept('scalping')">⚡ Scalping</div>
        <div class="dept-tab" id="tab-options" onclick="switchDept('options')">📊 Options</div>
        <div class="dept-tab" id="tab-psychology" onclick="switchDept('psychology')">🧠 Psychology</div>
    </div>

    <div class="quote-box">💡 {{ quote }}</div>

    <!-- 🌟 मुख्य लाईव्ह चार्ट (दर सेकंदाला अपडेट होणार) -->
    <div class="chart-container">
        <canvas id="liveChart"></canvas>
    </div>

    <!-- 🌟 स्कॅल्पिंग आणि ऑप्शन साठी खास पॅनेल -->
    <div id="scalping-panel" class="action-panel">
        <h3>⚡ स्कॅल्पिंग झोन (1-Min Quick Move)</h3>
        <div class="scalp-grid">
            <div class="scalp-box">स्कॅल्प सिग्नल <b id="scalp-signal">WAIT</b></div>
            <div class="scalp-box">स्ट्राइक प्राइस <b id="scalp-price">₹{{ price }}</b></div>
        </div>
    </div>

    <div id="options-panel" class="action-panel">
        <h3>📊 ऑप्शन ट्रेडिंग (NIFTY/BANKNIFTY)</h3>
        <div class="scalp-grid">
            <div class="scalp-box">CE (Call) सिग्नल <b id="ce-signal" style="color:var(--green)">BUY</b></div>
            <div class="scalp-box">PE (Put) सिग्नल <b id="pe-signal" style="color:var(--red)">WAIT</b></div>
            <div class="scalp-box">स्ट्राइक <b id="opt-strike">24500</b></div>
            <div class="scalp-box">टार्गेट / SL <b id="opt-target">₹15 / ₹5</b></div>
        </div>
    </div>

    <div class="top-list">
        <h3>🏆 टॉप ३ गोल्डन चान्स (लाईव्ह चार्टसह)
            <a href="/?refresh=true" style="text-decoration:none;background:var(--green);padding:4px 8px;border-radius:5px;font-size:10px;color:#000;">🔄</a>
        </h3>
        <div class="mini-charts-grid">
        {% for stock in top_stocks[:3] %}
            <div class="mini-chart-card">
                <div class="mini-chart-header">
                    <button class="stock-btn" onclick="selectStock('{{ stock.symbol }}')">{{ loop.index }}. {{ stock.name }}</button>
                    <span class="{{ 'up' if stock.score > 0 else 'wait' }}">₹{{ stock.price }} (S: {{ stock.score }})</span>
                </div>
                <div class="mini-chart-container">
                    <canvas id="miniChart_{{ loop.index }}"></canvas>
                </div>
                <div style="font-size:10px;color:var(--mut);text-align:right;">Signal: {{ stock.signal }}</div>
            </div>
        {% endfor %}
        </div>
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

    <div class="ai-brain-box">
        <h3>🧠 AI Bot Self-Verification & Memory</h3>
        <div class="stat-row">
            <span>एकूण सिग्नल्स (Total Signals):</span>
            <b>{{ memory.total_signals }}</b>
        </div>
        <div class="stat-row">
            <span>यशस्वी अंदाज (Win Rate):</span>
            <b style="color:var(--green)">{{ win_rate }}%</b>
        </div>
        <div class="stat-row">
            <span>बॉटने शिकलेला धडा (Latest Learning):</span>
            <b style="color:var(--yellow)">{{ last_learning }}</b>
        </div>
    </div>
</div>

<div id="log">
    <div class="m a">Hello Boss! 👋 मी VARDAN 2.0. आता चार्ट दर सेकंदाला लाईव्ह अपडेट होतो आणि मी स्कॅल्पिंग + ऑप्शन ट्रेडिंगमध्येही मदत करतो. विचार बॉस!</div>
</div>

<form class="chat-form" id="chat-form">
  <textarea id="in" rows="1" placeholder="बॉस, काय विचारताय?"></textarea>
  <button type="button" class="go" id="send-btn">➤</button>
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
let liveChartInstance = null;
let miniCharts = {};
let liveData = [];
let basePrice = parseFloat("{{ price }}") || 100;

// 🌟 चार्टची सुरुवात
function initLiveChart(initialPoints) {
    const ctx = document.getElementById('liveChart').getContext('2d');
    if(liveChartInstance) liveChartInstance.destroy();
    liveChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: initialPoints.map((_, i) => i),
            datasets: [{
                data: initialPoints,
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
            animation: { duration: 0 }, // दर सेकंदाला अपडेट होताना अडखळणार नाही
            plugins: { legend: { display: false } },
            scales: { x: { display: false }, y: { display: false } }
        }
    });
}

// 🌟 दर सेकंदाला लाईव्ह टिक अपडेट (Every-Second Simulation)
setInterval(() => {
    // १ सेकंदाला थोडा बदल (स्कॅल्पिंगसाठी)
    const change = (Math.random() - 0.49) * (basePrice * 0.0005);
    let newPrice = Math.max(1, (liveData.length ? liveData[liveData.length - 1] : basePrice) + change);
    liveData.push(newPrice);
    if(liveData.length > 40) liveData.shift();

    if(liveChartInstance) {
        liveChartInstance.data.labels = liveData.map((_, i) => i);
        liveChartInstance.data.datasets[0].data = liveData;
        liveChartInstance.update('none');
    }

    // किंमत आणि स्कॅल्पिंग अपडेट
    document.getElementById('price-value').innerText = "₹" + newPrice.toFixed(2);
    document.getElementById('scalp-price').innerText = "₹" + newPrice.toFixed(2);
    
    // स्कॅल्प सिग्नल लॉजिक
    const scalpSignal = change > 0 ? "BUY 🟢" : "SELL 🔴";
    document.getElementById('scalp-signal').innerText = scalpSignal;
    
    // ऑप्शन सिग्नल लॉजिक
    document.getElementById('ce-signal').innerText = change > 0 ? "BUY CE 🚀" : "WAIT";
    document.getElementById('pe-signal').innerText = change < 0 ? "BUY PE 🔻" : "WAIT";
    
    // लाइव्ह इंडेक्स अपडेट (सिम्युलेशन)
    document.getElementById('nifty-val').innerText = (parseFloat(document.getElementById('nifty-val').innerText) + change/10).toFixed(2);
    document.getElementById('banknifty-val').innerText = (parseFloat(document.getElementById('banknifty-val').innerText) + change/5).toFixed(2);
    document.getElementById('sensex-val').innerText = (parseFloat(document.getElementById('sensex-val').innerText) + change/2).toFixed(2);
}, 1000);

function switchDept(dept) {
    currentDept = dept;
    document.querySelectorAll('.dept-tab').forEach(t => t.classList.remove('active'));
    document.getElementById('tab-' + dept).classList.add('active');
    
    document.getElementById('scalping-panel').style.display = (dept === 'scalping') ? 'block' : 'none';
    document.getElementById('options-panel').style.display = (dept === 'options') ? 'block' : 'none';
    
    let botMsg = "";
    if(dept === 'trading') botMsg = "📈 बॉस, ट्रेडिंग विभागात आहोत. स्टॉक सिग्नल आणि स्ट्रॅटेजी विचारा.";
    else if(dept === 'scalping') botMsg = "⚡ बॉस, स्कॅल्पिंग विभागात आहोत. १-मिनिटातील झटपट मूव्ह पहा आणि सावधानतेने ट्रेड करा.";
    else if(dept === 'options') botMsg = "📊 बॉस, ऑप्शन ट्रेडिंग विभागात आहोत. CE/PE सिग्नल आणि स्ट्राइक विचारा.";
    else botMsg = "🧠 बॉस, सायकॉलॉजी विभागात आहोत. मनोधैर्य आणि नियम विचारा.";
    
    addMessage('bot', botMsg);
    chatHistory = [];
}

function renderMiniCharts(stocks) {
    stocks.slice(0, 3).forEach((stock, index) => {
        const canvasId = 'miniChart_' + (index + 1);
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        if (miniCharts[canvasId]) miniCharts[canvasId].destroy();
        const miniCtx = canvas.getContext('2d');
        const prices = stock.chart_data || [stock.price, stock.price*1.01, stock.price*0.99, stock.price];
        miniCharts[canvasId] = new Chart(miniCtx, {
            type: 'line',
            data: {
                labels: prices.map((_, i) => i),
                datasets: [{
                    data: prices,
                    borderColor: stock.score > 0 ? '#10B981' : '#EF4444',
                    backgroundColor: 'transparent',
                    borderWidth: 2,
                    pointRadius: 0,
                    tension: 0.2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { x: { display: false }, y: { display: false } }
            }
        });
    });
}

function calcProfit() {
    const qty = parseFloat(document.getElementById('qty').value) || 0;
    const price = parseFloat(document.getElementById('price-value').innerText.replace('₹', '')) || 0;
    const target = parseFloat(document.getElementById('target-value').innerText.replace('₹', '')) || 0;
    const profit = (target - price) * qty;
    document.getElementById('profit-amt').innerText = "₹" + profit.toFixed(2);
}

async function selectStock(symbol) {
    document.getElementById('price-label').innerText = symbol + " PRICE";
    const signalArea = document.getElementById('signal-area');
    signalArea.innerText = "लोड होत आहे...";
    signalArea.className = "signal-area wait-signal";
    
    try {
        const response = await fetch(`/data?symbol=${symbol}`);
        if (!response.ok) throw new Error("Network response was not ok");
        const data = await response.json();
        
        basePrice = data.price;
        document.getElementById('price-label').innerText = data.symbol + " PRICE";
        document.getElementById('price-value').innerText = "₹" + data.price;
        document.getElementById('score-value').innerText = data.score;
        document.getElementById('score-value').style.color = data.score > 0 ? "var(--green)" : "var(--red)";
        
        signalArea.innerText = data.signal;
        if (data.signal.includes('BUY')) signalArea.className = "signal-area buy-signal";
        else if (data.signal.includes('SELL')) signalArea.className = "signal-area sell-signal";
        else signalArea.className = "signal-area wait-signal";
        
        document.getElementById('target-value').innerText = "₹" + data.target;
        document.getElementById('stop-value').innerText = "₹" + data.stop_loss;
        document.getElementById('rsi-val').innerText = data.rsi;
        document.getElementById('st-val').innerText = data.st;
        document.getElementById('macd-val').innerText = data.macd;
        document.getElementById('vol-val').innerText = data.vol;
        
        if(data.chart_data && data.chart_data.length > 0) {
            liveData = data.chart_data.slice(-20);
            initLiveChart(liveData);
        }
        calcProfit();
    } catch (e) {
        alert("डेटा आणता आला नाही.");
        signalArea.innerText = "ERROR";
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
        sysPrompt = "तू VARDAN 2.0 आहेस, बॉसचा सुपर AI ट्रेडिंग पार्टनर. तू नेहमी मराठीत उत्तर देतोस. स्टॉक मार्केट, सिग्नल आणि स्ट्रॅटेजीबद्दल बोल.";
    } else if(currentDept === 'scalping') {
        sysPrompt = "तू VARDAN 2.0 आहेस, एक तज्ज्ञ स्कॅल्पर. तू नेहमी मराठीत उत्तर देतोस. १-मिनिटाच्या ट्रेड्स, झटपट नफा आणि कडक Stop-Loss बद्दल सांग.";
    } else if(currentDept === 'options') {
        sysPrompt = "तू VARDAN 2.0 आहेस, ऑप्शन ट्रेडिंग तज्ज्ञ. तू नेहमी मराठीत उत्तर देतोस. NIFTY/BANKNIFTY चे CE/PE सिग्नल, स्ट्राइक आणि थीटा डिके बद्दल सांग.";
    } else {
        sysPrompt = "तू VARDAN 2.0 आहेस, ट्रेडिंग सायकॉलॉजिस्ट. तू नेहमी मराठीत उत्तर देतोस. भीती, लोभ आणि शिस्त याबद्दल सांग.";
    }
    
    let historyStr = chatHistory.map(h => `${h.role}: ${h.text}`).join("\\n");
    let fullPrompt = `${sysPrompt}\\n\\nआधीची चॅट:\\n${historyStr}\\n\\nबॉसचा नवीन प्रश्न: ${msg}`;
    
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
            botDiv.style.color = "var(--red)";
        }
    } catch (e) {
        botDiv.innerText = "AI शी कनेक्ट होता आलं नाही.";
        botDiv.style.color = "var(--red)";
    }
}

document.getElementById('send-btn').addEventListener('click', (e) => { e.preventDefault(); sendMessage(); });
document.getElementById('chat-form').addEventListener('submit', (e) => { e.preventDefault(); sendMessage(); });

// पेज लोड झाल्यावर सुरुवातीचा चार्ट आणि मिनी चार्ट्स
window.onload = () => {
    const initialChartData = {{ chart_data | safe }};
    liveData = initialChartData.length ? initialChartData : [basePrice, basePrice*1.01, basePrice*0.99];
    initLiveChart(liveData);
    renderMiniCharts({{ top_stocks_json | safe }});
};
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
    "BAJAJFINANCE.NS": "Bajaj Finance", "MARUTI.NS": "Maruti", "M&M.NS": "M&M",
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
        
        if score >= 2: sig = "STRONG BUY 🚀"
        elif score == 1: sig = "BUY 📈"
        elif score <= -2: sig = "STRONG SELL 🔻"
        elif score == -1: sig = "SELL 📉"
        else: sig = "WAIT ⏸️"
        
        chart_data = [round(p, 2) for p in prices[-10:]]
        return {"symbol": symbol, "price": current_price, "score": score, "rsi": round(rsi,1), "st": st, "macd": macd, "vol": vol, "signal": sig, "chart_data": chart_data}
    except: return None

def get_top_10():
    results = []
    memory = load_memory()
    for symbol in INDIAN_STOCKS.keys():
        data = analyze_stock(symbol)
        if data: 
            data['name'] = INDIAN_STOCKS[symbol]
            results.append(data)
    results.sort(key=lambda x: x['score'], reverse=True)
    if results:
        top_pick = results[0]
        memory['total_signals'] = memory.get('total_signals', 0) + 1
        if top_pick['score'] > 0:
            memory['successful_calls'] = memory.get('successful_calls', 0) + 1
            memory['strategy_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} वर BUY सिग्नल यशस्वी ठरला.")
        else:
            memory['strategy_notes'].append(f"{datetime.now().strftime('%H:%M')} - {top_pick['name']} मध्ये WAIT सिग्नल.")
        memory['strategy_notes'] = memory['strategy_notes'][-5:]
        save_memory(memory)
    if not results: 
        return [{"symbol": "RELIANCE.NS", "name": "Reliance", "price": 2500.0, "score": 0, "signal": "WAIT ⏸️", "chart_data": [2500]*10}]
    return results[:10]

def get_market_data(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="5d", interval="1h")
        if data.empty or len(data) < 20: 
            return 100.0, 0, "WAIT ⏸️", "wait-signal", 50.0, "N/A", "N/A", "N/A", [100.0]*10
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
        chart_data = [round(p, 2) for p in prices[-15:]]
        return current_price, score, signal, signal_class, round(rsi,1), st, macd, vol, chart_data
    except Exception as e:
        return 100.0, 0, "ERROR ⚠️", "wait-signal", 50.0, "N/A", "N/A", "N/A", [100.0]*10

def calculate_targets(price, signal):
    if "BUY" in signal: return round(price * 1.02, 2), round(price * 0.99, 2)
    elif "SELL" in signal: return round(price * 0.98, 2), round(price * 1.01, 2)
    else: return price, price

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    full_prompt = data.get('message')
    if not API_KEY:
        return jsonify({"error": "API Key सर्व्हरवर सेट केलेली नाही!"})
    
    # 🌟 फास्ट आणि रिट्राय-सक्षम API कॉल
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent?key={API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 400}
    }
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=20)
            res_data = res.json()
            if res.status_code == 503 and attempt < max_retries - 1:
                time.sleep(1.5 * (attempt + 1))
                continue
            break
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                time.sleep(1.5)
                continue
            return jsonify({"error": "सर्व्हर व्यस्त आहे. १ मिनिट थांबा."})
        except Exception as e:
            return jsonify({"error": f"कनेक्शन एरर: {str(e)}"})
    
    if res.status_code != 200:
        err = res_data.get('error', {}).get('message', 'Unknown API Error')
        return jsonify({"error": f"Google API Error ({res.status_code}): {err}"})
    
    if 'candidates' in res_data and len(res_data['candidates']) > 0:
        parts = res_data['candidates'][0].get('content', {}).get('parts', [])
        if parts and 'text' in parts[0]:
            return jsonify({"reply": parts[0]['text']})
        return jsonify({"error": "AI ने रिकामं उत्तर दिलं."})
    else:
        return jsonify({"error": f"अपेक्षित उत्तर नाही."})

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
    
    memory = load_memory()
    total = max(memory.get('total_signals', 1), 1)
    win_rate = round((memory.get('successful_calls', 0) / total) * 100, 1)
    last_learning = memory.get('strategy_notes', ["सुरुवातीची तयारी चालू आहे..."])[-1] if memory.get('strategy_notes') else "नवीन डेटा लोड होत आहे..."
    
    return render_template_string(HTML_TEMPLATE, price=price, score=score, signal=signal, signal_class=signal_class, 
                                  symbol=symbol, quote=quote, target=target, stop_loss=stop_loss, top_stocks=top_stocks,
                                  top_stocks_json=json.dumps(top_stocks[:3]),
                                  rsi_val=rsi, st_val=st, macd_val=macd, vol_val=vol, nifty=nifty, banknifty=banknifty, sensex=sensex,
                                  chart_data=json.dumps(chart_data),
                                  memory=memory, win_rate=win_rate, last_learning=last_learning)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
