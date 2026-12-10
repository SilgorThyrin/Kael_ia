"""Interpretador de código do Kael: executa Python isolado com timeout."""
import subprocess, sys, tempfile, json
from pathlib import Path

def executar_codigo(codigo: str, timeout: int = 10) -> dict:
    """Executa um trecho de Python em diretório temporário isolado."""
    try:
        with tempfile.TemporaryDirectory() as td:
            arq = Path(td) / "kael_exec.py"
            arq.write_text(codigo, encoding="utf-8")
            r = subprocess.run([sys.executable, str(arq)], cwd=td,
                               capture_output=True, text=True, timeout=timeout)
            return {"sucesso": r.returncode == 0, "stdout": r.stdout,
                    "stderr": r.stderr.strip(), "retorno": r.returncode}
    except subprocess.TimeoutExpired:
        return {"sucesso": False, "stdout": "", "stderr": f"timeout após {timeout}s", "retorno": -1}
    except Exception as e:
        return {"sucesso": False, "stdout": "", "stderr": str(e), "retorno": -1}

def testar_funcao(codigo: str, nome: str, *args, timeout: int = 10) -> dict:
    """Executa o código e chama `nome(*args)`, devolvendo o valor retornado."""
    chamada = ", ".join(repr(a) for a in args)
    harness = codigo + "\n\nimport json as _j\n"
    harness += f"_r = {nome}({chamada})\n"
    harness += "print('KRESULT:' + _j.dumps(_r, default=str))\n"
    r = executar_codigo(harness, timeout)
    valor = None
    for linha in r.get("stdout", "").splitlines():
        if linha.startswith("KRESULT:"):
            try:
                valor = json.loads(linha[8:])
            except Exception:
                valor = linha[8:]
    return {"sucesso": r["sucesso"], "valor": valor, "stdout": r["stdout"], "stderr": r["stderr"]}

def executar_arquivo(caminho: str, timeout: int = 10) -> dict:
    """Executa um arquivo .py existente."""
    try:
        return executar_codigo(Path(caminho).expanduser().read_text(encoding="utf-8"), timeout)
    except Exception as e:
        return {"sucesso": False, "stdout": "", "stderr": str(e), "retorno": -1}
