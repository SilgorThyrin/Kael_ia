import gc, subprocess, threading, time, urllib.request
from pathlib import Path

MODELO_PADRAO = r"C:\PortableAI\modelos\Qwen3-8B-Q4_K_M.gguf"
ATIVIDADE_FILE = Path("data/ultima_atividade.txt")

def registrar_atividade():
    ATIVIDADE_FILE.parent.mkdir(parents=True, exist_ok=True)
    ATIVIDADE_FILE.write_text(str(time.time()), encoding="utf-8")

def motor_online(timeout=2.0) -> bool:
    try:
        urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=timeout).read()
        return True
    except Exception:
        return False

def garantir_motor(modelo_path=None, espera=15) -> bool:
    if motor_online():
        return True

    print("🔌 KAEL: Motor offline. Iniciando llama-server...")
    modelo = str(modelo_path or MODELO_PADRAO)
    try:
        # Mata qualquer processo zombie antes de iniciar (Windows nativo)
        subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        time.sleep(1.5)

        # Inicia o servidor com caminhos absolutos e raw strings
        subprocess.Popen(
            [r"C:\PortableAI\llama_extracted\llama-server.exe", "-m", modelo, "-c", "4096", "--port", "8080", "-ngl", "35", "-t", "8", "--host", "127.0.0.1"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW
        )
        print(f"✅ KAEL: llama-server iniciado com {Path(modelo).name}")
    except Exception as e:
        print(f"❌ KAEL: falha ao iniciar motor: {e}")
        return False

    # Aguarda o health check ficar online
    for i in range(espera):
        time.sleep(1)
        if motor_online():
            print(f"🚀 KAEL: Motor pronto em {i+1}s!")
            return True

    print("⚠️ KAEL: Timeout ao iniciar motor. Verifique se o modelo existe.")
    return False


class CloudSleepManager:
    def __init__(self, modelo_path=None, timeout_minutos=5):
        self.modelo_path = str(modelo_path or MODELO_PADRAO)
        self.timeout_segundos = timeout_minutos * 60
        registrar_atividade()
        threading.Thread(target=self._monitor_loop, daemon=True).start()
        print("💤 Sono inteligente ativo (atividade compartilhada entre processos).")

    def is_model_running(self) -> bool:
        return motor_online()

    def wake_up(self):
        print("👁️ KAEL: Detectada atividade. Verificando motor...")
        registrar_atividade()
        return garantir_motor(self.modelo_path)

    def go_to_sleep(self):
        if self.is_model_running():
            print("🌙 KAEL: hibernando o motor para liberar RAM.")
            subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            gc.collect()

    def _monitor_loop(self):
        while True:
            time.sleep(30)
            try:
                if ATIVIDADE_FILE.exists():
                    ultima = float(ATIVIDADE_FILE.read_text(encoding="utf-8"))
                    if time.time() - ultima > self.timeout_segundos:
                        if not Path("data/sem_hibernacao").exists():
                            self.go_to_sleep()
            except Exception:
                pass

# Instância global para ser importada pelos routes
kael_sleep_manager = CloudSleepManager()
