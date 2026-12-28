from pathlib import Path
import re

arquivos_alvo = [
    "core/llama_lifecycle.py",
    "core/llama_fallback.py",
    "api_server.py",
    "core/orchestrator.py"
]

caminho_exe = r"C:\PortableAI\llama_extracted\llama-server.exe"
caminho_modelo = r"C:\PortableAI\modelos\Qwen3-8B-Q4_K_M.gguf"

for arquivo in arquivos_alvo:
    f = Path(arquivo)
    if not f.exists(): 
        continue
    
    t = f.read_text(encoding="utf-8")
    original = t

    # 1. Substituir qualquer chamada genérica 'llama-server' pelo caminho absoluto
    # Pega "llama-server" ou 'llama-server'
    t = re.sub(r'(["\'])llama-server\1', rf'\1{caminho_exe}\1', t)
    
    # 2. Substituir caminhos de modelo antigos (Termux ou genéricos) pelo modelo novo
    t = re.sub(r'(["\']).*?qwen.*?\.gguf\1', rf'\1{caminho_modelo}\1', t, flags=re.IGNORECASE)
    t = re.sub(r'(["\']).*?0\.5b.*?\.gguf\1', rf'\1{caminho_modelo}\1', t, flags=re.IGNORECASE)
    t = re.sub(r'Path\.home\(\).*?modelos.*?gguf', rf'"{caminho_modelo}"', t, flags=re.IGNORECASE)

    if t != original:
        f.write_text(t, encoding="utf-8")
        print(f"✅ Caminhos absolutos aplicados em: {arquivo}")

print("🚀 Correção de caminhos de inicialização concluída!")
