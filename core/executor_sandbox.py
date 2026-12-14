"""Executor sandbox para código Python - seguro, com timeout e captura de erros."""
import subprocess
import sys
import tempfile
import os
from pathlib import Path

BLOQUEADOS = ("/system", "/proc", "/sys", "/dev", "/data/data/com.termux/files/usr/bin")

def _validar_caminhos(codigo: str) -> list:
    """Verifica se o código tenta acessar caminhos bloqueados."""
    erros = []
    for caminho in BLOQUEADOS:
        if caminho in codigo:
            erros.append(f"acesso bloqueado a {caminho}")
    return erros

def executar_codigo(codigo: str, timeout: int = 10, entrada: str = "") -> dict:
    """
    Executa código Python em sandbox segura.
    
    Args:
        codigo: Código Python a executar
        timeout: Tempo máximo em segundos
        entrada: Input para stdin (opcional)
    
    Returns:
        {"sucesso": bool, "output": str, "erro": str, "codigo_saida": int}
    """
    # Valida sintaxe primeiro
    try:
        compile(codigo, "<sandbox>", "exec")
    except SyntaxError as e:
        return {"sucesso": False, "output": "", "erro": f"SyntaxError: {e}", "codigo_saida": -1}
    
    # Valida caminhos bloqueados
    bloqueios = _validar_caminhos(codigo)
    if bloqueios:
        return {"sucesso": False, "output": "", "erro": "; ".join(bloqueios), "codigo_saida": -1}
    
    # Cria arquivo temporário
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.py', delete=False, dir=tempfile.gettempdir()
        ) as f:
            f.write(codigo)
            tmp = f.name
        
        # Executa com subprocess (sem shell=True)
        processo = subprocess.run(
            [sys.executable, tmp],
            input=entrada,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "PYTHONPATH": ""}
        )
        
        output = processo.stdout.strip()
        erro = processo.stderr.strip()
        
        return {
            "sucesso": processo.returncode == 0,
            "output": output,
            "erro": erro if processo.returncode != 0 else "",
            "codigo_saida": processo.returncode
        }
    
    except subprocess.TimeoutExpired:
        return {"sucesso": False, "output": "", "erro": f"Timeout após {timeout}s", "codigo_saida": -1}
    
    except Exception as e:
        return {"sucesso": False, "output": "", "erro": str(e), "codigo_saida": -1}
    
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
