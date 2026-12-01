import json
from pathlib import Path
from datetime import datetime

SESSAO_FILE = Path.home() / ".kael_sessao.json"
MAX_TROCAS = 10

def _carregar():
    try:
        if SESSAO_FILE.exists():
            return json.loads(SESSAO_FILE.read_text())
    except Exception:
        pass
    return []

def adicionar_troca(role, conteudo):
    if not conteudo:
        return
    try:
        trocas = _carregar()
        trocas.append({
            "role": role,
            "content": str(conteudo)[:2000],
            "ts": datetime.now().isoformat(),
        })
        trocas = trocas[-MAX_TROCAS * 2:]
        SESSAO_FILE.write_text(json.dumps(trocas, ensure_ascii=False))
    except Exception as e:
        print(f"[SESSAO] erro: {e}")

def obter_historico():
    trocas = _carregar()
    return [{"role": t["role"], "content": t["content"]} for t in trocas]

def limpar():
    try:
        if SESSAO_FILE.exists():
            SESSAO_FILE.unlink()
    except Exception:
        pass
