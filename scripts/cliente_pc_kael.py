#!/usr/bin/env python3
"""
Cliente de sincronizacao bidirecional do Kael para PC Windows.
Uso no Windows:
  set KAEL_URL=http://192.168.X.X:8000
  python cliente_pc_kael.py
"""
import json
import os
import subprocess
import time
import urllib.request

KAEL_URL = os.environ.get("KAEL_URL", "http://127.0.0.1:8000").rstrip("/")
KAEL_TOKEN = os.environ.get("KAEL_PC_TOKEN", "").strip()
REPO_AETHELGARD = os.environ.get("AETHELGARD_DIR", os.path.expanduser("~/Ecos-de-Aethelgard"))
INTERVALO_S = 5


def _req_json(path: str, payload=None):
    url = f"{KAEL_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if KAEL_TOKEN:
        headers["X-Kael-Token"] = KAEL_TOKEN
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def executar_tarefa_windows(item: dict) -> dict:
    chave = str(item.get("chave") or "").lower()
    alvo = str(item.get("alvo") or "")
    try:
        if chave == "sincronizar_aethelgard":
            if not os.path.isdir(REPO_AETHELGARD):
                return {"status": "erro", "erro": f"Pasta não encontrada no PC: {REPO_AETHELGARD}"}
            proc = subprocess.run(
                ["git", "pull", "--rebase"],
                cwd=REPO_AETHELGARD,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode == 0:
                return {"status": "concluido", "saida": (proc.stdout or "Sincronizado com sucesso.").strip()[:240]}
            return {"status": "erro", "erro": (proc.stderr or proc.stdout or "Falha no git pull").strip()[:240]}

        if chave in ("vscode", "navegador", "roblox_studio") and alvo:
            subprocess.Popen(alvo, shell=True)
            return {"status": "concluido", "saida": f"Iniciado no Windows: {chave}"}

        return {"status": "erro", "erro": f"Ação não mapeada no cliente Windows: {chave}"}
    except Exception as exc:
        return {"status": "erro", "erro": str(exc)[:240]}


def loop_principal():
    print(f"[KAEL-PC] Conectando em {KAEL_URL} (polling a cada {INTERVALO_S}s)...")
    while True:
        try:
            fila = _req_json("/pc/fila")
            for item in fila.get("pendentes", []):
                cmd_id = item.get("id")
                print(f"[KAEL-PC] Executando {cmd_id} ({item.get('chave')})...")
                res = executar_tarefa_windows(item)
                _req_json("/pc/resultado", {
                    "id": cmd_id,
                    "status": res.get("status", "concluido"),
                    "saida": res.get("saida", ""),
                    "erro": res.get("erro", ""),
                })
                print(f"[KAEL-PC] Retorno enviado para {cmd_id}: {res.get('status')}")
        except Exception as exc:
            print(f"[KAEL-PC] Aguardando servidor ({exc})")
        time.sleep(INTERVALO_S)


if __name__ == "__main__":
    loop_principal()
