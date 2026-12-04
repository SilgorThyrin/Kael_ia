"""Hook pré-commit: Valida código Python e Luau antes de permitir commits."""
from __future__ import annotations
import subprocess
import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def validar_arquivos_python() -> list:
    """Roda py_compile em todos os .py modificados."""
    erros = []
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            capture_output=True, text=True, cwd=BASE_DIR
        )
        arquivos = [f for f in result.stdout.strip().split('\n') if f.endswith('.py')]
        
        for arq in arquivos:
            caminho = BASE_DIR / arq
            if not caminho.exists():
                continue
            try:
                subprocess.run(
                    [sys.executable, "-m", "py_compile", str(caminho)],
                    check=True, capture_output=True, timeout=10
                )
            except subprocess.CalledProcessError as e:
                erros.append(f"❌ {arq}: {e.stderr.decode().strip()}")
    except Exception as e:
        erros.append(f"Erro no hook: {e}")
    
    return erros

def validar_scripts_luau() -> list:
    """Roda o validador de Luau em lote se existir."""
    validador = BASE_DIR / "scripts" / "validar_lote_luau.py"
    if not validador.exists():
        return []
    
    try:
        result = subprocess.run(
            [sys.executable, str(validador)],
            capture_output=True, text=True, timeout=30
        )
        if "Com erros: 0" not in result.stdout and "Com erros:" in result.stdout:
            return [f"⚠️ Validação Luau:\n{result.stdout}"]
    except Exception as e:
        return [f"Erro no validador Luau: {e}"]
    
    return []

def main() -> int:
    print("🔒 Hook pré-commit: Validando código...")
    
    erros_py = validar_arquivos_python()
    erros_lua = validar_scripts_luau()
    
    todos_erros = erros_py + erros_lua
    
    if todos_erros:
        print("\n❌ COMMIT BLOQUEADO - Erros encontrados:\n")
        for erro in todos_erros:
            print(f"  {erro}\n")
        print("Corrija os erros e tente novamente.")
        return 1
    
    print("✅ Validação passou. Commit permitido.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
