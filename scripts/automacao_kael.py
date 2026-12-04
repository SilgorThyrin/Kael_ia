"""Rotina unificada de automação do Kael no Termux/Android."""

from __future__ import annotations

import json
import py_compile
import subprocess
import urllib.request
from datetime import datetime
import sys
from pathlib import Path

RAIZ_PROJETO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
ARQ_LOG = LOGS_DIR / "kael_auto.log"


def _api_8000_online() -> bool:
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def _compilar_arquivos_python() -> tuple[int, list[str]]:
    verificados = 0
    erros: list[str] = []
    pastas = [BASE_DIR / "core", BASE_DIR / "routes", BASE_DIR / "scripts"]
    for pasta in pastas:
        if not pasta.exists():
            continue
        for arq in sorted(pasta.rglob("*.py")):
            if "__pycache__" in arq.parts:
                continue
            verificados += 1
            try:
                py_compile.compile(str(arq), doraise=True)
            except Exception as exc:
                erros.append(f"{arq.relative_to(BASE_DIR)}: {exc}")
    return verificados, erros


def _atualizar_padroes() -> int:
    try:
        from scripts.extrair_padroes import extrair_padroes
        doc = extrair_padroes()
        return len(doc.get("padroes", []))
    except Exception:
        return 0


def _estado_motor_8080() -> str:
    try:
        proc = subprocess.run(
            ["pgrep", "-f", "llama-server"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        ativos = [p.strip() for p in (proc.stdout or "").splitlines() if p.strip().isdigit()]
        return "ATIVO" if ativos else "DORMINDO"
    except Exception:
        return "DESCONHECIDO"


def executar_automacao_kael(garantir_api: bool = True) -> str:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    api_ok = _api_8000_online()

    if not api_ok and garantir_api:
        kael_sh = Path.home() / ".shortcuts" / "Kael.sh"
        if kael_sh.exists():
            subprocess.run(["bash", str(kael_sh), "acordar"], timeout=10, check=False)
            api_ok = _api_8000_online()

    verificados, erros_py = _compilar_arquivos_python()
    total_padroes = _atualizar_padroes()
    motor_8080 = _estado_motor_8080()

    resumo = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "api_8000_online": api_ok,
        "motor_8080": motor_8080,
        "py_verificados": verificados,
        "erros_py": len(erros_py),
        "padroes_catalogados": total_padroes,
    }
    with open(ARQ_LOG, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(resumo, ensure_ascii=False) + "\n")

    linhas = [
        "**Automação do Kael executada:**",
        f"- **API 8000:** {'ONLINE' if api_ok else 'OFFLINE'} | **Motor 8080:** {motor_8080}",
        f"- **Validação Python:** {verificados} arquivo(s) verificados ({len(erros_py)} erro(s))",
        f"- **Catálogo de padrões:** {total_padroes} padrão(ões) sincronizado(s) em `data/padroes_extraidos.json`",
    ]
    if erros_py:
        linhas.append("- **Erros encontrados:** " + "; ".join(erros_py[:4]))
    return "\n".join(linhas)


if __name__ == "__main__":
    print(executar_automacao_kael(garantir_api=True))
