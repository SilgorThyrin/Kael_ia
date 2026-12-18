import json
import os
from pathlib import Path

# Caminho do arquivo de chaves (igual ao Termux)
config_path = Path("config_apis.json")

print("=" * 60)
print("🔑 CONFIGURAR CHAVES DE API DO KAEL (Windows)")
print("=" * 60)
print()
print("Cole suas chaves abaixo (ou pressione Enter para pular):")
print()

# Chaves necessárias
chaves = {
    "groq": input("Groq API Key (https://console.groq.com): ").strip(),
    "gemini": input("Gemini API Key (https://aistudio.google.com): ").strip(),
    "nvidia": input("NVIDIA API Key (https://build.nvidia.com): ").strip(),
}

# Filtrar apenas as preenchidas
chaves_validas = {k: v for k, v in chaves.items() if v}

if not chaves_validas:
    print("⚠️  Nenhuma chave configurada. O Kael usará apenas o modelo local (llama-server 8080).")
else:
    # Salvar com permissão restrita (Windows: apenas usuário atual)
    config_path.write_text(json.dumps(chaves_validas, indent=2), encoding="utf-8")
    
    # Tentar restringir permissões (Windows)
    try:
        import subprocess
        subprocess.run(["icacls", str(config_path), "/inheritance:r", "/grant:r", f"{os.getlogin()}:(R,W)"], 
                      capture_output=True, check=False)
    except Exception:
        pass
    
    print(f"\n✅ Chaves salvas em {config_path.resolve()}")
    print(f"   Provedores configurados: {', '.join(chaves_validas.keys())}")
    print("\n⚠️  Mantenha este arquivo seguro! Não commit no Git.")

print()
print("Dica: Você também pode usar apenas o llama-server local (8080) sem chaves.")
print("      O Kael tentará local primeiro, depois cloud (se configurado).")
