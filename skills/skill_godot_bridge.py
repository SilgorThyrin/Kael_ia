"""Bridge para testar projetos Godot automaticamente."""
import subprocess
import json
from pathlib import Path

GODOT_BIN = "godot"  # ou caminho completo

def verificar_godot() -> dict:
    """Verifica se Godot está instalado."""
    try:
        r = subprocess.run([GODOT_BIN, "--version"], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            return {"instalado": True, "versao": r.stdout.strip()}
        return {"instalado": False, "erro": "Godot não encontrado"}
    except FileNotFoundError:
        return {"instalado": False, "erro": "Godot não instalado"}
    except Exception as e:
        return {"instalado": False, "erro": str(e)}

def listar_projetos() -> list[dict]:
    """Lista projetos Godot em ~/Projetos."""
    projetos = []
    base = Path.home() / "Projetos"
    if not base.exists():
        return projetos
    
    for project_file in base.rglob("project.godot"):
        projeto = {
            "nome": project_file.parent.name,
            "caminho": str(project_file.parent),
            "tamanho": sum(f.stat().st_size for f in project_file.parent.rglob("*") if f.is_file())
        }
        projetos.append(projeto)
    
    return projetos

def executar_testes(projeto_caminho: str) -> dict:
    """Executa testes do projeto Godot (headless)."""
    try:
        r = subprocess.run(
            [GODOT_BIN, "--path", projeto_caminho, "--headless", "--quit"],
            capture_output=True, text=True, timeout=30
        )
        return {
            "sucesso": r.returncode == 0,
            "stdout": r.stdout[:500],
            "stderr": r.stderr[:500]
        }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def validar_project_godot(projeto_caminho: str) -> dict:
    """Valida arquivo project.godot."""
    project_file = Path(projeto_caminho) / "project.godot"
    if not project_file.exists():
        return {"valido": False, "erro": "project.godot não encontrado"}
    
    try:
        content = project_file.read_text()
        # Validações básicas
        erros = []
        if "config_version" not in content:
            erros.append("config_version faltando")
        if "[application]" not in content:
            erros.append("Seção [application] faltando")
        
        return {
            "valido": len(erros) == 0,
            "erros": erros,
            "linhas": len(content.split("\n"))
        }
    except Exception as e:
        return {"valido": False, "erro": str(e)}

if __name__ == "__main__":
    print("=== Godot Bridge ===")
    print("Godot:", verificar_godot())
    print("\nProjetos:")
    for p in listar_projetos():
        print(f"  • {p['nome']} ({p['tamanho']//1024}KB)")
