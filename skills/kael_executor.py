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
