#!/usr/bin/env python3
"""Health check de todos os provedores em config_apis.json."""
import json
import pathlib
import sys
import time

try:
    import requests
except ImportError:
    sys.exit("Falta requests. Rode: pip install requests")

CFG = pathlib.Path.home() / "Kael_ia" / "config_apis.json"


def testar_provider(nome, p, timeout=20):
    chave = p.get("api_key", "")
    if not chave or "COLOQUE" in chave:
        return {"nome": nome, "status": "sem chave", "latencia": None, "erro": None}

    url = f"{p['base_url'].rstrip('/')}/chat/completions"
    t0 = time.time()
    try:
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
            json={
                "model": p["model"],
                "messages": [{"role": "user", "content": "Diga apenas: OK"}],
                "max_tokens": 5,
            },
            timeout=timeout,
        )
        lat = time.time() - t0
        if r.status_code == 200:
            resp = ""
            try:
                resp = r.json()["choices"][0]["message"]["content"][:30]
            except Exception:
                pass
            return {"nome": nome, "status": "OK", "latencia": lat, "modelo": p["model"], "resp": resp}
        return {"nome": nome, "status": f"HTTP {r.status_code}", "latencia": lat, "modelo": p["model"], "erro": r.text[:120]}
    except Exception as e:
        return {"nome": nome, "status": "falhou", "latencia": time.time() - t0, "modelo": p["model"], "erro": str(e)[:120]}


def main():
    if not CFG.exists():
        sys.exit("config_apis.json não encontrado")
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    print(f"Provider padrão: {cfg.get('provider_padrao', '?')}\n")
    print(f"{'Provedor':15} {'Status':20} {'Latência':10} {'Modelo':30}")
    print("-" * 80)

    saudaveis = []
    for nome, p in cfg.get("providers", {}).items():
        res = testar_provider(nome, p)
        lat = f"{res['latencia']:.2f}s" if res["latencia"] is not None else "-"
        status = res["status"]
        if status == "OK":
            saudaveis.append(nome)
            status_color = f"\033[92m{status}\033[0m"
        elif status == "sem chave":
            status_color = f"\033[90m{status}\033[0m"
        else:
            status_color = f"\033[91m{status}\033[0m"
        print(f"{nome:15} {status_color:30} {lat:10} {res.get('modelo', '-'):30}")
        if res.get("erro"):
            print(f"    ↳ {res['erro']}")

    print("-" * 80)
    if saudaveis:
        print(f"✅ Saudáveis: {', '.join(saudaveis)}")
        # Escolhe o mais rápido
        tempos = [(n, testar_provider(n, cfg["providers"][n])["latencia"]) for n in saudaveis]
        tempos = [(n, t) for n, t in tempos if t is not None]
        if tempos:
            mais_rapido = min(tempos, key=lambda x: x[1])
            print(f"⚡ Mais rápido: {mais_rapido[0]} ({mais_rapido[1]:.2f}s)")
    else:
        print("⚠ Nenhum provedor saudável. Configure ao menos um api_key.")


if __name__ == "__main__":
    main()
