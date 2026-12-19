"""Chamadas unificadas ao LLM (Groq -> Gemini -> NVIDIA) com retry para 429."""
import json
import time
import requests
from pathlib import Path
from .cache_llm import buscar_cache, salvar_cache
from . import llama_fallback

BASE_DIR = Path(__file__).resolve().parent.parent


def _carregar_candidatos():
    """Monta lista de APIs candidatas em ordem de preferencia."""
    candidatos = []
    func_path = BASE_DIR / "data" / "api_funcional.json"
    cfg_path = BASE_DIR / "config_apis.json"

    providers = {}
    if cfg_path.exists():
        try:
            providers = json.loads(cfg_path.read_text(encoding="utf-8")).get("providers", {})
        except Exception:
            providers = {}
    pl = {k.lower().strip(): v for k, v in providers.items()}

    # 1) Ordem ja validada do api_funcional.json + chaves do config
    if func_path.exists():
        try:
            funcs = json.loads(func_path.read_text(encoding="utf-8")).get("todas_funcionais", [])
            for f in funcs:
                prov = (f.get("provedor") or f.get("provider") or "").lower().strip()
                info = pl.get(prov, {})
                key = f.get("api_key") or info.get("api_key", "")
                base = f.get("base_url") or info.get("base_url", "")
                model = f.get("modelo") or f.get("model") or info.get("model", "")
                if key and base and model:
                    candidatos.append({"provedor": prov, "api_key": key, "base_url": base, "model": model})
        except Exception:
            pass

    # 2) Fallback: providers do config com chave real
    if not candidatos:
        for nome, info in providers.items():
            key = info.get("api_key", "")
            base = info.get("base_url", "")
            model = info.get("model", "")
            if key and len(key) > 20 and "..." not in key and base and model:
                candidatos.append({"provedor": nome.lower(), "api_key": key, "base_url": base, "model": model})

    return candidatos


def chamar_llm(messages, temperature=0.3, max_tokens=1500, timeout=120):
    """Chama o LLM na primeira API que responder. Retorna texto."""
    # === CACHE: verifica antes de chamar API ===
    cached = buscar_cache(messages, "groq")
    if cached:
        print("✅ Cache hit (resposta em cache)")
        return cached
    # === FIM CACHE ===
    candidatos = _carregar_candidatos()
    # Se não houver APIs configuradas, não é um erro fatal se o motor local estiver disponível
    if not candidatos:
        print("⚠️ Nenhuma API de nuvem configurada. Usando apenas motor local.")
        # Não levantamos exceção aqui, deixamos o fluxo cair no fallback local

    erros = []
    for cand in candidatos:
        url = cand["base_url"].rstrip("/") + "/chat/completions"
        payload = {
            "model": cand["model"],
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {cand['api_key']}",
            "Content-Type": "application/json",
        }
        # 2 tentativas por API (ajuda contra 429)
        for tentativa in range(2):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=timeout)
                if r.status_code == 429 and tentativa == 0:
                    time.sleep(6)
                    continue
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                if content:
                    salvar_cache(messages, cand["model"], content)
                    return content
            except Exception as e:
                erros.append(f"{cand['provedor']}: {type(e).__name__} {str(e)[:60]}")
                break
    # Fallback: tenta llama.cpp local
    print("⚠️ APIs falharam, tentando llama.cpp local...")
    resp_local = llama_fallback.chamar_llama_local(messages[-1].get("content", ""), max_tokens)
    if resp_local:
        print("✅ Resposta via llama.cpp local")
        salvar_cache(messages, "llama_local", resp_local)
        return resp_local
    
    raise RuntimeError("Todas APIs falharam: " + " | ".join(erros) + " | llama_local: offline")
