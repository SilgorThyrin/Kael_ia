"""Checagem leve ao ficar online para registrar um aviso proativo curto."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ_PROJETO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

AVISO_PATH = Path(RAIZ_PROJETO) / "data" / "aviso_online.json"


def _coletar_observacao() -> dict:
    agora = datetime.now().strftime("%H:%M")
    mem_mb = None
    try:
        for ln in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if ln.startswith("MemAvailable:"):
                mem_mb = round(int(ln.split()[1]) / 1024)
                break
    except Exception:
        pass

    motor_8080 = False
    try:
        pg = subprocess.run(["pgrep", "-f", "llama-server"], capture_output=True, text=True, timeout=2, check=False)
        motor_8080 = any(p.strip().isdigit() for p in (pg.stdout or "").splitlines())
    except Exception:
        pass

    proj_aethelgard = Path.home() / "Projetos" / "Ecos_de_Aethelgard"
    qtd_aethelgard = len([p for p in proj_aethelgard.rglob("*") if p.is_file()]) if proj_aethelgard.exists() else 0

    alertas = []
    if mem_mb is not None and mem_mb < 900:
        alertas.append(f"RAM livre baixa ({mem_mb} MB)")
    if motor_8080 and mem_mb is not None and mem_mb < 1200:
        alertas.append("motor 8080 ativo com pouca margem de RAM")

    if alertas:
        mensagem = f"[{agora}] Kael online — atenção: " + ", ".join(alertas) + "."
    else:
        ram_txt = f"{mem_mb} MB RAM livres" if mem_mb is not None else "RAM ok"
        motor_txt = "8080 dormindo" if not motor_8080 else "8080 ativo"
        mensagem = f"[{agora}] Kael online — {ram_txt}, {motor_txt} e {qtd_aethelgard} arquivo(s) em Ecos de Aethelgard."

    return {
        "ts": time.time(),
        "hora": agora,
        "mem_disponivel_mb": mem_mb,
        "motor_8080_ativo": motor_8080,
        "arquivos_aethelgard": qtd_aethelgard,
        "tem_alerta": bool(alertas),
        "mensagem": mensagem,
    }


def registrar_pulso_online(notificar_android: bool = True) -> dict:
    obs = _coletar_observacao()
    AVISO_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = AVISO_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(obs, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(AVISO_PATH)

    if notificar_android and obs.get("tem_alerta") and shutil.which("termux-notification"):
        try:
            subprocess.run(
                ["termux-notification", "-t", "Kael IA", "-c", obs["mensagem"], "--id", "kael_pulso"],
                timeout=4,
                check=False,
            )
        except Exception:
            pass
    return obs


def ler_aviso_online() -> str:
    if not AVISO_PATH.exists():
        return ""
    try:
        dados = json.loads(AVISO_PATH.read_text(encoding="utf-8"))
        return str(dados.get("mensagem") or "")
    except Exception:
        return ""


if __name__ == "__main__":
    print(json.dumps(registrar_pulso_online(notificar_android=False), ensure_ascii=False, indent=2))
