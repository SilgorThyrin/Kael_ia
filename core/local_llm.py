import urllib.request
import json
import time
import os
import subprocess

API_URL = "http://127.0.0.1:8080/v1/chat/completions"
HEARTBEAT_FILE = os.path.expanduser("~/.kael_heartbeat")
START_SCRIPT = "/data/data/com.termux/files/home/Kael_ia/start_motor_zumbi.sh"

def bater_coracao():
    try:
        with open(HEARTBEAT_FILE, 'a') as f:
            f.write(str(time.time()))
    except Exception:
        pass

def acordar_motor_se_necessario():
    """Verifica se o motor está rodando. Se não, inicia."""
    result = subprocess.run(["pgrep", "-f", "llama-server"], capture_output=True, timeout=5)
    if result.returncode != 0:
        print("⏰ [Smart Sleep] Motor dormindo. Acordando...")
        subprocess.run(["bash", START_SCRIPT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        time.sleep(4) # Aguarda o modelo carregar na RAM

def gerar_resposta_local(prompt: str, max_tokens: int = 256, temperatura: float = 0.7, tentativas: int = 3) -> str:
    # 1. Registra atividade (reseta o contador de 5 minutos)
    bater_coracao()
    
    payload = {
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperatura,
        "stream": False
    }
    data = json.dumps(payload).encode('utf-8')
    
    for tentativa in range(tentativas):
        try:
            req = urllib.request.Request(API_URL, data=data, headers={'Content-Type': 'application/json'}, method='POST')
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode('utf-8'))
            return result['choices'][0]['message']['content'].strip()
            
        except Exception as e:
            # Se falhar na primeira tentativa, pode ser que o motor esteja dormindo
            if tentativa == 0:
                acordar_motor_se_necessario()
                time.sleep(1.5)
                continue
            return f"[ERRO] Falha após {tentativas} tentativas: {type(e).__name__}"
            
    return "[ERRO] Sem resposta."
