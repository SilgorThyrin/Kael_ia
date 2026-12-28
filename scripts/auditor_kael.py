import ast
import os
import py_compile

BASE_KAEL = os.path.expanduser("~/Kael_ia")
IGNORAR_DIRS = {".git", "__pycache__", "venv", ".venv", "node_modules", "sandbox_testes"}


def auditar_codigo_kael(base_dir: str = BASE_KAEL) -> dict:
    arquivos_py = []
    erros_sintaxe = []
    bare_excepts = []
    subprocess_sem_timeout = []
    arquivos_grandes = []
    lixo_raiz = []

    for nome in sorted(os.listdir(base_dir)):
        p = os.path.join(base_dir, nome)
        if os.path.isfile(p) and "." not in nome and nome not in ("Dockerfile", "Makefile", "LICENSE", "Modelfile"):
            lixo_raiz.append(nome)

    for raiz, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in dirs if d not in IGNORAR_DIRS and not d.startswith(".")]
        for f in sorted(files):
            if not f.endswith(".py"):
                continue
            caminho = os.path.join(raiz, f)
            rel = os.path.relpath(caminho, base_dir)
            arquivos_py.append(rel)

            try:
                py_compile.compile(caminho, doraise=True)
            except py_compile.PyCompileError as exc:
                erros_sintaxe.append(f"`{rel}`: {exc.msg}")
                continue

            try:
                with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
                    src = fp.read()
                linhas = src.count("\n") + 1
                if linhas >= 800:
                    arquivos_grandes.append(f"`{rel}` ({linhas} linhas)")

                tree = ast.parse(src, filename=rel)
                for node in ast.walk(tree):
                    if isinstance(node, ast.ExceptHandler) and node.type is None:
                        bare_excepts.append(f"`{rel}:{node.lineno}`")
                    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                        if (
                            isinstance(node.func.value, ast.Name)
                            and node.func.value.id == "subprocess"
                            and node.func.attr in ("run", "check_output", "check_call", "call")
                        ):
                            tem_timeout = any(kw.arg == "timeout" for kw in node.keywords)
                            chamada_txt = ast.unparse(node) if hasattr(ast, "unparse") else ""
                            eh_interativo_ou_util = (
                                rel in ("limpar.py", "testar_tempos.py")
                                or "conversar.py" in chamada_txt
                            )
                            if not tem_timeout and not eh_interativo_ou_util:
                                subprocess_sem_timeout.append(f"`{rel}:{node.lineno}` ({node.func.attr})")
            except Exception as exc:
                erros_sintaxe.append(f"`{rel}`: {exc}")

    return {
        "total_py": len(arquivos_py),
        "erros_sintaxe": erros_sintaxe,
        "bare_excepts": bare_excepts,
        "subprocess_sem_timeout": subprocess_sem_timeout,
        "arquivos_grandes": arquivos_grandes,
        "lixo_raiz": lixo_raiz,
    }


def formatar_relatorio_auditoria(base_dir: str = BASE_KAEL) -> str:
    res = auditar_codigo_kael(base_dir)
    linhas = [f"**Varredura estática em `~/Kael_ia` ({res['total_py']} arquivos `.py` analisados):**"]

    if res["erros_sintaxe"]:
        linhas.append("- **Erros de sintaxe (crítico):** " + ", ".join(res["erros_sintaxe"][:8]))
    else:
        linhas.append("- **Sintaxe (`py_compile`):** 0 erros encontrados.")

    if res["subprocess_sem_timeout"]:
        linhas.append(
            f"- **Chamadas `subprocess` sem `timeout` ({len(res['subprocess_sem_timeout'])}):** "
            + ", ".join(res["subprocess_sem_timeout"][:8])
        )
    else:
        linhas.append("- **Timeouts em subprocessos:** todos protegidos.")

    if res["bare_excepts"]:
        linhas.append(
            f"- **`except:` genérico sem tipo ({len(res['bare_excepts'])}):** "
            + ", ".join(res["bare_excepts"][:10])
        )

    if res["arquivos_grandes"]:
        linhas.append("- **Arquivos monolíticos (+800 linhas):** " + ", ".join(res["arquivos_grandes"][:6]))

    if res["lixo_raiz"]:
        linhas.append("- **Arquivos soltos sem extensão na raiz:** " + ", ".join(f"`{x}`" for x in res["lixo_raiz"][:8]))

    linhas.append("\nDiga qual arquivo ou ponto acima você quer refatorar primeiro (ex.: *\"remover lixo da raiz\"* ou *\"modularizar api_server.py\"*).")
    return "\n".join(linhas)
