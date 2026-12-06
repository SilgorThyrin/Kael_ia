"""Skill Auto-Healing: Watchdog inteligente que diagnostica, mata zumbis,
valida o modelo e reinicia serviços caídos — ou escala para a nuvem se não der."""
from __future__ import annotations
import os, sys, json, time, socket, subprocess, shutil
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
APRENDIZADO = BASE_DIR / "data" / "aprendizado_kael.json"
MODEL_PATH = Path.home() / "modelos" / "modelo_local.gguf"
TAMANHO_MINIMO_MB = 300
MAX_TENTATIVAS = 2

# Caminhos onde o llama-server pode estar no Termux
CAMINHOS_LLAMA = [
    shutil.which("llama-server"),
    str(Path.home() / "modelos" / "llama-server"),
    str(Path.home() / "termux-llama" / "llama-server"),
    "/data/data/com.termux/files/usr/bin/llama-server",
]

def _log(mensagem: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {mensagem}")

def _porta_responde(host: str, porta: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, porta), timeout=timeout):
            return True
    except OSError:
        return False

def _health_motor() -> bool:
    """Checa se o motor 8080 responde de verdade."""
    try:
        import requests
        r = requests.get("http://127.0.0.1:8080/v1/models", timeout=3)
        return r.status_code == 200
    except Exception:
        return False

def _encontrar_binario_llama() -> str | None:
    """Retorna o caminho do binário llama-server, testando múltiplos locais."""
    for caminho in CAMINHOS_LLAMA:
        if caminho and Path(caminho).exists() and os.access(caminho, os.X_OK):
            return caminho
    return None

def _diagnostico_motor() -> dict:
    """Diagnóstico profundo: o que está errado com o motor?"""
    status = {"zumbi_porta": False, "modelo_corrompido": False,
              "modelo_ausente": False, "binario_ausente": False}

    # 1. Processo vivo mas porta morta = HARD-HANG
    try:
        proc = subprocess.run(["pgrep", "-f", "llama-server"], capture_output=True, text=True)
        pid_vivo = bool(proc.stdout.strip())
        if pid_vivo and not _porta_responde("127.0.0.1", 8080):
            status["zumbi_porta"] = True
    except FileNotFoundError:
        pass  # pgrep pode não existir em alguns Termux

    # 2. Binário existe? (usa shutil.which + caminhos customizados)
    if not _encontrar_binario_llama():
        status["binario_ausente"] = True

    # 3. Modelo existe e íntegro? (resolve symlinks)
    try:
        modelo_real = MODEL_PATH.resolve()
        if not modelo_real.exists():
            status["modelo_ausente"] = True
        else:
            tam_mb = modelo_real.stat().st_size / (1024 * 1024)
            if tam_mb < TAMANHO_MINIMO_MB:
                status["modelo_corrompido"] = True
    except Exception:
        status["modelo_ausente"] = True

    return status

def _matar_zumbis():
    """Mata processos llama-server presos."""
    try:
        subprocess.run(["pkill", "-9", "-f", "llama-server"], capture_output=True)
    except Exception:
        pass
    time.sleep(2)

def _tentar_reiniciar_motor() -> bool:
    """Tenta subir o motor via scripts existentes do Kael."""
    start_scripts = [
        BASE_DIR / "start_llama_smart.sh",
        BASE_DIR / "start_llama.sh",
    ]
    for script in start_scripts:
        if script.exists():
            try:
                subprocess.Popen(
                    ["sh", str(script)],
                    stdout=open(BASE_DIR / "kael_server.log", "a"),
                    stderr=subprocess.STDOUT
                )
                for _ in range(15):
                    time.sleep(2)
                    if _health_motor():
                        return True
            except Exception:
                continue
    return False

def _registrar_acao(diagnostico: dict, acao: str, sucesso: bool):
    dados = {"historico_evolucao": []}
    if APRENDIZADO.exists():
        try:
            dados = json.loads(APRENDIZADO.read_text(encoding="utf-8"))
        except Exception:
            pass
    dados.setdefault("auto_healing", []).append({
        "timestamp": datetime.now().isoformat(),
        "diagnostico": diagnostico, "acao": acao, "sucesso": sucesso
    })
    dados["auto_healing"] = dados["auto_healing"][-20:]
    APRENDIZADO.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")

def curar_motor() -> dict:
    """Ciclo completo de auto-cura do motor 8080."""
    _log("🩺 Iniciando auto-cura do MOTOR 8080...")

    if _health_motor():
        _log("✅ Motor já está saudável. Nada a fazer.")
        return {"status": "ja_saudavel", "sucesso": True}

    diag = _diagnostico_motor()
    _log(f"🔎 Diagnóstico: {diag}")

    # CASO 1: Reinício NÃO resolve
    if diag["modelo_ausente"] or diag["modelo_corrompido"] or diag["binario_ausente"]:
        motivo = ("modelo ausente" if diag["modelo_ausente"]
                  else "modelo corrompido" if diag["modelo_corrompido"]
                  else "binario llama-server ausente (instale: pkg install llama-cpp)")
        _log(f"⚠️  Causa raiz não-resolúvel-por-reinicio: {motivo}.")
        _log("   → Escalando: usar API externa (nuvem) como fallback.")
        _registrar_acao(diag, f"escalar_para_nuvem ({motivo})", True)
        return {"status": "escalou_para_nuvem", "motivo": motivo, "sucesso": True}

    # CASO 2: Hard-hang → matar ANTES de reiniciar
    if diag["zumbi_porta"]:
        _log("💀 Hard-hang detectado. Matando zumbis...")
        _matar_zumbis()

    # CASO 3: Tentar reiniciar
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        _log(f"🔄 Tentativa de reinício {tentativa}/{MAX_TENTATIVAS}...")
        if _tentar_reiniciar_motor():
            _log("✅ Motor recuperado!")
            _registrar_acao(diag, f"reinicio_ok (tentativa {tentativa})", True)
            return {"status": "recuperado", "tentativa": tentativa, "sucesso": True}
        _matar_zumbis()

    # CASO 4: Escalar para nuvem
    _log("❌ Motor não recuperou. Escalando para API externa.")
    _registrar_acao(diag, "escalar_para_nuvem (reinicio_falhou)", True)
    return {"status": "escalou_para_nuvem", "motivo": "reinicio_falhou", "sucesso": True}

if __name__ == "__main__":
    resultado = curar_motor()
    print("\n📊 Resultado:", json.dumps(resultado, ensure_ascii=False))
