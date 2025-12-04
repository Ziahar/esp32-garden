from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import json
from datetime import datetime

app = FastAPI(title="ESP32 Garden Monitor")
app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Зберігаємо останні 200 точок (приблизно 1.5–2 години при 30 сек)
history = []

@app.post("/")
async def receive_data(request: Request):
    try:
        data = await request.json()
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = {
            "time": timestamp,
            "temp": data.get("temp", 0),
            "hum": data.get("hum", 0),
            "soil": data.get("soil", 0)
        }
        history.append(entry)
        if len(history) > 200:
            history.pop(0)
        print(f"Отримано: {entry}")
        return {"status": "ok"}
    except Exception as e:
        return {"error": str(e)}

@app.get("/data")
def get_latest():
    if history:
        return history[-1]
    return {"temp": 0, "hum": 0, "soil": 0, "time": "--:--:--"}

@app.get("/history")
def get_history():
    return history

@app.get("/", response_class=HTMLResponse)
async def root():
    with open("static/index.html") as f:
        return f.read()
3. requirements.txt
txtfastapi
uvicorn[standard]
4. static/index.html (живий графік)
HTML<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>ESP32 Garden Monitor</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    body { background: #000; color: #0f0; font-family: Arial; margin: 20px; }
    h1 { text-align: center; }
    .chart { width: 95%; max-width: 1200px; margin: 20px auto; }
  </style>
</head>
<body>
  <h1>ESP32 Garden Monitor — Живі дані</h1>
  <div id="chart-temp" class="chart"></div>
  <div id="chart-soil" class="chart"></div>

<script>
const URL = "/history";

Plotly.newPlot('chart-temp', [
  {y:[], x:[], name:'Температура °C', line:{color:'#ff4444'}},
  {y:[], x:[], name:'Вологість повітря %', yaxis:'y2', line:{color:'#44ff44'}}
], {
  title: 'Температура та вологість повітря',
  yaxis: {title: '°C', side: 'left'},
  yaxis2: {title: '%', overlaying: 'y', side: 'right'},
  paper_bgcolor: '#000', plot_bgcolor: '#111', font:{color:'#0f0'}
});

Plotly.newPlot('chart-soil', [{
  y:[], x:[], name:'Вологість ґрунту (сирий сигнал 0–4095)', line:{color:'#ffff44'}
}], {
  title: 'Вологість ґрунту',
  paper_bgcolor: '#000', plot_bgcolor: '#111', font:{color:'#0f0'}
});

setInterval(async () => {
  try {
    const resp = await fetch(URL);
    const data = await resp.json();
    if (!data.length) return;

    const times = data.map(d => d.time);
    Plotly.react('chart-temp', [
      {y: data.map(d => d.temp), x: times},
      {y: data.map(d => d.hum), x: times}
    ], Plotly.d3.select('#chart-temp').data[0].layout);

    Plotly.react('chart-soil', [{
      y: data.map(d => d.soil), x: times
    }], Plotly.d3.select('#chart-soil').data[0].layout);

  } catch(e) { console.log(e); }
}, 5000);
</script>
</body>
</html>
