"""Executor seguro do Kael: sandbox + allowlist + rollback."""
import subprocess
import os
import json
from pathlib import Path
from core.dependency_checker import checker

# Sandbox: só permite escrever nestes diretórios
SANDBOX_DIRS = [
    Path.home() / "Kael_ia",
    Path.home() / "Projetos"
]

# Allowlist: só permite estes comandos
ALLOWED_COMMANDS = {
    "python3", "pip", "cat", "ls", "mkdir", "cp", "mv", "touch",
    "git", "grep", "find", "wc", "head", "tail", "echo"
}

def verificar_sandbox(caminho: str) -> bool:
    """Verifica se o caminho está dentro do sandbox permitido."""
    path = Path(caminho).resolve()
    return any(str(path).startswith(str(sandbox)) for sandbox in SANDBOX_DIRS)

def escrever_arquivo(caminho: str, conteudo: str) -> dict:
    """Escreve arquivo com rollback automático se falhar."""
    if not verificar_sandbox(caminho):
        return {"success": False, "error": f"Fora do sandbox: {caminho}"}
    
    path = Path(caminho)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Backup se arquivo já existe
    backup_path = None
    if path.exists():
        backup_path = path.with_suffix(path.suffix + ".bak")
        backup_path.write_text(path.read_text(), encoding='utf-8')
    
    try:
        path.write_text(conteudo, encoding='utf-8')
        
        # Valida sintaxe se for .py
        if path.suffix == '.py':
            result = subprocess.run(
                ["python3", "-m", "py_compile", str(path)],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                # Rollback automático
                if backup_path and backup_path.exists():
                    path.write_text(backup_path.read_text(), encoding='utf-8')
                return {"success": False, "error": f"Erro de sintaxe: {result.stderr}"}
        
        return {"success": True, "message": f"Arquivo criado: {path}"}
    except Exception as e:
        # Rollback em caso de erro
        if backup_path and backup_path.exists():
            path.write_text(backup_path.read_text(), encoding='utf-8')
        return {"success": False, "error": str(e)}

def executar_python(caminho: str) -> dict:
    """Executa script Python com timeout."""
    if not verificar_sandbox(caminho):
        return {"success": False, "error": f"Fora do sandbox: {caminho}"}
    
    try:
        result = subprocess.run(
            ["python3", caminho],
            capture_output=True, text=True, timeout=30
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Timeout (30s)"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def executar_comando(cmd: str, args: list) -> dict:
    """Executa comando do sistema (com allowlist)."""
    cmd_base = cmd.split()[0] if cmd else ""
    if cmd_base not in ALLOWED_COMMANDS:
        return {"success": False, "error": f"Comando não permitido: {cmd_base}"}
    
    try:
        result = subprocess.run(
            [cmd] + args,
            capture_output=True, text=True, timeout=30
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Timeout (30s)"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def auto_fix_projeto(caminho: Path, tipo: str = "godot") -> dict:
    """Auto-cria arquivos/pastas faltantes antes de executar."""
    try:
        resultado = checker.auto_fix(caminho, tipo)
        if resultado["criados"]:
            print(f"🔧 Auto-fix: {', '.join(resultado['criados'])}")
        return resultado
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}


def _exp(v):
    import os
    return os.path.expanduser(v) if isinstance(v, str) else v


def executar_acao(acao: str, args: dict) -> dict:
    """Dispatcher: mapeia ação do LLM para função real, expandindo ~."""
    import inspect, os
    args = args or {}

    if acao == "listar_diretorio":
        try:
            return {"sucesso": True, "itens": sorted(os.listdir(_exp(args.get("caminho", "."))))}
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}

    if acao == "ler_arquivo":
        try:
            with open(_exp(args.get("caminho", "")), encoding="utf-8") as f:
                return {"sucesso": True, "conteudo": f.read()}
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}

    mapa = {"escrever_arquivo": escrever_arquivo,
            "executar_python": executar_python,
            "executar_comando": executar_comando}
    fn = mapa.get(acao)
    if fn is None:
        return {"sucesso": False, "erro": f"ação desconhecida: {acao}"}

    try:
        sig = inspect.signature(fn)
        kwargs = {}
        for n in sig.parameters:
            if n in args:
                kwargs[n] = _exp(args[n]) if n in ("caminho", "path", "arquivo") else args[n]
        if kwargs:
            r = fn(**kwargs)
        else:
            vals = []
            for n in sig.parameters:
                if n in ("caminho", "path", "arquivo"):
                    vals.append(_exp(args.get("caminho") or args.get("path") or args.get("arquivo")))
                elif n in ("conteudo", "content", "texto"):
                    vals.append(args.get("conteudo") or args.get("content") or args.get("texto"))
                elif n in ("cmd", "comando"):
                    vals.append(args.get("cmd") or args.get("comando"))
                elif n in ("args", "argumentos"):
                    vals.append(args.get("args") or [])
            r = fn(*vals) if len(vals) == len(list(sig.parameters)) else fn()
        return r if isinstance(r, dict) else {"sucesso": True, "saida": str(r)}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
