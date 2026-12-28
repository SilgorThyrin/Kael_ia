from pathlib import Path

f = Path("core/kael_sleep.py")
t = f.read_text(encoding="utf-8")

# 1. Corrigir o comando de MATAR o processo (Linux pkill -> Windows taskkill)
t = t.replace('subprocess.run(["pkill", "-9", "-f", "llama-server"], capture_output=True)', 
              'subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)')

# 2. Corrigir o comando de INICIAR o processo com caminhos crus (raw strings)
old_start = '''subprocess.Popen(
            ["llama-server", "-m", modelo, "-c", "2048", "--port", "8080", "-ngl", "0"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)'''

new_start = '''subprocess.Popen(
            [r"C:\\PortableAI\\llama_extracted\\llama-server.exe", "-m", modelo, "-c", "4096", "--port", "8080", "-ngl", "35", "-t", "8"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)'''

t = t.replace(old_start, new_start)

# 3. Garantir que o modelo padrão seja o correto
t = t.replace("qwen2.5-0.5b.gguf", "Qwen3-8B-Q4_K_M.gguf")

f.write_text(t, encoding="utf-8")
print("✅ kael_sleep.py reescrito para Windows nativo (taskkill + caminhos crus)!")

# Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ Compilação OK! Sem warnings.")
except Exception as e:
    print(f"❌ Erro de compilação: {e}")
