import json
from pathlib import Path

# Carregar modelos funcionais
modelos_path = Path("data/modelos_funcionais.json")
if not modelos_path.exists():
    print("❌ data/modelos_funcionais.json não encontrado!")
    exit(1)

modelos_funcionais = json.loads(modelos_path.read_text(encoding="utf-8"))

# Configuração de fallback otimizada
fallback_config = {
    "ordem_fallback": ["local", "groq", "gemini", "nvidia"],
    "provedores": {
        "local": {
            "base_url": "http://127.0.0.1:8080/v1",
            "modelos": ["Qwen3-8B-Q4_K_M.gguf"],
            "timeout": 120
        },
        "groq": {
            "base_url": "https://api.groq.com/openai/v1",
            "modelos": modelos_funcionais.get("groq", [])[:3], # Top 3 funcionais
            "timeout": 30
        },
        "gemini": {
            "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
            "modelos": modelos_funcionais.get("gemini", [])[:3],
            "timeout": 30
        },
        "nvidia": {
            "base_url": "https://integrate.api.nvidia.com/v1",
            "modelos": modelos_funcionais.get("nvidia", [])[:3],
            "timeout": 30
        }
    }
}

# Salvar configuração de fallback
fallback_path = Path("config/fallback_config.json")
fallback_path.parent.mkdir(exist_ok=True)
fallback_path.write_text(json.dumps(fallback_config, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"✅ Configuração de fallback salva em {fallback_path}")
print()
print("📊 Ordem de fallback:")
for i, prov in enumerate(fallback_config["ordem_fallback"], 1):
    modelos = fallback_config["provedores"][prov]["modelos"]
    print(f"   {i}. {prov.upper()}: {', '.join(modelos)}")
