"""Plugin de geração automática de documentação."""
import re
from pathlib import Path

REGISTRO = {
    "nome": "Documentação",
    "versao": "1.0",
    "descricao": "Gera documentação de código Python/GDScript",
    "comandos": ["/docs", "/documentar", "/gerar_docs"],
    "autor": "Kael"
}

def gerar_docs_python(caminho: Path) -> str:
    """Gera documentação de arquivo Python."""
    if not caminho.exists():
        return f"❌ Arquivo não encontrado: {caminho}"
    
    if caminho.suffix != ".py":
        return "❌ Apenas arquivos Python são suportados"
    
    codigo = caminho.read_text()
    linhas = codigo.split("\n")
    
    doc = f"# 📄 Documentação: {caminho.name}\n\n"
    doc += f"**Arquivo:** `{caminho}`\n"
    doc += f"**Linhas:** {len(linhas)}\n\n"
    
    # Extrai docstring do módulo
    if linhas and '"""' in linhas[0]:
        docstring = []
        for linha in linhas[1:]:
            if '"""' in linha:
                break
            docstring.append(linha)
        if docstring:
            doc += "## 📝 Descrição\n\n"
            doc += "\n".join(docstring) + "\n\n"
    
    # Extrai funções
    funcs = re.findall(r'def (\w+)\(([^)]*)\):', codigo)
    if funcs:
        doc += "## 🔧 Funções\n\n"
        for nome, params in funcs:
            doc += f"### `{nome}({params})`\n\n"
            # Tenta extrair docstring da função
            padrao = rf'def {nome}\(.*?\):\s*"""(.*?)"""'
            match = re.search(padrao, codigo, re.DOTALL)
            if match:
                doc += f"{match.group(1).strip()}\n\n"
    
    # Extrai classes
    classes = re.findall(r'class (\w+)(?:\(.*?\))?:', codigo)
    if classes:
        doc += "## 🏗️ Classes\n\n"
        for nome in classes:
            doc += f"### `{nome}`\n\n"
    
    return doc

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /docs <caminho_do_arquivo>\nExemplo: /docs core/api_caller.py"
    
    caminho = Path(args[0])
    if not caminho.is_absolute():
        caminho = Path.home() / "Kael_ia" / caminho
    
    if caminho.suffix == ".py":
        docs = gerar_docs_python(caminho)
        return docs
    else:
        return "❌ Apenas arquivos Python (.py) são suportados"

if __name__ == "__main__":
    print(handler("/docs", ["core/api_caller.py"]))
