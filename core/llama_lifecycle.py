import platform
# -*- coding: utf-8 -*-
"""
Gerenciador unificado do ciclo de vida do llama-server (porta 8080),
estado do turno ativo, watchdog e wake-lock do Termux.
"""
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
import requests

_LLAMA_LOCK = threading.Lock()
_TURNO_LOCK = threading.Lock()
_TIMER_LOCK = threading.Lock()

_LLAMA_PROC = None
_TIMER_EVT = None
_ULTIMA_ATIVIDADE = time.time()

_IDLE_TIMEOUT_S = int(os.environ.get("KAEL_LLAMA_IDLE_SECONDS") or "90")
_LLAMA_CTX = int(os.environ.get("KAEL_LLAMA_CTX") or "4096")

TURNO_STATE = {
    "ativo": False,
    "cancelado": False,
    "etapa": "ocioso",
    "inicio": 0.0,
    "turno_id": 0,
}
ULTIMO_AVISO_TRAVA = None


def wake_lock(ativar: bool) -> None:
    try:
        cmd = ["termux-wake-lock"] if ativar else ["termux-wake-unlock"]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    except Exception:
        pass


def marcar_atividade() -> None:
    global _ULTIMA_ATIVIDADE
    _ULTIMA_ATIVIDADE = time.time()


def llama_esta_ativo() -> bool:
    try:
        r = requests.get("http://127.0.0.1:8080/health", timeout=1.5)
        return r.status_code == 200
    except Exception:
        return False


def iniciar_turno(etapa: str = "iniciando") -> int:
    marcar_atividade()
    with _TURNO_LOCK:
        TURNO_STATE["turno_id"] += 1
        TURNO_STATE["ativo"] = True
        TURNO_STATE["cancelado"] = False
        TURNO_STATE["etapa"] = etapa
        TURNO_STATE["inicio"] = time.time()
        wake_lock(True)
        return TURNO_STATE["turno_id"]


def set_etapa(etapa: str) -> None:
    with _TURNO_LOCK:
        if TURNO_STATE["ativo"]:
            TURNO_STATE["etapa"] = etapa


def cancelar_turno() -> None:
    with _TURNO_LOCK:
        TURNO_STATE["cancelado"] = True
        TURNO_STATE["ativo"] = False
        TURNO_STATE["etapa"] = "cancelado pelo usuario"


def foi_cancelado() -> bool:
    with _TURNO_LOCK:
        return bool(TURNO_STATE["cancelado"])


def finalizar_turno() -> None:
    with _TURNO_LOCK:
        TURNO_STATE["ativo"] = False
        TURNO_STATE["etapa"] = "concluido"
    agendar_dormir_llama(atraso_minimo_s=15)


def matar_llama(motivo: str = "idle") -> bool:
    global _LLAMA_PROC
    with _LLAMA_LOCK:
        if _LLAMA_PROC is not None and _LLAMA_PROC.poll() is None:
            try:
                _LLAMA_PROC.terminate()
                _LLAMA_PROC.wait(timeout=4)
            except Exception:
                try:
                    _LLAMA_PROC.kill()
                except Exception:
                    pass
        _LLAMA_PROC = None
        try:
            subprocess.run(
                (["taskkill", "/F", "/IM", "llama-server.exe"] if platform.system() == "Windows" else ["pkill", "-f", "llama-server"]),
                timeout=3,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass
    set_etapa(f"llama-server dormiu ({motivo})")
    wake_lock(False)
    return not llama_esta_ativo()


def dormir_llama_se_ocioso() -> bool:
    with _TURNO_LOCK:
        if TURNO_STATE.get("ativo"):
            return False
    return matar_llama("economia de bateria")


def agendar_dormir_llama(atraso_minimo_s: int | None = None) -> None:
    global _TIMER_EVT
    marcar_atividade()
    timeout_alvo = atraso_minimo_s if atraso_minimo_s is not None else _IDLE_TIMEOUT_S

    with _TIMER_LOCK:
        if _TIMER_EVT is not None:
            _TIMER_EVT.set()
        evt = threading.Event()
        _TIMER_EVT = evt

    def _vigia():
        while True:
            restante = timeout_alvo - (time.time() - _ULTIMA_ATIVIDADE)
            if restante <= 0:
                break
            if evt.wait(timeout=min(restante, 5.0)):
                return
        dormir_llama_se_ocioso()

    threading.Thread(target=_vigia, daemon=True).start()


def _perfil_hardware_ativo() -> tuple[int, int, str]:
    import json as _json
    perfil_p = Path.home() / "Kael_ia" / "data" / "perfil_hardware.json"
    if not perfil_p.exists():
        try:
            from scripts.otimizador_hardware import otimizar_e_adaptar_aparelho
            otimizar_e_adaptar_aparelho(aplicar=True)
        except Exception:
            pass
    ctx = int(os.environ.get("KAEL_LLAMA_CTX") or "2048")
    threads = 4
    modelo_nome = "modelo_local.gguf"
    try:
        if perfil_p.exists():
            dados = _json.loads(perfil_p.read_text(encoding="utf-8"))
            if not os.environ.get("KAEL_LLAMA_CTX"):
                ctx = int(dados.get("ctx_size") or ctx)
            threads = int(dados.get("threads") or threads)
            modelo_nome = str(dados.get("modelo_escolhido") or modelo_nome)
    except Exception:
        pass
    return ctx, threads, modelo_nome


def acordar_llama(espera_max_s: float = 30.0) -> bool:
    """Acorda o llama-server sob demanda com lock único e agenda o sleep após o uso."""
    global _LLAMA_PROC
    marcar_atividade()
    if llama_esta_ativo():
        agendar_dormir_llama()
        return True

    with _LLAMA_LOCK:
        if llama_esta_ativo():
            agendar_dormir_llama()
            return True

        set_etapa("acordando llama-server sob demanda")
        modelo = Path.home() / "modelos" / "modelo_local.gguf"
        if not modelo.exists():
            return False

        candidatos = [
            r"C:\PortableAI\llama_extracted\llama-server.exe",
            (r"C:\PortableAI\llama_extracted\llama-server.exe" if platform.system() != "Windows" else r"C:\PortableAI\llama_extracted\llama-server.exe"),
            r"C:\PortableAI\llama_extracted\llama-server.exe",
        ]
        bin_path = next((c for c in candidatos if c and Path(c).exists()), None)
        if not bin_path:
            return False

        try:
            subprocess.run(
                (["taskkill", "/F", "/IM", "llama-server.exe"] if platform.system() == "Windows" else ["pkill", "-f", "llama-server"]),
                timeout=2,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass
        time.sleep(0.4)

        log_path = Path.home() / "llama_server.log"
        try:
            log_fp = open(str(log_path), "a", encoding="utf-8")
        except Exception:
            log_fp = subprocess.DEVNULL

        _ctx_hw, _th_hw, _ = _perfil_hardware_ativo()
        try:
            _LLAMA_PROC = subprocess.Popen(
                [
                    bin_path,
                    "-m", str(modelo),
                    "--host", "127.0.0.1",
                    "--port", "8080",
                    "-c", str(_ctx_hw),
                    "-np", "1",
                    "-t", str(_th_hw),
                    "--no-warmup",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=log_fp,
            )
        except Exception as exc:
            set_etapa(f"falha ao subir llama: {exc}")
            return False

        t0 = time.time()
        while time.time() - t0 < espera_max_s:
            if llama_esta_ativo():
                agendar_dormir_llama()
                return True
            if _LLAMA_PROC.poll() is not None:
                return False
            time.sleep(0.3)
        return False


def status_llama() -> dict:
    ativo = llama_esta_ativo()
    ocioso_s = int(max(0, time.time() - _ULTIMA_ATIVIDADE))
    _ctx_hw, _th_hw, _mod_hw = _perfil_hardware_ativo()
    return {
        "estado": "ACORDADO" if ativo else "DORMINDO",
        "ocioso_segundos": ocioso_s,
        "idle_timeout_segundos": _IDLE_TIMEOUT_S,
        "contexto": _ctx_hw,
        "threads": _th_hw,
        "modelo": _mod_hw,
    }


def status_turno() -> dict:
    with _TURNO_LOCK:
        decorrido = round(time.time() - TURNO_STATE["inicio"], 1) if TURNO_STATE["ativo"] else 0.0
        return {
            "ativo": TURNO_STATE["ativo"],
            "cancelado": TURNO_STATE["cancelado"],
            "etapa": TURNO_STATE["etapa"],
            "decorrido_s": decorrido,
            "aviso_travamento": ULTIMO_AVISO_TRAVA,
        }
