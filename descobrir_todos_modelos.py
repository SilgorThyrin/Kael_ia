import json
import requests
import time
from pathlib import Path

print("=" * 60)
print("🔍 DESCOBERTA COMPLETA DE MODELOS DISPONÍVEIS")
print("=" * 60)
print()

# Carregar chaves
config_path = Path("config_apis.json")
chaves = json.loads(config_path.read_text(encoding="utf-8"))

# Configurações dos provedores
provedores = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "timeout": 15
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "timeout": 15
    },
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "timeout": 15
    }
}

modelos_funcionais = {}

for nome, config in provedores.items():
    api_key = chaves.get(nome, "")
    if not api_key:
        print(f"⚠️  {nome.upper()}: sem chave (pulando)")
        continue
    
    print(f"📡 Listando modelos de {nome.upper()}...")
    
    try:
        response = requests.get(
            f"{config['base_url']}/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=config["timeout"]
        )
        
        if response.status_code == 200:
            data = response.json()
            modelos = data.get("data", [])
            print(f"   ✅ {len(modelos)} modelos encontrados. Iniciando testes...")
            
            # Testar TODOS os modelos
            for i, modelo in enumerate(modelos):
                model_id = modelo.get("id", "")
                if not model_id:
                    continue
                
                print(f"   [{i+1}/{len(modelos)}] Testando {model_id}...", end=" ")
                
                try:
                    test_resp = requests.post(
                        f"{config['base_url']}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": model_id,
                            "messages": [{"role": "user", "content": "Diga OK"}],
                            "max_tokens": 5,
                            "temperature": 0.1
                        },
                        timeout=20
                    )
                    
                    if test_resp.status_code == 200:
                        print("✅")
                        if nome not in modelos_funcionais:
                            modelos_funcionais[nome] = []
                        modelos_funcionais[nome].append(model_id)
                    else:
                        print(f"❌ (HTTP {test_resp.status_code})")
                
                except Exception as e:
                    print(f"❌ ({str(e)[:30]})")
                
                # Pequena pausa para evitar rate limit agressivo
                time.sleep(0.5)
            
            print()
        else:
            print(f"   ❌ Falhou ao listar (HTTP {response.status_code})")
    
    except Exception as e:
        print(f"   ❌ Erro: {str(e)[:100]}")
    
    print()

# Salvar modelos funcionais
if modelos_funcionais:
    output_path = Path("data/modelos_funcionais.json")
    output_path.parent.mkdir(exist_ok=True)
    output_path.write_text(json.dumps(modelos_funcionais, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"💾 Modelos funcionais salvos em {output_path}")
    print()
    
    # Resumo
    print("=" * 60)
    print("📊 RESUMO COMPLETO")
    print("=" * 60)
    for provedor, modelos in modelos_funcionais.items():
        print(f"{provedor.upper()}: {len(modelos)} modelo(s) funcional(is) de {len([m for m in data.get('data', []) if m.get('id')])} testados")
        for m in modelos:
            print(f"   ✅ {m}")
else:
    print("⚠️  Nenhum modelo funcional encontrado")

print()
print("=" * 60)
print("✅ Descoberta concluída!")
