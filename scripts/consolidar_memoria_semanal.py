"""Consolida diários antigos em memória de longo prazo e arquiva."""
from __future__ import annotations
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DIARIO_DIR = BASE_DIR / "data" / "diario"
ARQUIVADOS_DIR = DIARIO_DIR / "arquivados"
MEMORY_FILE = BASE_DIR / "MEMORY.md"

def consolidar_memoria_semanal(dias_limite: int = 7) -> str:
    if not DIARIO_DIR.exists():
        return "⚠️ Pasta de diários não encontrada."

    ARQUIVADOS_DIR.mkdir(parents=True, exist_ok=True)
    hoje = datetime.now().date()
    arquivos_processados = 0
    novos_insights = []

    # Padrões para extrair valor do diário (conclusões e falhas)
    padrao_conclusao = re.compile(r"✅\s*(.+)", re.IGNORECASE)
    padrao_falha = re.compile(r"⚠️|❌|FALHA|ERRO\s*(.+)", re.IGNORECASE)

    for arquivo in DIARIO_DIR.glob("*.md"):
        # Garante que estamos pegando apenas arquivos diretos na pasta diario, não em subpastas
        if arquivo.parent != DIARIO_DIR:
            continue

        # Calcula idade do arquivo pela data de modificação
        idade_dias = (hoje - datetime.fromtimestamp(arquivo.stat().st_mtime).date()).days

        if idade_dias >= dias_limite:
            try:
                conteudo = arquivo.read_text(encoding="utf-8")
                insights_encontrados = False

                for linha in conteudo.splitlines():
                    if padrao_conclusao.search(linha) or padrao_falha.search(linha):
                        data_arq = arquivo.stem
                        novos_insights.append(f"- [{data_arq}] {linha.strip()}")
                        insights_encontrados = True

                if insights_encontrados:
                    destino = ARQUIVADOS_DIR / arquivo.name
                    shutil.move(str(arquivo), str(destino))
                    arquivos_processados += 1

            except Exception as e:
                print(f"Erro ao processar {arquivo.name}: {e}")

    if novos_insights:
        header = f"\n### 🧠 Atualização de Memória ({hoje.strftime('%Y-%m-%d')})\n"
        bloco_memoria = header + "\n".join(novos_insights) + "\n"

        if MEMORY_FILE.exists():
            conteudo_existente = MEMORY_FILE.read_text(encoding="utf-8")
            MEMORY_FILE.write_text(conteudo_existente + bloco_memoria, encoding="utf-8")
        else:
            MEMORY_FILE.write_text(f"# MEMORY.md - Memória de Longo Prazo do Kael\n{bloco_memoria}", encoding="utf-8")

        return f"✅ Consolidação concluída: {arquivos_processados} diários arquivados e {len(novos_insights)} insights adicionados ao MEMORY.md."
    else:
        return f"ℹ️ Nenhum diário antigo (>={dias_limite} dias) ou novos insights encontrados para consolidar."

if __name__ == "__main__":
    print(consolidar_memoria_semanal())
