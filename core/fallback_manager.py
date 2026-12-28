import os
import json
import requests
from pathlib import Path

# Modelos validados nos testes reais (100% funcionais)
MODELOS_FALLBACK = {
    "groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "allam-2-7b"],
    "gemini": ["models/gemini-3.5-flash-lite", "models/gemini-4-hydrogen", "models/gemini-flash-lite-latest"],
    "nvidia": ["qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b", "minimaxai/minimax-m3.1-flash"],
}

# Endpoints OpenAI-Compat (padrão que funcionou nos testes)
BASE_URLS = {
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "nvidia": "https://integrate.api.nvidia.com/v1",
}

def _chamar_openai_compat(api_key, base_url, modelo, messages, timeout=15):
    """Chamada unificada via endpoint OpenAI-Compatível."""
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": modelo,
        "messages": messages,
        "max_tokens": 1024,
        "temperature": 0.7
    }
    
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return None

def gerar_resposta_cloud(messages, timeout=15):
    """Tenta gerar resposta na ordem: Groq -> Gemini -> NVIDIA."""
    config_path = Path("config_apis.json")
    if not config_path.exists():
        return None
    
    chaves = json.loads(config_path.read_text(encoding="utf-8"))
    ordem = ["groq", "gemini", "nvidia"]
    
    for prov_nome in ordem:
        api_key = chaves.get(prov_nome, "")
        if not api_key:
            continue
            
        modelos = MODELOS_FALLBACK.get(prov_nome, [])
        base_url = BASE_URLS.get(prov_nome, "")
        
        for modelo in modelos:
            print(f"[FALLBACK] Tentando {prov_nome} com modelo: {modelo}")
            resposta = _chamar_openai_compat(api_key, base_url, modelo, messages, timeout)
            if resposta:
                print(f"[FALLBACK] Sucesso com {prov_nome} ({modelo})")
                return resposta
                
    return None
