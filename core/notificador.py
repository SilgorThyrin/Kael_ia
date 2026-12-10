import json, os, shutil, subprocess
from pathlib import Path
from datetime import datetime

try:
    import fcntl
except ImportError:
    fcntl = None

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
NOTIFICACAO_FILE = DATA / "notificacao_recente.json"
NOTIFICACOES_FILE = DATA / "notificacoes.json"
LOCK_FILE = DATA / "notificacoes.lock"
MAX_ITENS = 100


def _ler_fila():
    try:
        d = json.loads(NOTIFICACOES_FILE.read_text(encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("itens"), list):
            return {"seq": int(d.get("seq", 0)), "itens": d["itens"]}
    except Exception:
        pass
    return {"seq": 0, "itens": []}


def _gravar_fila(d):
    tmp = NOTIFICACOES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, NOTIFICACOES_FILE)


def seq_atual() -> int:
    return _ler_fila()["seq"]


def ler_desde(since: int = 0, limite: int = 100):
    d = _ler_fila()
    itens = [i for i in d["itens"] if int(i.get("id", 0)) > since]
    return {"seq": d["seq"], "itens": itens[-limite:]}


def enviar_notificacao_conclusao(mensagem: str, tarefa_id: str = "geral"):
    DATA.mkdir(parents=True, exist_ok=True)
    item = {"tarefa_id": tarefa_id, "mensagem": mensagem,
            "timestamp": datetime.now().isoformat()}
    try:
        legado = dict(item); legado["lido"] = False
        NOTIFICACAO_FILE.write_text(json.dumps(legado, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    try:
        if fcntl:
            with open(LOCK_FILE, "w") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                d = _ler_fila(); d["seq"] += 1; item["id"] = d["seq"]
                d["itens"].append(item); d["itens"] = d["itens"][-MAX_ITENS:]
                _gravar_fila(d)
                fcntl.flock(lk, fcntl.LOCK_UN)
        else:
            d = _ler_fila(); d["seq"] += 1; item["id"] = d["seq"]
            d["itens"].append(item); d["itens"] = d["itens"][-MAX_ITENS:]
            _gravar_fila(d)
    except Exception as e:
        print(f"⚠️ fila de notificacoes: {e}")
    print(f"🔔 Notificação salva: {mensagem[:60]}...")
    _notificar_android(mensagem)
    _notificar_audio(mensagem)



def _notificar_audio(mensagem: str):
    """Fala a mensagem em voz alta com voz natural (Google TTS)."""
    exe = shutil.which("termux-tts-speak")
    if not exe:
        return
    try:
        msg_limpa = mensagem[:300].replace("\n", " ")
        # Usa Google TTS (mais natural), velocidade normal, pitch normal
        cmd = [
            exe,
            "-e", "com.google.android.tts",  # Engine do Google
            "-r", "1.0",                      # Velocidade normal
            "-p", "1.0",                      # Pitch normal
            msg_limpa
        ]
        subprocess.run(cmd, capture_output=True, timeout=30)
    except Exception:
        # Fallback: tenta sem engine específica
        try:
            msg_limpa = mensagem[:300].replace("\n", " ")
            subprocess.run([exe, msg_limpa], capture_output=True, timeout=30)
        except Exception:
            pass

def _notificar_android(mensagem: str):
    exe = shutil.which("termux-notification")
    if not exe:
        return
    try:
        subprocess.run([exe, "-t", "Kael", "-c", mensagem[:200], "--id", "kael_tarefa"],
                       capture_output=True, timeout=10)
    except Exception:
        pass
