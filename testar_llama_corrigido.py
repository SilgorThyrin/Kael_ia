import requests
import json

url = "http://127.0.0.1:8080/v1/chat/completions"

payload = {
    "model": "C:\\PortableAI\\modelos\\Qwen3-8B-Q4_K_M.gguf",
    "messages": [
        {"role": "user", "content": "Diga apenas: Sistema Operacional"}
    ],
    "max_tokens": 512,  # AUMENTADO: dá espaço para o modelo pensar E responder
    "temperature": 0.1
}

headers = {"Content-Type": "application/json"}

print("🔍 Testando com max_tokens=512...")
try:
    response = requests.post(url, json=payload, headers=headers, timeout=60)
    response.raise_for_status()
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    
    if content.strip():
        print(f"✅ SUCESSO ABSOLUTO! Resposta: '{content}'")
    else:
        print("⚠️ Ainda vazio. JSON:", json.dumps(data, indent=2))
except Exception as e:
    print(f"❌ Erro: {e}")
