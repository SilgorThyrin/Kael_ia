"""Valida em lote todos os scripts Luau no projeto Ecos de Aethelgard."""
from __future__ import annotations
import sys
from pathlib import Path

RAIZ_PROJETO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

PROJ_AETHELGARD = Path.home() / "Projetos" / "Ecos_de_Aethelgard" / "src"

def validar_lote_luau() -> str:
    if not PROJ_AETHELGARD.exists():
        return f"⚠️ Pasta do projeto não encontrada em: {PROJ_AETHELGARD}"

    try:
        from scripts.validar_luau import validar_arquivo_luau
    except ImportError:
        return "❌ Não foi possível importar 'validar_arquivo_luau'. Verifique scripts/validar_luau.py"

    arquivos_lua = list(PROJ_AETHELGARD.rglob("*.lua"))
    if not arquivos_lua:
        return "ℹ️ Nenhum arquivo .lua encontrado na pasta src/."

    resultados = []
    erros = 0

    for arquivo in arquivos_lua:
        res = validar_arquivo_luau(str(arquivo))
        if isinstance(res, dict):
            if not res.get("ok", True):
                erros += 1
                resultados.append(f"❌ {arquivo.relative_to(PROJ_AETHELGARD)}: {res.get('erro', 'Falha desconhecida')}")
            else:
                resultados.append(f"✅ {arquivo.relative_to(PROJ_AETHELGARD)}")
        else:
            resultados.append(f"⚠️ {arquivo.relative_to(PROJ_AETHELGARD)}: Retorno inesperado")

    resumo = f"**Validação em Lote Concluída:**\n"
    resumo += f"- **Total de arquivos:** {len(arquivos_lua)}\n"
    resumo += f"- **Aprovados:** {len(arquivos_lua) - erros}\n"
    resumo += f"- **Com erros:** {erros}\n\n"
    
    if erros > 0:
        resumo += "**Detalhes dos Erros:**\n" + "\n".join([r for r in resultados if r.startswith("❌")])
    else:
        resumo += "🎉 Todos os arquivos passaram na validação!"

    return resumo

if __name__ == "__main__":
    print(validar_lote_luau())
