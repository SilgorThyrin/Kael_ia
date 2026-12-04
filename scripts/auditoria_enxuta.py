"""Auditoria rápida de backups, logs e integridade do Kael."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BACKUPS_DIR = Path.home() / "Kael_ia_backups"
LOGS_DIR = BASE_DIR / "logs"


def rotacionar_backups_e_logs(manter_por_prefixo: int = 3, max_kb_log: int = 512) -> str:
    removidos = 0
    if BACKUPS_DIR.exists():
        grupos: dict[str, list[Path]] = defaultdict(list)
        for arq in BACKUPS_DIR.iterdir():
            if not arq.is_file():
                continue
            prefixo = arq.name.split(".")[0]
            grupos[prefixo].append(arq)
        for _, arqs in grupos.items():
            ordenados = sorted(arqs, key=lambda p: p.stat().st_mtime, reverse=True)
            for antigo in ordenados[manter_por_prefixo:]:
                try:
                    antigo.unlink()
                    removidos += 1
                except Exception:
                    pass

    logs_podados = 0
    if LOGS_DIR.exists():
        for log_arq in LOGS_DIR.glob("*.log"):
            try:
                if log_arq.stat().st_size > max_kb_log * 1024:
                    linhas = log_arq.read_text(encoding="utf-8", errors="ignore").splitlines()
                    log_arq.write_text("\n".join(linhas[-120:]) + "\n", encoding="utf-8")
                    logs_podados += 1
            except Exception:
                pass

    total_restante = len(list(BACKUPS_DIR.glob("*"))) if BACKUPS_DIR.exists() else 0
    return (
        f"**Auditoria Enxuta Concluída:**\n"
        f"- **Backups antigos removidos:** {removidos} (restantes em `~/Kael_ia_backups`: {total_restante})\n"
        f"- **Logs compactados:** {logs_podados}"
    )


if __name__ == "__main__":
    print(rotacionar_backups_e_logs())
