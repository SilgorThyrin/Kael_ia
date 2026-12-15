"""Fallback manager com rastreamento de métricas."""
import requests
import time
from core.api_manager import _load
from core.metricas_api import get_metricas

MODELOS_FALLBACK = {
    "groq": ["qwen/qwen3.8-27b", "llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    "gemini": ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-4-hydrogen", "gemini-flash-lite-latest"],
    "nvidia": ["mistralai/mistral-large-4-1t-a52b", "nvidia/nemotron-3-ultra-550b-a55b", "minimaxai/minimax-m3.1-flash"],
    "apinex": ["free/deepseek-v4.1-flash", "deepseek-chat"],
}

BASE_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "groq": "https://api.groq.com/openai/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "apinex": "https://api.apinex.bond/v1",
}

def _chamar_gemini(api_key, modelo, messages, timeout=15):
    sys_parts = [m.get("content", "") for m in messages if m.get("role") == "system"]
    conv = [{"role": "user" if m.get("role") == "user" else "model",
             "parts": [{"text": m.get("content", "")}]}
            for m in messages if m.get("role") != "system"]
    payload = {
        "contents": conv,
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 2048},
    }
    if sys_parts:
        payload["systemInstruction"] = {"parts": [{"text": "\n".join(sys_parts)}]}
    url = f"{BASE_URLS['gemini']}/models/{modelo}:generateContent?key={api_key}"
    r = requests.post(url, json=payload, timeout=timeout)
    if r.status_code == 200:
        texto = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        if not texto:
            raise Exception("Resposta vazia")
        return texto
    raise Exception(f"HTTP {r.status_code}: {r.text[:150]}")

def _chamar_openai_compat(api_key, base_url, modelo, messages, timeout=15):
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": modelo,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 2048,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=timeout)
    if r.status_code == 200:
        texto = r.json()["choices"][0]["message"]["content"].strip()
        if not texto:
            raise Exception("Resposta vazia")
        return texto
    raise Exception(f"HTTP {r.status_code}: {r.text[:150]}")

def gerar_resposta_cloud(messages_or_msg, sys_prompt=""):
    if isinstance(messages_or_msg, str):
        messages = [{"role": "user", "content": messages_or_msg}]
    else:
        messages = list(messages_or_msg)
    if sys_prompt and not any(m.get("role") == "system" for m in messages):
        messages = [{"role": "system", "content": sys_prompt}] + messages

    cfg = _load()
    providers = cfg.get("providers", {})
    ordem = ["groq", "gemini", "nvidia", "apinex"]
    metricas = get_metricas()

    for prov_nome in ordem:
        prov = providers.get(prov_nome, {})
        api_key = prov.get("api_key")
        if not api_key or len(api_key) < 10:
            continue

        modelos = MODELOS_FALLBACK.get(prov_nome, [])
        modelo_config = prov.get("modelo") or prov.get("model")
        if modelo_config and modelo_config not in modelos:
            modelos = [modelo_config] + modelos

        base_url = prov.get("base_url") or BASE_URLS.get(prov_nome, "")
        if not base_url:
            continue

        for modelo in modelos:
            t0 = time.time()
            try:
                print(f"[FALLBACK] Tentando {prov_nome} / {modelo} ({len(messages)} msgs)...")
                if prov_nome == "gemini":
                    res = _chamar_gemini(api_key, modelo, messages)
                else:
                    res = _chamar_openai_compat(api_key, base_url, modelo, messages)
                
                latencia = time.time() - t0
                metricas.registrar(prov_nome, True, latencia)
                return res
                
            except Exception as e:
                latencia = time.time() - t0
                metricas.registrar(prov_nome, False, latencia)
                print(f"[FALLBACK] {prov_nome}/{modelo} falhou: {e}")
                continue

    print("[FALLBACK] Todas as APIs falharam!")
    return None
