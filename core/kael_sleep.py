import gc, subprocess, threading, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
ATIVIDADE_FILE = DATA / "kael_atividade"
PAUSA_FILE = DATA / "sem_hibernacao"
MODELO_PADRAO = Path.home() / "modelos" / "qwen2.5-0.5b.gguf"


def registrar_atividade():
    try:
        DATA.mkdir(parents=True, exist_ok=True)
        ATIVIDADE_FILE.write_text(str(time.time()), encoding="utf-8")
    except Exception:
        pass


def motor_online(timeout=1.5) -> bool:
    try:
        urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=timeout).read()
        return True
    except Exception:
        return False


def garantir_motor(modelo_path=None, espera=30) -> bool:
    registrar_atividade()
    if motor_online():
        return True
    
    print("🔌 KAEL: Motor offline. Iniciando llama-server...")
    modelo = str(modelo_path or MODELO_PADRAO)
    try:
        # Mata qualquer processo zombie antes de iniciar
        subprocess.run(["pkill", "-9", "-f", "llama-server"], capture_output=True)
        time.sleep(1)
        
        subprocess.Popen(
            ["llama-server", "-m", modelo, "-c", "2048", "--port", "8080", "-ngl", "0"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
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
            subprocess.run(["pkill", "-9", "-f", "llama-server"], capture_output=True)
            gc.collect()

    def _ultima_atividade(self):
        try:
            return ATIVIDADE_FILE.stat().st_mtime
        except Exception:
            return time.time()

    def _monitor_loop(self):
        while True:
            time.sleep(30)
            try:
                if PAUSA_FILE.exists():
                    continue
                if not self.is_model_running():
                    continue
                if time.time() - self._ultima_atividade() > self.timeout_segundos:
                    self.go_to_sleep()
            except Exception:
                pass


kael_sleep_manager = CloudSleepManager()
