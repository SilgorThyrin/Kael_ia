"""Heartbeat e identidade enxuta estilo OpenClaw para o Kael no Termux."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

RAIZ_PROJETO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

BASE_DIR = Path(RAIZ_PROJETO)
DIARIO_DIR = BASE_DIR / "data" / "diario"
SOUL_PATH = BASE_DIR / "SOUL.md"


def resumo_soul_compacto(max_chars: int = 280) -> str:
    if not SOUL_PATH.exists():
        return ""
    linhas = [
        ln.strip("- ").strip()
        for ln in SOUL_PATH.read_text(encoding="utf-8").splitlines()
        if ln.strip().startswith("-")
    ]
    if not linhas:
        return ""
    txt = "Diretrizes Kael: " + " | ".join(linhas)
    return txt[:max_chars]


def executar_heartbeat() -> str:
    from scripts.pulso_vivo import registrar_pulso_online

    obs = registrar_pulso_online(notificar_android=True)
    DIARIO_DIR.mkdir(parents=True, exist_ok=True)
    hoje = datetime.now().strftime("%Y-%m-%d")
    arq_diario = DIARIO_DIR / f"{hoje}.md"

    entrada = (
        f"- {obs.get('hora')} | RAM={obs.get('mem_disponivel_mb')}MB | "
        f"8080={'ON' if obs.get('motor_8080_ativo') else 'OFF'} | "
        f"Aethelgard={obs.get('arquivos_aethelgard')} arq | "
        f"alerta={obs.get('tem_alerta')}\n"
    )
    with open(arq_diario, "a", encoding="utf-8") as fp:
        fp.write(entrada)

    if obs.get("tem_alerta"):
        return f"ATENÇÃO — {obs.get('mensagem')}"
    return f"HEARTBEAT_OK — {obs.get('mensagem')}"


if __name__ == "__main__":
    print(executar_heartbeat())
