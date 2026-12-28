"""Executor legado de ações — delega ao catálogo unificado agent/tools.py.

Mantém a API antiga (escrever_arquivo, ler_arquivo, executar_acao) para
compatibilidade, mas toda execução agora passa pelo tool_guard, pelas raízes
permitidas e pela allowlist de comandos (execução sem shell).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.tools import ToolCatalog

_catalog = ToolCatalog()

_ALIASES = {
    "escrever_arquivo": "escrever_arquivo", "salvar_arquivo": "escrever_arquivo",
    "write_file": "escrever_arquivo",
    "ler_arquivo": "ler_arquivo", "read_file": "ler_arquivo",
    "listar_diretorio": "listar_diretorio", "list_files": "listar_diretorio",
    "executar_comando": "executar_comando", "run_command": "executar_comando",
    "shell": "executar_comando",
    "executar_python": "executar_python",
    "pesquisar": "pesquisar", "search": "pesquisar", "pesquisa": "pesquisar",
}


def escrever_arquivo(caminho: str, conteudo: str) -> dict:
    return _catalog.executar("escrever_arquivo", {"caminho": caminho, "conteudo": conteudo})


def ler_arquivo(caminho: str) -> dict:
    return _catalog.executar("ler_arquivo", {"caminho": caminho, "limite_chars": 2000})


def executar_acao(acao: str, args: dict) -> dict:
    """Roteador de ações legado → catálogo unificado com guardrails."""
    nome = _ALIASES.get(str(acao or "").lower().strip())
    if nome is None:
        return {"sucesso": False,
                "erro": f"Ação '{acao}' não reconhecida. Use: {sorted(set(_ALIASES.values()))}"}
    args = dict(args or {})
    if nome == "executar_comando" and "comando" not in args:
        args["comando"] = args.pop("cmd", "")
    return _catalog.executar(nome, args)
