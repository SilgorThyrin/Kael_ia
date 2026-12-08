"""Dashboard web do Kael com gráficos em tempo real."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, render_template_string
from core.resource_dashboard import get_status_completo
from skills.skill_reinforcement import QTable
from core.vector_store import estatisticas as mem_stats

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Kael Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, sans-serif; background: #090D16; color: #E2E8F0; padding: 16px; }
.container { max-width: 900px; margin: 0 auto; }
h1 { color: #F8FAFC; font-size: 24px; margin-bottom: 16px; display: flex; align-items: center; gap: 8px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; margin-bottom: 16px; }
.card { background: #111827; border: 1px solid #1E293B; border-radius: 12px; padding: 16px; }
.card h2 { color: #93C5FD; font-size: 15px; margin-bottom: 10px; }
.metric { display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #1E293B; font-size: 13px; }
.metric:last-child { border-bottom: none; }
.metric-label { color: #94A3B8; }
.metric-value { color: #F8FAFC; font-weight: 600; }
.ok { color: #34D399; } .warn { color: #FBBF24; } .err { color: #F87171; }
.chart-box { height: 180px; margin-top: 8px; }
.btn { background: #2563EB; color: white; border: none; padding: 10px 20px; border-radius: 8px; cursor: pointer; font-size: 13px; margin-right: 8px; }
.btn:hover { background: #1D4ED8; }
.ts { color: #64748B; font-size: 11px; margin-top: 8px; }
</style>
</head>
<body>
<div class="container">
  <h1>🤖 Kael Dashboard</h1>
  <div class="grid">
    <div class="card">
      <h2>📊 Recursos</h2>
      <div id="rec"></div>
      <div class="chart-box"><canvas id="chartRec"></canvas></div>
    </div>
    <div class="card">
      <h2>🧠 Aprendizado</h2>
      <div id="apre"></div>
      <div class="chart-box"><canvas id="chartApre"></canvas></div>
    </div>
    <div class="card">
      <h2>💾 Memória</h2>
      <div id="mem"></div>
    </div>
  </div>
  <button class="btn" onclick="location.reload()">🔄 Atualizar</button>
  <button class="btn" onclick="window.open('/api/export','_blank')">📥 Exportar JSON</button>
  <div class="ts" id="ts"></div>
</div>
<script>
let chartRec, chartApre;
function render(data) {
  const r = data.recursos;
  const batCls = r.bateria.nivel<30?'err':r.bateria.nivel<80?'warn':'ok';
  const ramCls = r.ram.percentual>80?'err':r.ram.percentual>50?'warn':'ok';
  const cpuCls = r.cpu.uso_aprox>80?'err':r.cpu.uso_aprox>50?'warn':'ok';
  
  document.getElementById('rec').innerHTML = `
    <div class="metric"><span class="metric-label">Bateria</span><span class="metric-value ${batCls}">${r.bateria.nivel}% (${r.bateria.status})</span></div>
    <div class="metric"><span class="metric-label">RAM</span><span class="metric-value ${ramCls}">${r.ram.percentual}% (${r.ram.usada_mb}/${r.ram.total_mb} MB)</span></div>
    <div class="metric"><span class="metric-label">CPU</span><span class="metric-value ${cpuCls}">${r.cpu.uso_aprox}%</span></div>
    <div class="metric"><span class="metric-label">Pesado</span><span class="metric-value ${r.pode_pesado?'ok':'err'}">${r.pode_pesado?'✅':'❌'}</span></div>`;
  
  document.getElementById('apre').innerHTML = `
    <div class="metric"><span class="metric-label">Tipos</span><span class="metric-value">${data.aprendizado.tipos_tarefas}</span></div>
    <div class="metric"><span class="metric-label">Aprendizados</span><span class="metric-value">${data.aprendizado.total_aprendizados}</span></div>
    <div class="metric"><span class="metric-label">Cache</span><span class="metric-value">${data.cache_size}</span></div>
    <div class="metric"><span class="metric-label">APIs</span><span class="metric-value">${data.apis_configuradas}</span></div>`;
  
  document.getElementById('mem').innerHTML = `
    <div class="metric"><span class="metric-label">Memórias</span><span class="metric-value">${data.memoria.total_memorias}</span></div>
    <div class="metric"><span class="metric-label">Por tipo</span><span class="metric-value">${JSON.stringify(data.memoria.por_tipo)}</span></div>`;
  
  // Gráfico de recursos
  if (chartRec) chartRec.destroy();
  chartRec = new Chart(document.getElementById('chartRec'), {
    type: 'doughnut',
    data: {
      labels: ['Bateria', 'RAM usada', 'CPU'],
      datasets: [{ data: [r.bateria.nivel, r.ram.percentual, r.cpu.uso_aprox], backgroundColor: ['#34D399','#FBBF24','#F87171'] }]
    },
    options: { plugins: { legend: { labels: { color: '#E2E8F0' } } } }
  });
  
  // Gráfico de aprendizado
  if (chartApre) chartApre.destroy();
  const tipos = Object.keys(data.aprendizado.top_abordagens || {});
  const vals = Object.values(data.aprendizado.top_abordagens || {}).map(() => 1);
  chartApre = new Chart(document.getElementById('chartApre'), {
    type: 'bar',
    data: { labels: tipos.length?tipos:['sem dados'], datasets: [{ label: 'Abordagens', data: vals.length?vals:[0], backgroundColor: '#93C5FD' }] },
    options: { plugins: { legend: { labels: { color: '#E2E8F0' } } }, scales: { y: { ticks: { color: '#94A3B8' } }, x: { ticks: { color: '#94A3B8' } } } }
  });
  
  document.getElementById('ts').textContent = 'Atualizado: ' + new Date().toLocaleString('pt-BR');
}
fetch('/api/status').then(r=>r.json()).then(render).catch(e=>document.getElementById('rec').innerHTML='<span class="err">Erro: '+e+'</span>');
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/status')
def api_status():
    status = get_status_completo()
    q = QTable()
    status["aprendizado"] = q.estatisticas()
    status["memoria"] = mem_stats()
    return jsonify(status)

@app.route('/api/export')
def api_export():
    return jsonify(get_status_completo())

if __name__ == "__main__":
    print("🌐 Dashboard em http://127.0.0.1:8001")
    app.run(host="127.0.0.1", port=8001, debug=False)
