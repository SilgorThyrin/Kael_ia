from pathlib import Path
import re

f = Path('core/llama_lifecycle.py')
t = f.read_text(encoding='utf-8')

# Adicionar import platform se não existir
if 'import platform' not in t:
    t = 'import platform\n' + t
    print('OK: import platform adicionado')

# Substituir pkill por versão Windows-aware
old_pkill = '["pkill", "-f", "llama-server"]'
new_pkill = '(["taskkill", "/F", "/IM", "llama-server.exe"] if platform.system() == "Windows" else ["pkill", "-f", "llama-server"])'

if old_pkill in t and 'taskkill' not in t:
    t = t.replace(old_pkill, new_pkill)
    print('OK: pkill adaptado para Windows')

# Adaptar path do llama-server para Windows
old_path = 'str(Path.home() / "llama.cpp" / "build" / "bin" / "llama-server")'
new_path = '(str(Path.home() / "llama.cpp" / "build" / "bin" / "llama-server") if platform.system() != "Windows" else r"C:\\PortableAI\\llama_extracted\\llama-server.exe")'

if old_path in t:
    t = t.replace(old_path, new_path)
    print('OK: path llama-server adaptado')

# Adaptar path do modelo para Windows
old_model = 'str(Path.home() / "modelos" / "qwen2.5-0.5b.gguf")'
new_model = '(str(Path.home() / "modelos" / "qwen2.5-0.5b.gguf") if platform.system() != "Windows" else r"C:\\PortableAI\\modelos\\Qwen3-8B-Q4_K_M.gguf")'

if old_model in t:
    t = t.replace(old_model, new_model)
    print('OK: path modelo adaptado')

f.write_text(t, encoding='utf-8')
print('llama_lifecycle.py adaptado!')
