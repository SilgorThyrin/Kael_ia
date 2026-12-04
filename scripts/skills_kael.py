"""Catálogo e consulta leve de skills sob demanda para o Kael."""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_FILE = BASE_DIR / "data" / "skills_kael.json"


def carregar_skills() -> list[dict]:
    if not SKILLS_FILE.exists():
        return []
    try:
        dados = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
        skills = dados.get("skills", []) if isinstance(dados, dict) else []
        return [s for s in skills if isinstance(s, dict)]
    except Exception:
        return []


def formatar_skills_kael(filtro_texto: str = "", compacto: bool = False) -> str:
    skills = carregar_skills()
    if not skills:
        return "Nenhuma skill cadastrada em `data/skills_kael.json`."

    termo = (filtro_texto or "").strip().lower()
    if termo:
        filtradas = [
            s for s in skills
            if termo in s.get("id", "").lower()
            or termo in s.get("nome", "").lower()
            or any(termo in str(g).lower() for g in s.get("gatilhos", []))
        ]
        if filtradas:
            skills = filtradas

    if compacto:
        linhas = ["Skills ativas do Kael:"]
        for s in skills[:4]:
            passos_curtos = " | ".join(s.get("passos", [])[:2])
            linhas.append(f"- [{s.get('id')}] {s.get('nome')}: {passos_curtos}")
        return "\n".join(linhas)

    linhas = ["**Skills Disponíveis no Kael:**"]
    for s in skills:
        linhas.append(f"- **{s.get('nome')}** (`{s.get('id')}`):")
        for passo in s.get("passos", []):
            linhas.append(f"  - {passo}")
    return "\n".join(linhas)




def skills_para_prompt(texto: str, max_skills: int = 2) -> str:
    """Retorna resumo curto apenas das skills cujos gatilhos aparecem em texto."""
    low = (texto or "").lower()
    if not low.strip():
        return ""
    casadas = []
    for s in carregar_skills():
        gatilhos = [str(g).lower() for g in s.get("gatilhos", [])]
        if any(g and g in low for g in gatilhos):
            casadas.append(s)
    if not casadas:
        return ""
    linhas = ["Skills aplicáveis:"]
    for s in casadas[:max_skills]:
        resumo = " | ".join(s.get("passos", [])[:2])
        linhas.append(f"- {s.get('id')}: {resumo}")
    return "\n".join(linhas)


if __name__ == "__main__":
    print(formatar_skills_kael())
