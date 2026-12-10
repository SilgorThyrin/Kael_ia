import os, re
from pathlib import Path

def extrair_dependencias(caminho: str, conteudo: str) -> list:
    deps = []
    ext = Path(caminho).suffix.lower()
    diretorio = Path(caminho).parent
    
    if ext in ['.html', '.htm']:
        deps.extend(re.findall(r'href=["\']([^"\']+\.css)["\']', conteudo))
        deps.extend(re.findall(r'src=["\']([^"\']+\.js)["\']', conteudo))
    
    deps_unicos = []
    for dep in deps:
        if not dep.startswith('http'):
            caminho_resolvido = (diretorio / dep).resolve()
            if caminho_resolvido.exists() and str(caminho_resolvido) not in deps_unicos:
                deps_unicos.append(str(caminho_resolvido))
                if len(deps_unicos) >= 2:
                    break
    return deps_unicos

def ler_projeto(caminho: str) -> dict:
    try:
        caminho_real = os.path.expanduser(caminho)
        path_obj = Path(caminho_real)
        if not path_obj.exists():
            return {"sucesso": False, "mensagem": f"Arquivo não encontrado: {caminho_real}"}
        
        conteudo_principal = path_obj.read_text(encoding="utf-8")
        deps = extrair_dependencias(caminho_real, conteudo_principal)
        
        contexto_total = f"--- ARQUIVO PRINCIPAL: {path_obj.name} ---\n{conteudo_principal}\n"
        for dep in deps:
            try:
                dep_content = Path(dep).read_text(encoding="utf-8")
                if len(dep_content) > 1500:
                    dep_content = dep_content[:750] + "\n... [meio truncado] ...\n" + dep_content[-750:]
                contexto_total += f"\n--- ARQUIVO VINCULADO: {Path(dep).name} ---\n{dep_content}\n"
            except Exception:
                pass
                
        return {"sucesso": True, "conteudo": contexto_total, "caminho": caminho_real, "deps": deps}
    except Exception as e:
        return {"sucesso": False, "mensagem": f"Erro: {str(e)}", "caminho": caminho}

def gerar_prompt(reclamacao: str, conteudo: str, caminho: str, deps: list) -> str:
    nomes_deps = [Path(d).name for d in deps]
    return f"""Corrija o código com base nesta reclamação: "{reclamacao}"

CONTEXTO:
{conteudo}

REGRAS OBRIGATÓRIAS:
1. Se a reclamação for sobre estilo/visual e existir um arquivo CSS vinculado ({', '.join(nomes_deps) if nomes_deps else 'nenhum'}), você DEVE retornar APENAS o código corrigido desse arquivo CSS. NÃO modifique o HTML.
2. Sua resposta DEVE começar exatamente com: "ARQUIVO: nome_do_arquivo.ext" na primeira linha.
3. Na linha seguinte, coloque o código completo e corrigido dentro de um bloco de código.

EXEMPLO DE RESPOSTA CORRETA:
ARQUIVO: estilo.css
```css
.botao {{ background-color: green; padding: 25px; }}
```
"""

def ler_projeto_inteligente(caminho: str, max_arquivos: int = 5, max_chars_por_arquivo: int = 2000) -> dict:
    """Lê um projeto de forma inteligente: primeiro a árvore, depois apenas os arquivos mais relevantes."""
    from pathlib import Path

    projeto_path = Path(caminho).expanduser().resolve()
    if not projeto_path.exists():
        return {"sucesso": False, "mensagem": f"Caminho não encontrado: {caminho}"}

    arquivos = []
    for ext in ["*.gd", "*.py", "*.js", "*.lua", "*.html", "*.css", "*.json"]:
        arquivos.extend(projeto_path.rglob(ext))

    if not arquivos:
        return {"sucesso": False, "mensagem": "Nenhum arquivo de código encontrado"}

    prioridades = ["main", "player", "game", "controller", "manager", "core"]
    arquivos_priorizados = []
    for arq in arquivos:
        nome_lower = arq.stem.lower()
        if any(prio in nome_lower for prio in prioridades):
            arquivos_priorizados.append(arq)

    arquivos_selecionados = (arquivos_priorizados + arquivos)[:max_arquivos]

    conteudos = {}
    for arq in arquivos_selecionados:
        try:
            texto = arq.read_text(encoding="utf-8", errors="ignore")
            if len(texto) > max_chars_por_arquivo:
                texto = texto[:max_chars_por_arquivo] + "\n... [truncado]"
            conteudos[str(arq.relative_to(projeto_path))] = texto
        except Exception as e:
            conteudos[str(arq.relative_to(projeto_path))] = f"[Erro ao ler: {e}]"

    return {
        "sucesso": True,
        "caminho": str(projeto_path),
        "total_arquivos": len(arquivos),
        "arquivos_lidos": len(conteudos),
        "conteudos": conteudos
    }
