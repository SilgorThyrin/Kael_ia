"""Extrai padrões técnicos e soluções validadas do Kael para data/padroes_extraidos.json."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SAIDA_PADROES = DATA_DIR / "padroes_extraidos.json"


def _git_commits_recentes(limite: int = 8) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "log", f"-n{limite}", "--oneline"],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    except Exception:
        pass
    return []


def _ler_json_seguro(caminho: Path, padrao):
    if not caminho.exists():
        return padrao
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except Exception:
        return padrao


def extrair_padroes() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    commits = _git_commits_recentes(8)
    aprendizado = _ler_json_seguro(DATA_DIR / "aprendizado_kael.json", {})

    padroes_base = [
        {
            "id": "midia_roteador_direto",
            "area": "roteamento_e_midia",
            "regra": "Capturar pedidos naturais de imagem e vídeo no roteador (scripts/kael_apps_router.py) e acionar ferramenta_midia diretamente, evitando propostas de código em texto ou respostas de 'sem ação pendente'.",
            "arquivos": ["scripts/kael_apps_router.py", "scripts/ferramenta_midia.py"],
        },
        {
            "id": "android_midia_sem_bitmap_pesado",
            "area": "kael_assist_android",
            "regra": "Abrir imagens e vídeos via Intent/visualizador externo ou atalho Mídia em vez de decodificar bitmaps grandes no ScrollView, prevenindo travamentos no Termux.",
            "arquivos": ["android_assist/src/main/kotlin/com/kael/assist/KaelAssistActivity.kt"],
        },
        {
            "id": "higiene_tres_camadas",
            "area": "gestao_de_contexto",
            "regra": "Aplicar compressão de saída de terminal (RTK), saneamento de retorno de ferramentas (context-mode) e margem livre (Headroom) antes de montar prompts para o motor local (-c 2048) e nuvem.",
            "arquivos": ["scripts/contexto_higiene.py", "core/ceo_ai.py", "core/external_apis.py"],
        },
    ]

    resumo_aprendizado = []
    if isinstance(aprendizado, dict):
        for chave, valor in list(aprendizado.items())[:10]:
            resumo_aprendizado.append({"chave": str(chave), "resumo": str(valor)[:240]})
    elif isinstance(aprendizado, list):
        for item in aprendizado[:10]:
            resumo_aprendizado.append({"item": str(item)[:240]})

    documento = {
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
        "padroes": padroes_base,
        "commits_recentes": commits,
        "aprendizados_locais": resumo_aprendizado,
    }
    SAIDA_PADROES.write_text(json.dumps(documento, ensure_ascii=False, indent=2), encoding="utf-8")
    return documento




def formatar_padroes_kael(compacto: bool = False) -> str:
    """Retorna os padrões validados de data/padroes_extraidos.json em formato leve."""
    doc = _ler_json_seguro(SAIDA_PADROES, None)
    if not isinstance(doc, dict) or not doc.get("padroes"):
        doc = extrair_padroes()
    padroes = doc.get("padroes", [])
    if compacto:
        linhas = [f"- [{p.get('id')}]: {p.get('regra')}" for p in padroes[:6]]
        return "Padrões técnicos validados do Kael:\n" + "\n".join(linhas)
    linhas = ["**Padrões Técnicos Extraídos do Kael:**"]
    for p in padroes:
        arqs = ", ".join(f"`{a}`" for a in p.get("arquivos", []))
        linhas.append(f"- **{p.get('id')}** ({p.get('area')}): {p.get('regra')} [{arqs}]")
    return "\n".join(linhas)


if __name__ == "__main__":
    doc = extrair_padroes()
    print(f"PADROES_EXTRAIDOS_OK: {len(doc['padroes'])} padrões salvos em {SAIDA_PADROES}")
