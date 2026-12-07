"""Chamadas unificadas ao LLM - carrega configs individuais da pasta apis/."""
import json
import time
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APIS_DIR = BASE_DIR / "apis"


def _carregar_apis_individuais():
    """Carrega todas as APIs da pasta apis/ (um JSON por API)."""
    apis = []
    
    if not APIS_DIR.exists():
        return apis
    
    for json_file in APIS_DIR.glob("*.json"):
        try:
            config = json.loads(json_file.read_text(encoding="utf-8"))
            
            # Valida campos obrigatórios
            if all(k in config for k in ["api_key", "base_url", "model"]):
                apis.append(config)
                print(f"✅ Carregado: {json_file.name}")
            else:
                print(f"⚠️ {json_file.name}: campos incompletos")
        except Exception as e:
            print(f"❌ Erro ao carregar {json_file.name}: {e}")
    
    return apis


def chamar_llm(messages, temperature=0.3, max_tokens=1500, timeout=60):
    """Chama o LLM na primeira API que responder."""
    apis = _carregar_apis_individuais()
    
    if not apis:
        raise RuntimeError("Nenhuma API configurada em apis/")
    
    erros = []
    for api in apis:
        url = api["base_url"].rstrip("/") + "/chat/completions"
        payload = {
            "model": api["model"],
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {api['api_key']}",
            "Content-Type": "application/json",
        }
        
        # 2 tentativas por API (ajuda contra 429)
        for tentativa in range(2):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=timeout)
                
                if r.status_code == 429 and tentativa == 0:
                    print(f"⏳ {api['provedor']}: rate limit, aguardando 10s...")
                    time.sleep(10)
                    continue
                
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"]
                if content:
                    return content
            except Exception as e:
                erros.append(f"{api['provedor']}: {type(e).__name__}")
                break
    
    raise RuntimeError("Todas APIs falharam: " + " | ".join(erros))
