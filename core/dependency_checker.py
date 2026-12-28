"""Verifica e auto-cria arquivos/pastas faltantes para projetos."""
import json
from pathlib import Path
from typing import Dict, List, Tuple

class DependencyChecker:
    """Verifica dependências de projetos e auto-cria arquivos faltantes."""
    
    def __init__(self):
        self.structures = {
            "godot": {
                "required": ["project.godot"],
                "optional": ["default_env.tres", "icon.svg"],
                "dirs": []
            },
            "python_package": {
                "required": ["__init__.py", "setup.py"],
                "optional": ["README.md", "requirements.txt"],
                "dirs": ["tests", "docs"]
            },
            "roblox": {
                "required": [],
                "optional": ["default.project.json"],
                "dirs": ["src", "src/client", "src/server"]
            }
        }
    
    def verificar_projeto(self, caminho: Path, tipo: str = "godot") -> Dict:
        """Verifica se o projeto tem estrutura completa."""
        if not caminho.exists():
            return {
                "valido": False,
                "erro": f"Diretório não existe: {caminho}",
                "faltando": [],
                "criados": []
            }
        
        estrutura = self.structures.get(tipo, {})
        faltando = []
        
        # Verifica arquivos obrigatórios
        for arquivo in estrutura.get("required", []):
            if not (caminho / arquivo).exists():
                faltando.append(arquivo)
        
        # Verifica diretórios
        for diretorio in estrutura.get("dirs", []):
            if not (caminho / diretorio).exists():
                faltando.append(f"{diretorio}/")
        
        return {
            "valido": len(faltando) == 0,
            "faltando": faltando,
            "caminho": str(caminho),
            "tipo": tipo
        }
    
    def auto_fix(self, caminho: Path, tipo: str = "godot") -> Dict:
        """Auto-cria arquivos/pastas faltantes."""
        verificacao = self.verificar_projeto(caminho, tipo)
        
        if verificacao["valido"]:
            return {"sucesso": True, "mensagem": "✅ Projeto já está completo", "criados": []}
        
        criados = []
        estrutura = self.structures.get(tipo, {})
        
        # Cria arquivos obrigatórios faltantes
        for arquivo in verificacao["faltando"]:
            if arquivo.endswith("/"):
                # É diretório
                dir_path = caminho / arquivo
                dir_path.mkdir(parents=True, exist_ok=True)
                criados.append(f"📁 {arquivo}")
            else:
                # É arquivo
                file_path = caminho / arquivo
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Cria conteúdo mínimo baseado no tipo
                conteudo = self._gerar_conteudo_minimo(arquivo, tipo)
                file_path.write_text(conteudo)
                criados.append(f"📄 {arquivo}")
        
        return {
            "sucesso": True,
            "mensagem": f"✅ {len(criados)} arquivos/pastas criados",
            "criados": criados,
            "caminho": str(caminho)
        }
    
    def _gerar_conteudo_minimo(self, arquivo: str, tipo: str) -> str:
        """Gera conteúdo mínimo para arquivos de projeto."""
        if arquivo == "project.godot":
            return """; Engine configuration file.
; It's best edited using the editor UI and not directly,
; since the parameters that go here are not all obvious.
;
; Format:
;   [section] ; section goes between []
;   param=value ; assign values to parameters

config_version=5

[application]

config/name="Meu Jogo"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.2", "GL Compatibility")
config/icon="res://icon.svg"
"""
        elif arquivo == "__init__.py":
            return '"""Pacote Python."""\n'
        elif arquivo == "setup.py":
            return '''from setuptools import setup, find_packages

setup(
    name="meu_pacote",
    version="0.1.0",
    packages=find_packages(),
)
'''
        elif arquivo == "README.md":
            return "# Meu Projeto\n\nDescrição do projeto.\n"
        elif arquivo == "requirements.txt":
            return "# Dependências do projeto\n"
        elif arquivo == "default.project.json":
            return json.dumps({
                "name": "meu_jogo_roblox",
                "tree": {
                    "$className": "DataModel",
                    "ReplicatedStorage": {
                        "$className": "ReplicatedStorage"
                    },
                    "ServerScriptService": {
                        "$className": "ServerScriptService"
                    }
                }
            }, indent=2)
        else:
            return f"# {arquivo}\n# Auto-criado pelo Kael\n"

# Instância global
checker = DependencyChecker()

if __name__ == "__main__":
    # Teste
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        projeto = Path(tmpdir) / "teste_godot"
        projeto.mkdir()
        
        print("=== Verificação (deve falhar) ===")
        resultado = checker.verificar_projeto(projeto, "godot")
        print(f"Válido: {resultado['valido']}")
        print(f"Faltando: {resultado['faltando']}")
        
        print("\n=== Auto-fix ===")
        resultado = checker.auto_fix(projeto, "godot")
        print(f"Mensagem: {resultado['mensagem']}")
        print(f"Criados: {resultado['criados']}")
        
        print("\n=== Verificação após fix (deve passar) ===")
        resultado = checker.verificar_projeto(projeto, "godot")
        print(f"Válido: {resultado['valido']}")
