"""Dashboard web do Kael - monitoramento remoto via navegador."""
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, render_template_string
from core.resource_dashboard import get_status_completo
from skills.skill_reinforcement import QTable

app = Flask(__name__)

HTML_DASHBOARD = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Kael Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #090D16;
            color: #E2E8F0;
            padding: 20px;
        }
        .container { max-width: 800px; margin: 0 auto; }
        h1 {
            color: #F8FAFC;
            font-size: 28px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .card {
            background: #111827;
            border: 1px solid #1E293B;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 16px;
        }
        .card h2 {
            color: #93C5FD;
            font-size: 18px;
            margin-bottom: 12px;
        }
        .metric {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #1E293B;
        }
        .metric:last-child { border-bottom: none; }
        .metric-label { color: #94A3B8; }
        .metric-value { color: #F8FAFC; font-weight: 600; }
        .status-ok { color: #34D399; }
        .status-warn { color: #FBBF24; }
        .status-err { color: #F87171; }
        .refresh-btn {
            background: #2563EB;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            margin-top: 10px;
        }
        .refresh-btn:hover { background: #1D4ED8; }
        .timestamp {
            color: #64748B;
            font-size: 12px;
            margin-top: 10px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 Kael Dashboard</h1>
        <div class="card">
            <h2>📊 Recursos do Sistema</h2>
            <div id="recursos">Carregando...</div>
        </div>
        <div class="card">
            <h2>🧠 Aprendizado</h2>
            <div id="aprendizado">Carregando...</div>
        </div>
        <div class="card">
            <h2>⚡ Cache LLM</h2>
            <div id="cache">Carregando...</div>
        </div>
        <button class="refresh-btn" onclick="location.reload()">🔄 Atualizar</button>
        <div class="timestamp" id="timestamp"></div>
    </div>
    <script>
        fetch('/api/status')
            .then(r => r.json())
            .then(data => {
                const r = data.recursos;
                document.getElementById('recursos').innerHTML = `
                    <div class="metric"><span class="metric-label">Bateria</span><span class="metric-value ${r.bateria.nivel < 30 ? 'status-err' : r.bateria.nivel < 80 ? 'status-warn' : 'status-ok'}">${r.bateria.nivel}% (${r.bateria.status})</span></div>
                    <div class="metric"><span class="metric-label">RAM</span><span class="metric-value ${r.ram.percentual > 80 ? 'status-err' : r.ram.percentual > 50 ? 'status-warn' : 'status-ok'}">${r.ram.percentual}% (${r.ram.usada_mb}/${r.ram.total_mb} MB)</span></div>
                    <div class="metric"><span class="metric-label">CPU</span><span class="metric-value ${r.cpu.uso_aprox > 80 ? 'status-err' : r.cpu.uso_aprox > 50 ? 'status-warn' : 'status-ok'}">${r.cpu.uso_aprox}%</span></div>
                    <div class="metric"><span class="metric-label">Tarefas pesadas</span><span class="metric-value ${r.pode_pesado ? 'status-ok' : 'status-err'}">${r.pode_pesado ? '✅ Permitido' : '❌ Bloqueado'}</span></div>
                `;
                document.getElementById('aprendizado').innerHTML = `
                    <div class="metric"><span class="metric-label">Tipos de tarefas</span><span class="metric-value">${data.aprendizado.tipos_tarefas}</span></div>
                    <div class="metric"><span class="metric-label">Total aprendizados</span><span class="metric-value">${data.aprendizado.total_aprendizados}</span></div>
                `;
                document.getElementById('cache').innerHTML = `
                    <div class="metric"><span class="metric-label">Entradas em cache</span><span class="metric-value">${data.cache_size}</span></div>
                    <div class="metric"><span class="metric-label">APIs configuradas</span><span class="metric-value">${data.apis_configuradas}</span></div>
                `;
                document.getElementById('timestamp').textContent = 'Atualizado: ' + new Date().toLocaleString('pt-BR');
            })
            .catch(err => {
                document.getElementById('recursos').innerHTML = '<span class="status-err">Erro: ' + err + '</span>';
            });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_DASHBOARD)

@app.route('/api/status')
def api_status():
    status = get_status_completo()
    q = QTable()
    status["aprendizado"] = q.estatisticas()
    return jsonify(status)

if __name__ == "__main__":
    print("🌐 Dashboard disponível em http://127.0.0.1:8001")
    app.run(host="127.0.0.1", port=8001, debug=False)
