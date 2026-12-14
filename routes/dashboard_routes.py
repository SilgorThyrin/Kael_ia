from flask import Blueprint, Response, stream_with_context, send_from_directory
import json, time, os

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard', methods=['GET'])
def dashboard_redirect():
    return {"status": "dashboard ativo"}

@dashboard_bp.route('/api/dashboard/data', methods=['GET'])
def dashboard_data():
    return {"status": "ok"}

def _get_cpu():
    try:
        import psutil
        # CPU do próprio processo (acessível no Android)
        return round(psutil.Process().cpu_percent(interval=0.1), 1)
    except Exception:
        try:
            return round(os.getloadavg()[0] * 100, 1)
        except Exception:
            return 0.0

def _get_ram():
    try:
        import psutil
        mem = psutil.virtual_memory()
        return round(mem.percent, 1), round(mem.available / (1024**2), 1)
    except Exception:
        return 0.0, 0.0

def _get_motor():
    try:
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            return s.connect_ex(('127.0.0.1', 8080)) == 0
    except Exception:
        return False

@dashboard_bp.route('/system_stats_stream')
def system_stats_stream():
    def generate():
        while True:
            cpu = _get_cpu()
            ram, ram_free = _get_ram()
            motor = _get_motor()
            data = json.dumps({"cpu": cpu, "ram": ram, "ram_free": ram_free, "motor": motor})
            yield f"data: {data}\n\n"
            time.sleep(2)
    return Response(stream_with_context(generate()), mimetype="text/event-stream")
