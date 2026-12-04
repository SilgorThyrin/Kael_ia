"""Skill: Monitora bateria do dispositivo e sugere modos de preservação."""
from __future__ import annotations
import subprocess
import json
from pathlib import Path

LIMITE_PRESERVACAO = 20  # % de bateria para ativar modo preservação
LIMITE_CRITICO = 10       # % de bateria para pausar tarefas pesadas

def obter_status_bateria() -> dict:
    """Retorna o status atual da bateria via termux-battery-status."""
    try:
        result = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            dados = json.loads(result.stdout)
            return {
                "percentual": dados.get("percentage", -1),
                "status": dados.get("status", "UNKNOWN"),  # CHARGING, DISCHARGING, etc
                "temperatura": dados.get("temperature", 0),
                "fonte": "termux"
            }
    except (FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError):
        pass
    
    # Fallback para Linux (PC)
    try:
        bat_path = Path("/sys/class/power_supply/BAT0/capacity")
        if bat_path.exists():
            percentual = int(bat_path.read_text().strip())
            return {"percentual": percentual, "status": "UNKNOWN", "temperatura": 0, "fonte": "linux"}
    except Exception:
        pass
    
    return {"percentual": -1, "status": "UNAVAILABLE", "temperatura": 0, "fonte": "none"}

def avaliar_risco() -> dict:
    """Avalia o risco baseado no nível de bateria e sugere ações."""
    status = obter_status_bateria()
    pct = status["percentual"]
    
    if pct == -1:
        return {"risco": "DESCONHECIDO", "acao": "continuar", "status": status}
    
    if pct <= LIMITE_CRITICO:
        return {
            "risco": "CRÍTICO",
            "acao": "pausar_tarefas_pesadas",
            "mensagem": f"Bateria em {pct}%. Pausando Meta-Engenheiro e builds.",
            "status": status
        }
    elif pct <= LIMITE_PRESERVACAO:
        return {
            "risco": "ALTO",
            "acao": "modo_preservacao",
            "mensagem": f"Bateria em {pct}%. Ativando modo de preservação (apenas tarefas leves).",
            "status": status
        }
    else:
        return {
            "risco": "SEGURO",
            "acao": "operacao_normal",
            "mensagem": f"Bateria em {pct}%. Operação normal.",
            "status": status
        }

if __name__ == "__main__":
    resultado = avaliar_risco()
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
