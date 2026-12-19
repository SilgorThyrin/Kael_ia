import requests
from pathlib import Path

LLAMA_SERVER = "http://127.0.0.1:8080"

def verificar_llama() -> dict:
    """Verifica se llama.cpp está rodando."""
    try:
        r = requests.get(f"{LLAMA_SERVER}/health", timeout=2)
        if r.status_code == 200:
            return {"ativo": True, "porta": 8080}
    except Exception:
        pass
    return {"ativo": False, "porta": 8080}

def chamar_llama_local(prompt: str, max_tokens: int = 1024) -> str | None:
    """Chama llama.cpp local como fallback."""
    status = verificar_llama()
    if not status.get("ativo"):
        print("❌ Motor local não está respondendo em 8080")
        return None
    
    print(f"✅ Motor local online. Enviando requisição com max_tokens={max_tokens}...")
    
    # Usar o endpoint OpenAI-compatível que funcionou nos testes
    url = f"{LLAMA_SERVER}/v1/chat/completions"
    payload = {
        "model": "local",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }
    
    try:
        # Timeout de 120s para dar tempo da GTX 1060 processar
        r = requests.post(url, json=payload, timeout=300)
        r.raise_for_status()
        data = r.json()
        
        # Extrair o conteúdo da resposta
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        if content.strip():
            print("✅ Resposta do motor local recebida com sucesso!")
            return content
        else:
            print("⚠️ Motor local respondeu, mas o conteúdo está vazio.")
            return None
            
    except requests.exceptions.Timeout:
        print("❌ Timeout: O motor local demorou mais de 120s para responder.")
        return None
    except Exception as e:
        print(f"❌ Erro ao chamar motor local: {e}")
        return None

