"""Watchdog Unificado do Kael: Cura a API 8000 (Flask) e o Motor 8080 (llama.cpp)
de forma autônoma. Detecta o que caiu, reinicia, e escala para a nuvem se não der.
Modo daemon: roda em loop a cada N segundos para vigilância 24/7."""
from __future__ import annotations
import os, sys, json, time, socket, subprocess, shutil
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
APRENDIZADO = BASE_DIR / "data" / "aprendizado_kael.json"
LOG = BASE_DIR / "kael_server.log"

API_URL = "http://127.0.0.1:8000/health"
MOTOR_URL = "http://127.0.0.1:8080/v1/models"
INTERVALO_DAEMON = 60  # segundos entre verificações

def _log(m): print(f"[{datetime.now().strftime('%H:%M:%S')}] {m}")

def _api_viva() -> bool:
    try:
        import requests
        return requests.get(API_URL, timeout=4).status_code == 200
    except Exception:
        return False

def _motor_vivo() -> bool:
    try:
        import requests
        return requests.get(MOTOR_URL, timeout=4).status_code == 200
    except Exception:
        return False

def _reiniciar_api() -> bool:
    """Mata e reinicia o servidor Flask (API 8000) de forma desacoplada."""
    _log("🔄 Reiniciando API 8000 (Flask)...")
    subprocess.run(["pkill", "-f", "kael_app.py"], capture_output=True)
    time.sleep(2)
    try:
        subprocess.Popen(
            ["nohup", "python3", "kael_app.py", "start"],
            stdout=open(LOG, "a"), stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, start_new_session=True
        )
        for _ in range(10):
            time.sleep(2)
            if _api_viva():
                _log("✅ API 8000 recuperada!")
                return True
    except Exception as e:
        _log(f"❌ Falha ao reiniciar API: {e}")
    return False

def _reiniciar_motor() -> bool:
    """Mata zumbis e reinicia o llama-server (Motor 8080)."""
    _log("🔄 Reiniciando Motor 8080 (llama-server)...")
    subprocess.run(["pkill", "-9", "-f", "llama-server"], capture_output=True)
    time.sleep(2)
    scripts = [BASE_DIR / "start_llama_smart.sh", BASE_DIR / "start_llama.sh"]
    for s in scripts:
        if s.exists():
            try:
                subprocess.Popen(["sh", str(s)], stdout=open(LOG, "a"),
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 start_new_session=True)
                for _ in range(15):
                    time.sleep(2)
                    if _motor_vivo():
                        _log("✅ Motor 8080 recuperado!")
                        return True
            except Exception:
                continue
    return False

def _registrar(evento: dict):
    dados = {"auto_healing": []}
    if APRENDIZADO.exists():
        try: dados = json.loads(APRENDIZADO.read_text(encoding="utf-8"))
        except Exception: pass
    dados.setdefault("auto_healing", []).append(evento)
    dados["auto_healing"] = dados["auto_healing"][-30:]
    APRENDIZADO.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")

def curar_tudo() -> dict:
    """Verifica e cura AMBOS os serviços. Retorna o status final."""
    api_ok = _api_viva()
    motor_ok = _motor_vivo()
    _log(f"🩺 Status: API={'✅' if api_ok else '❌'} | Motor={'✅' if motor_ok else '❌'}")

    # Cura a API primeiro (é a ponte do APK)
    if not api_ok:
        api_ok = _reiniciar_api()

    # Cura o motor; se não voltar, escala para nuvem (API ainda serve)
    if not motor_ok:
        motor_ok = _reiniciar_motor()
        if not motor_ok:
            _log("⚠️  Motor não voltou. Escalando para API externa (nuvem).")
            _registrar({"timestamp": datetime.now().isoformat(),
                        "acao": "motor_escalou_nuvem", "api_ok": api_ok, "motor_ok": False})

    _registrar({"timestamp": datetime.now().isoformat(),
                "acao": "verificacao", "api_ok": api_ok, "motor_ok": motor_ok})
    return {"api_ok": api_ok, "motor_ok": motor_ok}

def daemon():
    """Loop 24/7 de vigilância e auto-cura."""
    _log(f"🛡️  Watchdog do Kael iniciado (verificação a cada {INTERVALO_DAEMON}s). Ctrl+C para parar.")
    while True:
        try:
            curar_tudo()
        except Exception as e:
            _log(f"Erro no watchdog: {e}")
        time.sleep(INTERVALO_DAEMON)

if __name__ == "__main__":
    if "--daemon" in sys.argv:
        daemon()
    else:
        resultado = curar_tudo()
        print("\n📊 Resultado:", json.dumps(resultado, ensure_ascii=False))
