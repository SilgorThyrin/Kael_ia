from pathlib import Path

f = Path("core/kael_sleep.py")
lines = f.read_text(encoding="utf-8").split('\n')

new_lines = []
in_wake_up = False
in_sleep = False

for line in lines:
    # Detectar início da função de acordar
    if "def wake_up_model" in line or "Iniciando llama-server" in line:
        in_wake_up = True
        new_lines.append(line)
        continue
    
    # Detectar início da função de hibernar
    if "def sleep_model" in line or "hibernando o motor" in line:
        in_sleep = True
        new_lines.append(line)
        continue

    # Substituir o conteúdo das funções problemáticas
    if in_wake_up:
        if "subprocess.run" in line and "pkill" in line:
            new_lines.append('        subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)')
            continue
        if "subprocess.Popen" in line:
            new_lines.append('        subprocess.Popen(')
            new_lines.append('            [r"C:\\PortableAI\\llama_extracted\\llama-server.exe", "-m", modelo, "-c", "4096", "--port", "8080", "-ngl", "35", "-t", "8"],')
            new_lines.append('            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW')
            new_lines.append('        )')
            # Pular as linhas antigas do Popen até encontrar o fechamento ou print
            in_wake_up = False # Reset flag after injecting
            continue
        if "llama-server iniciado" in line:
            new_lines.append('        print(f"✅ KAEL: llama-server iniciado com {Path(modelo).name}")')
            in_wake_up = False
            continue
            
    if in_sleep:
        if "subprocess.run" in line and "pkill" in line:
            new_lines.append('            subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)')
            continue

    # Se não for uma linha que estamos substituindo, mantém
    if not (in_wake_up or in_sleep) or "print" in line or "except" in line or "return" in line:
        # Verifica se a linha já foi adicionada para evitar duplicação de prints/excepts
        if line not in new_lines[-3:]: 
            new_lines.append(line)

# Limpeza final: garantir que não sobrou nenhum 'pkill' ou caminho errado
final_text = '\n'.join(new_lines)
final_text = final_text.replace('pkill', 'taskkill /F /IM llama-server.exe') # Fallback bruto
final_text = final_text.replace('qwen2.5-0.5b.gguf', 'Qwen3-8B-Q4_K_M.gguf')

f.write_text(final_text, encoding="utf-8")
print("✅ kael_sleep.py reescrito com lógica robusta!")

# Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ Compilação OK!")
except Exception as e:
    print(f"❌ Erro de compilação: {e}")
