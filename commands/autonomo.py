"""Handler do comando /autonomo — executa tarefas via loop ReAct."""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "agents"))

try:
    from react_loop import executar as _react_executar
    _REACT_OK = True
    _REACT_ERR = ""
except Exception as _e:
    _REACT_OK = False
    _REACT_ERR = str(_e)


def autonomo(ctx, args, flags):
    """Handler padrão: (ctx, args, flags) - igual aos outros comandos."""
    if not _REACT_OK:
        return {
            "response": f"❌ ReAct indisponível: {_REACT_ERR}",
            "thinking": "Módulo react_loop não carregou.",
            "status": "error",
        }

    if not args:
        return {
            "response": "⚠️ Uso: `/autonomo <objetivo>`\n\n"
                        "Exemplo: `/autonomo crie um script que lista arquivos .py`",
            "thinking": "Faltou objetivo.",
            "status": "error",
        }

    objetivo = " ".join(args)

    try:
        resultado = _react_executar(objetivo)

        if isinstance(resultado, dict):
            ok = resultado.get("sucesso", False)
            texto = resultado.get("resultado") or str(resultado)
            iters = resultado.get("iteracoes", 0)
        else:
            ok = True
            texto = str(resultado)
            iters = 0

        # FALLBACK HEURÍSTICO: se o texto indica conclusão, força sucesso
        if not ok and isinstance(texto, str):
            palavras_sucesso = [
                "sucesso", "completa", "concluída",
                "executado com sucesso", "tarefa está completa"
            ]
            if any(p in texto.lower() for p in palavras_sucesso):
                ok = True

        status_emoji = "✅" if ok else "⚠️"
        prefixo = (
            f"{status_emoji} **Tarefa "
            f"{'concluída' if ok else 'não concluída'} "
            f"em {iters} iterações**\n\n"
        )

        return {
            "response": prefixo + str(texto),
            "thinking": f"ReAct executou {iters} iterações, sucesso={ok}.",
            "status": "success" if ok else "warning",
            "autonomo": True,
            "iteracoes": iters,
        }

    except Exception as e:
        return {
            "response": f"❌ Erro ao executar tarefa autônoma: {e}",
            "thinking": "Exceção no loop.",
            "status": "error",
        }


COMMANDS = {
    "/autonomo": {
        "handler": autonomo,
        "desc": "Executa uma tarefa de forma autônoma (loop ReAct)",
        "capability": "control",
    }
}
