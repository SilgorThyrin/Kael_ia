"""Plugin Git Helper - comandos Git seguros para o Kael."""
import subprocess
from pathlib import Path

REGISTRO = {
    "nome": "Git Helper",
    "versao": "1.0",
    "descricao": "Comandos Git seguros (status, log, add, commit, push)",
    "comandos": ["/git", "/gitstatus", "/gitlog", "/gitpush"],
    "autor": "Kael"
}

# Allowlist de comandos Git seguros
GIT_ALLOWLIST = [
    "status", "log", "diff", "show", "branch", "tag",
    "remote", "fetch", "pull", "push", "add", "commit",
    "stash", "checkout", "merge", "rebase"
]

def _executar_git(args: list) -> dict:
    """Executa comando Git com validação."""
    if not args or args[0] not in GIT_ALLOWLIST:
        return {"sucesso": False, "erro": f"Comando não permitido. Use: {', '.join(GIT_ALLOWLIST)}"}
    
    try:
        r = subprocess.run(
            ["git"] + args,
            capture_output=True, text=True, timeout=30,
            cwd=str(Path.home() / "Kael_ia")
        )
        return {
            "sucesso": r.returncode == 0,
            "saida": r.stdout.strip()[:500],
            "erro": r.stderr.strip()[:200]
        }
    except subprocess.TimeoutExpired:
        return {"sucesso": False, "erro": "Timeout (30s)"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /git <comando> [args]\nExemplos:\n- /git status\n- /git log --oneline -5\n- /git add .\n- /git commit -m 'msg'\n- /git push"
    
    resultado = _executar_git(args)
    
    if resultado["sucesso"]:
        if resultado["saida"]:
            return f"✅ **Git {args[0]}:**\n```\n{resultado['saida']}\n```"
        return f"✅ **Git {args[0]}** executado com sucesso"
    else:
        return f"❌ **Erro Git:** {resultado['erro']}"

if __name__ == "__main__":
    print(handler("/git", ["status"]))
