"""Comando /autonomo: executa um objetivo SOZINHO via loop ReAct + executor seguro."""

TOOL_NAME = "autonomo"


def autonomo(ctx, args, flags):
    """Executa objetivo autonomamente (ReAct + sandbox + allowlist + auditoria)."""
    if not args:
        return {"response": "⚠️ Uso: `/autonomo <objetivo>`", "thinking": "Faltou objetivo.", "status": "error"}
    objetivo = " ".join(args)
    try:
        import sys
        from pathlib import Path
        BASE = Path(__file__).resolve().parent.parent
        sys.path.insert(0, str(BASE / "agents"))
        from react_loop import executar
        resultado = executar(objetivo)
        return {
            "response": f"🤖 **Kael Autônomo concluiu:**\n{resultado}",
            "thinking": "Loop ReAct executado com executor seguro.",
            "status": "success",
        }
    except Exception as e:
        return {"response": f"⚠️ /autonomo falhou: {e}", "thinking": "Erro no loop.", "status": "error"}


COMMANDS = {
    "/autonomo": {"handler": autonomo, "desc": "Executa objetivo sozinho via ReAct + executor seguro", "capability": "control"},
}
