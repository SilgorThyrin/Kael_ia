import os
import time
import subprocess

HEARTBEAT_FILE = os.path.expanduser("~/.kael_heartbeat")
TIMEOUT_SECONDS = 300  # 5 minutos de inatividade para dormir

def bater_coracao():
    """Registra que o Kael está sendo usado agora."""
    try:
        with open(HEARTBEAT_FILE, 'a') as f:
            f.write(str(time.time()))
    except Exception:
        pass

def verificar_e_dormir():
    """Verifica se passou do tempo e mata o servidor se necessário."""
    if not os.path.exists(HEARTBEAT_FILE):
        return
        
    mtime = os.path.getmtime(HEARTBEAT_FILE)
    if time.time() - mtime > TIMEOUT_SECONDS:
        # Verifica se o llama-server ainda está rodando
        result = subprocess.run(["pgrep", "-f", "llama-server"], capture_output=True, timeout=5)
        if result.returncode == 0:
            print("💤 [Smart Sleep] Inatividade de 5 min. Colocando o motor para dormir (liberando RAM)...")
            subprocess.run(["pkill", "-f", "llama-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            print("✅ [Smart Sleep] Motor dormindo. RAM liberada.")

def iniciar_daemon():
    print("🛡️ Smart Sleep Daemon iniciado. Monitorando inatividade...")
    while True:
        time.sleep(60) # Checa a cada 60 segundos
        verificar_e_dormir()

if __name__ == "__main__":
    iniciar_daemon()
