from flask import Blueprint, Response, jsonify
import json
import time

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/api/dashboard/data', methods=['GET'])
def dashboard_data():
    try:
        from core.metricas_api import get_metricas
        metricas = get_metricas().resumo()
        
        # Métricas de sistema
        sistema = {"cpu": 0.0, "ram_percent": 0.0, "ram_free_mb": 0.0, "motor_8080": False}
        try:
            import psutil
            sistema["cpu"] = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            sistema["ram_percent"] = mem.percent
            sistema["ram_free_mb"] = round(mem.available / (1024**2), 1)
        except ImportError:
            pass
        
        # Verificar motor 8080
        try:
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                sistema["motor_8080"] = (s.connect_ex(('127.0.0.1', 8080)) == 0)
        except Exception:
            pass
            
        metricas["sistema"] = sistema
        return jsonify({"sucesso": True, "dados": metricas})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@dashboard_bp.route('/api/dashboard/limpar', methods=['POST'])
def dashboard_limpar():
    try:
        from core.metricas_api import get_metricas
        get_metricas().limpar()
        return jsonify({"sucesso": True, "msg": "Métricas resetadas"})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@dashboard_bp.route('/system_stats_stream')
def system_stats_stream():
    def generate():
        while True:
            try:
                import psutil
                cpu = psutil.cpu_percent(interval=0.5)
                mem = psutil.virtual_memory()
                ram = mem.percent
                ram_free = round(mem.available / (1024**2), 1)
            except Exception:
                cpu, ram, ram_free = 0.0, 0.0, 0.0
            
            motor = False
            try:
                import socket
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.5)
                    motor = (s.connect_ex(('127.0.0.1', 8080)) == 0)
            except Exception:
                pass
                
            data = json.dumps({"cpu": cpu, "ram": ram, "ram_free": ram_free, "motor": motor})
            yield f"data: {data}\n\n"
            time.sleep(2)
            
    return Response(generate(), mimetype='text/event-stream')
