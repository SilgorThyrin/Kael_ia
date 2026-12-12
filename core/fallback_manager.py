import requests
from core.api_manager import _load

MODELOS_FALLBACK = {
    "gemini": ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-4-hydrogen", "gemini-flash-lite-latest"],  # ✅ Validados
    "groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"],  # ✅ Validados
    "nvidia": ["mistralai/mistral-large-4-1t-a52b", "nvidia/nemotron-3-ultra-550b-a55b", "minimaxai/minimax-m3.1-flash"],  # ✅ Validados
    "mistral": ["mistral-small-latest"],
    "deepseek": ["deepseek-chat"],
    "openai": ["gpt-4o-mini"],
    "openrouter": ["google/gemma-4-26b-a4b-it:free"],
    # "apinex": ["deepseek-v4.1-flash"],  # Desativado: requer depósito de $7
}

BASE_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "groq": "https://api.groq.com/openai/v1",
    "mistral": "https://api.mistral.ai/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "apinex": "https://api.apinex.bond/v1",
}


def _obter_chaves_salvas():
    try:
        with open("data/api_funcional.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("todas_funcionais", [])
    except:
        return []

def _chamar_gemini(api_key, modelo, messages_or_msg, timeout=10):
    # Aceita string (compat) ou lista de {role, content}
    if isinstance(messages_or_msg, str):
        messages = [{"role": "user", "content": messages_or_msg}]
    else:
        messages = messages_or_msg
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
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    raise Exception(f"HTTP {r.status_code}: {r.text[:150]}")

def _chamar_openai_compat(api_key, base_url, modelo, messages_or_msg, timeout=10):
    if isinstance(messages_or_msg, str):
        messages = [{"role": "user", "content": messages_or_msg}]
    else:
        messages = messages_or_msg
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
        return r.json()["choices"][0]["message"]["content"].strip()
    raise Exception(f"HTTP {r.status_code}: {r.text[:150]}")

def gerar_resposta_cloud(messages_or_msg, sys_prompt=""):
    # Compat: string vira [{role:user}]
    if isinstance(messages_or_msg, str):
        messages = [{"role": "user", "content": messages_or_msg}]
    else:
        messages = list(messages_or_msg)
    # Se sys_prompt foi passado e não há system no array, prepend
    if sys_prompt and not any(m.get("role") == "system" for m in messages):
        messages = [{"role": "system", "content": sys_prompt}] + messages

    cfg = _load()
    providers = cfg.get("providers", {})
    ordem = ["gemini", "groq", "nvidia", "mistral", "deepseek", "openai", "openrouter"]

    for prov_nome in ordem:
        prov = providers.get(prov_nome, {})
        api_key = prov.get("api_key")
        if not api_key or "teste" in api_key.lower() or "quebrada" in api_key.lower() or len(api_key) < 10:
            continue

        modelos = MODELOS_FALLBACK.get(prov_nome, [])
        # Se o config tiver um modelo específico, tenta ele primeiro
        modelo_config = prov.get("model")
        if modelo_config and modelo_config not in modelos:
            modelos = [modelo_config] + modelos

        for modelo in modelos:
            try:
                print(f"[FALLBACK] Tentando {prov_nome} / {modelo} ({len(messages)} msgs)...")
                if prov_nome == "gemini":
                    return _chamar_gemini(api_key, modelo, messages)
                else:
                    base_url = prov.get("base_url") or BASE_URLS.get(prov_nome, "")
                    if not base_url:
                        continue
                    return _chamar_openai_compat(api_key, base_url, modelo, messages)
            except Exception as e:
                print(f"[FALLBACK] {prov_nome}/{modelo} falhou: {e}")
                continue  # tenta próximo modelo do mesmo provedor

    print("[FALLBACK] Todas as APIs e modelos falharam!")
    return None

def _chamar_apinex(api_key, modelo, messages_or_msg, timeout=15):
    import requests
    if isinstance(messages_or_msg, str):
        messages = [{"role": "user", "content": messages_or_msg}]
    else:
        messages = messages_or_msg
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": modelo,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 2048
    }
    url = f"{BASE_URLS['apinex']}/chat/completions"
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[APINEX] Erro: {e}")
        return None
