"""Plugin para verificar e corrigir dependências de projetos."""
from pathlib import Path
from core.dependency_checker import checker

REGISTRO = {
    "nome": "Fix Dependencies",
    "versao": "1.0",
    "descricao": "Verifica e auto-cria arquivos/pastas faltantes",
    "comandos": ["/fix_deps", "/verificar_deps", "/check_deps"],
    "autor": "Kael"
}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /fix_deps <caminho> [tipo]\nTipos: godot, python_package, roblox\nExemplo: /fix_deps ~/Projetos/meu_jogo godot"
    
    caminho = Path(args[0]).expanduser()
    tipo = args[1] if len(args) > 1 else "godot"
    
    if not caminho.exists():
        return f"❌ Diretório não existe: {caminho}"
    
    # Verifica primeiro
    verificacao = checker.verificar_projeto(caminho, tipo)
    
    if verificacao["valido"]:
        return f"✅ Projeto {tipo} está completo em {caminho}"
    
    # Auto-fix
    resultado = checker.auto_fix(caminho, tipo)
    
    if resultado["sucesso"]:
        criados = "\n".join([f"  • {c}" for c in resultado["criados"]])
        return f"✅ **Dependências corrigidas:**\n{criados}"
    else:
        return f"❌ Erro: {resultado.get('erro', 'Desconhecido')}"

if __name__ == "__main__":
    print(handler("/fix_deps", [str(Path.home() / "Projetos"), "godot"]))
