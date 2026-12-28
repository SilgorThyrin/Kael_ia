"""Verifica atualizações do Kael com segurança (requer aprovação)."""
import subprocess
import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
UPDATE_LOG = DATA_DIR / "update_log.json"

def verificar_atualizacoes() -> dict:
    """Verifica se há commits novos no repositório."""
    try:
        # Busca mudanças remotas sem aplicar
        r = subprocess.run(
            ["git", "fetch", "--dry-run"],
            capture_output=True, text=True, timeout=30
        )
        
        # Compara HEAD com origin/main
        r2 = subprocess.run(
            ["git", "rev-list", "HEAD..origin/main", "--count"],
            capture_output=True, text=True, timeout=10
        )
        
        commits_ahead = int(r2.stdout.strip()) if r2.returncode == 0 else 0
        
        resultado = {
            "timestamp": datetime.now().isoformat(),
            "commits_ahead": commits_ahead,
            "atualizado": commits_ahead == 0,
            "mensagem": f"✅ Kael atualizado" if commits_ahead == 0 
                       else f"⚠️ {commits_ahead} atualização(ões) disponível(is)"
        }
        
        # Log
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if UPDATE_LOG.exists():
            logs = json.loads(UPDATE_LOG.read_text())
        else:
            logs = []
        logs.append(resultado)
        UPDATE_LOG.write_text(json.dumps(logs[-10:], indent=2))  # mantém últimos 10
        
        return resultado
    except Exception as e:
        return {
            "timestamp": datetime.now().isoformat(),
            "commits_ahead": -1,
            "atualizado": False,
            "mensagem": f"❌ Erro ao verificar: {e}"
        }

def aplicar_atualizacao() -> dict:
    """Aplica atualização (git pull). Requer aprovação explícita."""
    try:
        r = subprocess.run(
            ["git", "pull", "--ff-only"],
            capture_output=True, text=True, timeout=60
        )
        return {
            "sucesso": r.returncode == 0,
            "stdout": r.stdout,
            "stderr": r.stderr
        }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--apply":
        print("⚠️ Aplicando atualização...")
        print(json.dumps(aplicar_atualizacao(), indent=2))
    else:
        print(json.dumps(verificar_atualizacoes(), indent=2))
