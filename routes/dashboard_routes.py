from flask import Blueprint, jsonify, render_template
from pathlib import Path
from datetime import datetime, timedelta
import json

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard', methods=['GET'])
def dashboard_page():
    return render_template('dashboard.html')

@dashboard_bp.route('/api/dashboard/data', methods=['GET'])
def dashboard_data():
    data_dir = Path(__file__).parent.parent / "data"
    metricas = {
        "timestamp": datetime.now().isoformat(),
        "execucoes": {"total": 0, "sucesso": 0, "falha": 0},
        "ferramentas": {},
        "evolucao_temporal": [],
        "chat_stats": {"total_mensagens": 0, "mensagens_hoje": 0},
        "aprendizado": {"regras": 0, "rotas": 0}
    }
    
    # 1. Auditoria do Executor
    try:
        aud_path = data_dir / "auditoria_executor.json"
        if aud_path.exists():
            aud = json.load(open(aud_path))
            execs = aud.get("execucoes", [])
            metricas["execucoes"]["total"] = len(execs)
            metricas["execucoes"]["sucesso"] = sum(1 for e in execs if e.get("ok"))
            metricas["execucoes"]["falha"] = sum(1 for e in execs if not e.get("ok"))
            
            for e in execs:
                tool = e.get("tool", "desconhecido")
                metricas["ferramentas"][tool] = metricas["ferramentas"].get(tool, 0) + 1
            
            hoje = datetime.now().date()
            for i in range(7):
                dia = hoje - timedelta(days=i)
                count = sum(1 for e in execs if e.get("ts", "").startswith(dia.isoformat()))
                metricas["evolucao_temporal"].append({"data": dia.strftime("%d/%m"), "execucoes": count})
            metricas["evolucao_temporal"].reverse()
    except Exception as e:
        print(f"⚠️ Erro ao ler auditoria: {e}")
    
    # 2. Histórico de Chat
    try:
        hist_path = data_dir / "chat_historico.json"
        if hist_path.exists():
            hist = json.load(open(hist_path))
            metricas["chat_stats"]["total_mensagens"] = len(hist)
            hoje_str = datetime.now().date().isoformat()
            metricas["chat_stats"]["mensagens_hoje"] = sum(1 for m in hist if hoje_str in str(m.get("timestamp", "")))
    except Exception as e:
        print(f"⚠️ Erro ao ler histórico: {e}")
    
    # 3. Aprendizado
    try:
        apren_path = data_dir / "aprendizado_kael.json"
        if apren_path.exists():
            apren = json.load(open(apren_path))
            metricas["aprendizado"]["regras"] = len(apren.get("regras", []))
            metricas["aprendizado"]["rotas"] = len(apren.get("feedback_rotas", {}))
    except Exception as e:
        print(f"⚠️ Erro ao ler aprendizado: {e}")
    
    return jsonify(metricas)
