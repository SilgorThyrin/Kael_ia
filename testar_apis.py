import json
import requests
from pathlib import Path

print("=" * 60)
print("🧪 TESTE DE APIs DO KAEL (Windows)")
print("=" * 60)
print()

# Carregar chaves
config_path = Path("config_apis.json")
if not config_path.exists():
    print("❌ config_apis.json não encontrado!")
    exit(1)

chaves = json.loads(config_path.read_text(encoding="utf-8"))

# Configurações dos provedores
provedores = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "qwen/qwen3-235b-a22b",
        "timeout": 30
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-2.5-flash",
        "timeout": 30
    },
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "model": "qwen/qwen3-30b-a3b",
        "timeout": 30
    }
}

# Testar cada provedor
for nome, config in provedores.items():
    api_key = chaves.get(nome, "")
    if not api_key:
        print(f"⚠️  {nome.upper()}: chave não configurada (pulando)")
        continue
    
    print(f"🔍 Testando {nome.upper()}...")
    
    try:
        response = requests.post(
            f"{config['base_url']}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": config["model"],
                "messages": [{"role": "user", "content": "Diga apenas: API OK"}],
                "max_tokens": 10,
                "temperature": 0.1
            },
            timeout=config["timeout"]
        )
        
        if response.status_code == 200:
            data = response.json()
            resposta = data["choices"][0]["message"]["content"]
            print(f"   ✅ {nome.upper()} funcionando! Resposta: '{resposta}'")
        else:
            print(f"   ❌ {nome.upper()} falhou (HTTP {response.status_code}): {response.text[:100]}")
    
    except requests.exceptions.Timeout:
        print(f"   ⏱️  {nome.upper()} timeout (>{config['timeout']}s)")
    except Exception as e:
        print(f"   ❌ {nome.upper()} erro: {str(e)[:100]}")
    
    print()

# Testar llama-server local
print("🔍 Testando LLAMA-SERVER LOCAL (8080)...")
try:
    response = requests.post(
        "http://localhost:8080/v1/chat/completions",
        json={
            "model": "Qwen3-8B-Q4_K_M.gguf",
            "messages": [{"role": "user", "content": "Diga apenas: Local OK"}],
            "max_tokens": 10,
            "temperature": 0.1
        },
        timeout=60
    )
    
    if response.status_code == 200:
        data = response.json()
        resposta = data["choices"][0]["message"]["content"]
        print(f"   ✅ LLAMA-SERVER funcionando! Resposta: '{resposta}'")
    else:
        print(f"   ❌ LLAMA-SERVER falhou (HTTP {response.status_code})")

except Exception as e:
    print(f"   ❌ LLAMA-SERVER erro: {str(e)[:100]}")

print()
print("=" * 60)
print("✅ Teste concluído!")
