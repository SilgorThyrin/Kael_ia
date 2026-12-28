from pathlib import Path

f = Path("core/llama_lifecycle.py")
t = f.read_text(encoding="utf-8")

# 1. Forçar o caminho exato do executável
t = t.replace('shutil.which("llama-server")', 'r"C:\\PortableAI\\llama_extracted\\llama-server.exe"')
t = t.replace('str(Path.home() / "llama.cpp" / "build" / "bin" / "llama-server")', 'r"C:\\PortableAI\\llama_extracted\\llama-server.exe"')
t = t.replace('"/data/data/com.termux/files/usr/bin/llama-server"', 'r"C:\\PortableAI\\llama_extracted\\llama-server.exe"')

# 2. Forçar o caminho exato do modelo
t = t.replace('str(Path.home() / "modelos" / "qwen2.5-0.5b.gguf")', 'r"C:\\PortableAI\\modelos\\Qwen3-8B-Q4_K_M.gguf"')
t = t.replace('"/data/data/com.termux/files/home/modelos/qwen2.5-0.5b.gguf"', 'r"C:\\PortableAI\\modelos\\Qwen3-8B-Q4_K_M.gguf"')

f.write_text(t, encoding="utf-8")
print("✅ Caminhos absolutos do Windows forçados com sucesso!")
