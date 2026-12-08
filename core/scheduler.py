"""Agendador de tarefas automáticas do Kael."""
import json
import threading
import time
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TAREFAS_FILE = DATA_DIR / "tarefas_agendadas.json"

tarefas_ativas = {}

def _carregar() -> dict:
    if TAREFAS_FILE.exists():
        try:
            return json.loads(TAREFAS_FILE.read_text())
        except Exception:
            pass
    return {}

def _salvar(tarefas: dict):
    TAREFAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TAREFAS_FILE.write_text(json.dumps(tarefas, indent=2, ensure_ascii=False))

def agendar(nome: str, intervalo_min: int, callback_nome: str) -> dict:
    """Agenda uma tarefa recorrente."""
    tarefas = _carregar()
    tarefas[nome] = {
        "intervalo_min": intervalo_min,
        "callback": callback_nome,
        "criada_em": datetime.now().isoformat(),
        "ultima_execucao": None,
        "ativa": True
    }
    _salvar(tarefas)
    return {"sucesso": True, "mensagem": f"✅ Tarefa '{nome}' agendada a cada {intervalo_min}min"}

def cancelar(nome: str) -> dict:
    tarefas = _carregar()
    if nome in tarefas:
        tarefas[nome]["ativa"] = False
        _salvar(tarefas)
        return {"sucesso": True, "mensagem": f"🗑️ Tarefa '{nome}' cancelada"}
    return {"sucesso": False, "mensagem": f"❌ Tarefa '{nome}' não encontrada"}

def listar_tarefas() -> list:
    return _carregar()

def _executor_loop():
    """Loop background que executa tarefas agendadas."""
    while True:
        try:
            tarefas = _carregar()
            agora = datetime.now()
            for nome, info in tarefas.items():
                if not info.get("ativa", True):
                    continue
                ultima = info.get("ultima_execucao")
                if ultima:
                    delta_min = (agora - datetime.fromisoformat(ultima)).total_seconds() / 60
                    if delta_min < info["intervalo_min"]:
                        continue
                # Executa
                print(f"⏰ Executando tarefa: {nome} ({info['callback']})")
                info["ultima_execucao"] = agora.isoformat()
                _salvar(tarefas)
        except Exception as e:
            print(f"⚠️ Erro no scheduler: {e}")
        time.sleep(60)  # verifica a cada minuto

def iniciar_scheduler():
    """Inicia o scheduler em background."""
    t = threading.Thread(target=_executor_loop, daemon=True)
    t.start()
    print(f"🕐 Scheduler iniciado ({len(_carregar())} tarefas agendadas)")

if __name__ == "__main__":
    print("=== Scheduler ===")
    print("Tarefas:", listar_tarefas())
    print("\nExemplo de uso:")
    print("  agendar('backup', 60, 'backup_data')")
    print("  cancelar('backup')")
