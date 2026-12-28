import requests
import json

url = "http://127.0.0.1:8080/v1/chat/completions"

# Payload mínimo e limpo, sem arrays complexos de 'stop' que podem causar erro 400
payload = {
    "model": "C:\\PortableAI\\modelos\\Qwen3-8B-Q4_K_M.gguf",
    "messages": [
        {"role": "user", "content": "Diga apenas: Sistema Operacional"}
    ],
    "max_tokens": 20,
    "temperature": 0.1
}

headers = {
    "Content-Type": "application/json"
}

print("🔍 Enviando requisição Python pura para o llama-server...")
try:
    # Timeout de 60 segundos, tempo mais que suficiente para a GTX 1060
    response = requests.post(url, json=payload, headers=headers, timeout=60)
    response.raise_for_status()
    
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    
    if content.strip():
        print(f"✅ SUCESSO! Resposta: '{content}'")
    else:
        print("⚠️ O servidor respondeu, mas o conteúdo está vazio.")
        print("Resposta JSON completa:", json.dumps(data, indent=2))
        
except requests.exceptions.Timeout:
    print("❌ Timeout: O servidor demorou mais de 60 segundos para responder.")
except requests.exceptions.RequestException as e:
    print(f"❌ Erro na requisição: {e}")
    if hasattr(e, 'response') and e.response is not None:
        print(f"Resposta do servidor: {e.response.text}")
