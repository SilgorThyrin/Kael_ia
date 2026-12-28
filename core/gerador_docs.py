"""Documentação Automática: docstrings, README, diagramas Mermaid."""
import ast
import re
from pathlib import Path
from typing import List, Dict


# --- DOCSTRINGS (PEP 257) ---

def gerar_docstring_funcao(codigo: str, nome_funcao: str = None, llm=None) -> str:
    """
    Gera docstring PEP 257 para uma função.
    
    Args:
        codigo: código Python da função
        nome_funcao: nome da função (opcional, auto-detecta se None)
        llm: função de geração (default: fallback_manager)
    
    Returns:
        Código com docstring adicionada
    """
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    prompt = f"""Gere uma docstring PEP 257 para a função Python abaixo.

Código:
```python
{codigo}
```

Requisitos:
- Formato Google-style (Args, Returns, Raises)
- Descreva o propósito em 1 linha
- Liste todos os parâmetros com tipos
- Descreva o retorno
- Liste exceções levantadas
- Responda APENAS com a docstring (entre aspas triplas), sem o código da função

Exemplo:
\"\"\"
Soma dois números.

Args:
    a (int): Primeiro número
    b (int): Segundo número

Returns:
    int: Soma de a e b

Raises:
    TypeError: Se a ou b não forem inteiros
\"\"\"
"""
    
    try:
        docstring = llm(prompt)
        docstring = re.sub(r'^"""', '', docstring.strip())
        docstring = re.sub(r'"""$', '', docstring.strip())
        
        # Inserir docstring no código
        linhas = codigo.split('\n')
        if linhas and linhas[0].startswith('def '):
            indent = '    '
            doc_lines = [f'{indent}"""{linha}' if linha else f'{indent}"""' 
                        for linha in docstring.split('\n')]
            doc_lines[-1] += '"""'
            linhas = linhas[:1] + doc_lines + linhas[1:]
            return '\n'.join(linhas)
        return codigo
    except Exception:
        return codigo


# --- README.md ---

def gerar_readme(diretorio: str, llm=None) -> str:
    """
    Gera README.md para um projeto Python.
    
    Args:
        diretorio: caminho do projeto
        llm: função de geração
    
    Returns:
        String com conteúdo do README.md
    """
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    # Listar arquivos Python
    dirp = Path(diretorio)
    arquivos_py = [str(f.relative_to(dirp)) for f in dirp.rglob('*.py') 
                   if not any(p.startswith('.') for p in f.parts)]
    
    lista_arquivos = '\n'.join(f'- {arq}' for arq in arquivos_py[:20])
    
    prompt = f"""Gere um README.md para o projeto Python abaixo.

Arquivos:
{lista_arquivos}

Seção obrigatórias:
1. Título e descrição (1 parágrafo)
2. Instalação (pip install)
3. Uso (exemplo de código)
4. Estrutura do projeto (lista de arquivos)
5. Contribuição
6. Licença (MIT)

Responda APENAS com o conteúdo do README.md em Markdown, sem texto extra.
"""
    
    try:
        return llm(prompt)
    except Exception:
        return "# Projeto Python\n\nDescrição não disponível."


# --- DIAGRAMAS MERMAID ---

def gerar_diagrama_mermaid(codigo: str, tipo: str = "fluxo") -> str:
    """
    Gera diagrama Mermaid a partir de código Python.
    
    Args:
        codigo: código Python
        tipo: 'fluxo' (flowchart) ou 'classes' (classDiagram)
    
    Returns:
        String com código Mermaid
    """
    try:
        tree = ast.parse(codigo)
    except SyntaxError:
        return "%% Código inválido"
    
    if tipo == "classes":
        return _gerar_class_diagram(tree)
    else:
        return _gerar_flowchart(tree)


def _gerar_class_diagram(tree: ast.AST) -> str:
    """Gera classDiagram do Mermaid."""
    linhas = ["classDiagram"]
    
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            metodos = [m.name for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            linhas.append(f"    class {node.name} {{")
            for m in metodos:
                linhas.append(f"        +{m}()")
            linhas.append("    }")
    
    return '\n'.join(linhas)


def _gerar_flowchart(tree: ast.AST) -> str:
    """Gera flowchart do Mermaid."""
    linhas = ["flowchart TD"]
    
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            linhas.append(f"    {node.name}[\"{node.name}()\"]")
    
    return '\n'.join(linhas)


# --- INTEGRAÇÃO ---

def documentar_projeto(diretorio: str, llm=None) -> Dict:
    """
    Gera documentação completa do projeto.
    
    Returns:
        {sucesso, readme, diagramas, docstrings_geradas}
    """
    try:
        readme = gerar_readme(diretorio, llm=llm)
        
        # Gerar diagrama dos arquivos Python principais
        dirp = Path(diretorio)
        arquivos = list(dirp.rglob('*.py'))[:5]
        diagramas = []
        for arq in arquivos:
            codigo = arq.read_text(encoding='utf-8')
            diag = gerar_diagrama_mermaid(codigo, tipo='fluxo')
            diagramas.append({"arquivo": str(arq.relative_to(dirp)), "mermaid": diag})
        
        return {
            "sucesso": True,
            "readme": readme,
            "diagramas": diagramas,
            "docstrings_geradas": len(arquivos)
        }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
