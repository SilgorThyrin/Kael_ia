"""Watchdog de recursos: monitora CPU, RAM, bateria e pausa tarefas pesadas."""
import subprocess
import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WATCHDOG_FILE = DATA_DIR / "watchdog_status.json"

def _ler_bateria() -> dict:
    """Lê status da bateria via Termux:Battery ou /sys."""
    try:
        # Tenta termux-battery-status
        r = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            dados = json.loads(r.stdout)
            return {
                "nivel": dados.get("percentage", 100),
                "status": dados.get("status", "unknown"),
                "fonte": "termux"
            }
    except Exception:
        pass
    
    # Fallback: lê /sys/class/power_supply
    try:
        capacity = Path("/sys/class/power_supply/battery/capacity").read_text().strip()
        status = Path("/sys/class/power_supply/battery/status").read_text().strip()
        return {"nivel": int(capacity), "status": status, "fonte": "sys"}
    except Exception:
        return {"nivel": 100, "status": "unknown", "fonte": "fallback"}

def _ler_ram() -> dict:
    """Lê uso de RAM via /proc/meminfo."""
    try:
        info = Path("/proc/meminfo").read_text()
        total = int([l for l in info.split("\n") if "MemTotal" in l][0].split()[1])
        free = int([l for l in info.split("\n") if "MemFree" in l][0].split()[1])
        available = int([l for l in info.split("\n") if "MemAvailable" in l][0].split()[1])
        usado = total - available
        return {
            "total_mb": total // 1024,
            "usada_mb": usado // 1024,
            "disponivel_mb": available // 1024,
            "percentual": round(100 * usado / total, 1)
        }
    except Exception:
        return {"total_mb": 0, "usada_mb": 0, "disponivel_mb": 0, "percentual": 0}

def _ler_cpu() -> dict:
    """Lê uso de CPU via /proc/stat (amostra simples)."""
    try:
        linhas = Path("/proc/stat").read_text().split("\n")
        cpu_line = [l for l in linhas if l.startswith("cpu ")][0].split()
        valores = [int(v) for v in cpu_line[1:]]
        idle = valores[3]
        total = sum(valores)
        return {"idle": idle, "total": total, "uso_aprox": round(100 * (1 - idle/total), 1)}
    except Exception:
        return {"uso_aprox": 0}

def verificar_recursos() -> dict:
    """Retorna status completo dos recursos."""
    bateria = _ler_bateria()
    ram = _ler_ram()
    cpu = _ler_cpu()
    
    # Decide se pode rodar tarefas pesadas
    pode_pesado = True
    motivos = []
    
    if bateria["nivel"] < 20:
        pode_pesado = False
        motivos.append(f"Bateria baixa ({bateria['nivel']}%)")
    if ram["percentual"] > 85:
        pode_pesado = False
        motivos.append(f"RAM alta ({ram['percentual']}%)")
    if cpu["uso_aprox"] > 80:
        pode_pesado = False
        motivos.append(f"CPU alta ({cpu['uso_aprox']}%)")
    
    resultado = {
        "timestamp": datetime.now().isoformat(),
        "bateria": bateria,
        "ram": ram,
        "cpu": cpu,
        "pode_pesado": pode_pesado,
        "motivos": motivos
    }
    
    # Salva status
    WATCHDOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    WATCHDOG_FILE.write_text(json.dumps(resultado, indent=2, ensure_ascii=False))
    
    return resultado

def pode_executar_tarefa_pesada() -> tuple[bool, str]:
    """Verifica se pode executar tarefa pesada. Retorna (ok, motivo)."""
    status = verificar_recursos()
    if status["pode_pesado"]:
        return True, "Recursos OK"
    return False, "; ".join(status["motivos"])

if __name__ == "__main__":
    status = verificar_recursos()
    print(json.dumps(status, indent=2, ensure_ascii=False))
