from pathlib import Path

f = Path("core/kael_sleep.py")
t = f.read_text(encoding="utf-8")

# Substituições diretas, sem regex complexa
t = t.replace('"llama-server"', r'"C:\PortableAI\llama_extracted\llama-server.exe"')
t = t.replace("'llama-server'", r"'C:\PortableAI\llama_extracted\llama-server.exe'")
t = t.replace("llama-server -m", r"C:\PortableAI\llama_extracted\llama-server.exe -m")
t = t.replace("llama-server.exe -m", r"C:\PortableAI\llama_extracted\llama-server.exe -m")

# Garantir que o modelo correto seja usado
t = t.replace("qwen2.5-0.5b.gguf", r"Qwen3-8B-Q4_K_M.gguf")
t = t.replace("qwen3-8b", r"Qwen3-8B-Q4_K_M.gguf")

f.write_text(t, encoding="utf-8")
print("✅ core/kael_sleep.py corrigido com caminhos absolutos!")

# Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ Compilação OK!")
except Exception as e:
    print(f"❌ Erro de compilação: {e}")
