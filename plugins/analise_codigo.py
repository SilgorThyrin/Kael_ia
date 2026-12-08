"""Plugin de análise e sugestões para código."""

import ast
import os
from pathlib import Path

def analisar_complexidade(caminho: str) -> dict:
    """Analisa a complexidade ciclomática do código."""
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            codigo = f.read()
        
        tree = ast.parse(codigo)
        
        complexidade = 1  # Base
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For)):
                complexidade += 1
            elif isinstance(node, ast.BoolOp):
                complexidade += len(node.values) - 1
        
        return {
            "arquivo": os.path.basename(caminho),
            "complexidade": complexidade,
            "avaliacao": "baixa" if complexidade < 5 else "media" if complexidade < 10 else "alta"
        }
    except Exception as e:
        return {"erro": str(e)}

def analisar_tamanho(caminho: str) -> dict:
    """Analisa tamanho e métricas do arquivo."""
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            linhas = f.readlines()
        
        total_linhas = len(linhas)
        linhas_codigo = len([l for l in linhas if l.strip() and not l.strip().startswith('#')])
        linhas_comentario = len([l for l in linhas if l.strip().startswith('#')])
        linhas_vazias = len([l for l in linhas if not l.strip()])
        
        return {
            "arquivo": os.path.basename(caminho),
            "total_linhas": total_linhas,
            "linhas_codigo": linhas_codigo,
            "linhas_comentario": linhas_comentario,
            "linhas_vazias": linhas_vazias,
            "proporcao_comentarios": f"{(linhas_comentario/total_linhas*100):.1f}%" if total_linhas > 0 else "0%"
        }
    except Exception as e:
        return {"erro": str(e)}

def sugerir_melhorias(caminho: str) -> list:
    """Gera sugestões de melhoria para o código."""
    sugestoes = []
    
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            linhas = f.readlines()
        
        # Verifica funções muito longas
        funcao_atual = None
        inicio_funcao = 0
        for i, linha in enumerate(linhas, 1):
            if linha.strip().startswith('def '):
                if funcao_atual and (i - inicio_funcao) > 50:
                    sugestoes.append(f"⚠️ Função '{funcao_atual}' tem {i-inicio_funcao} linhas (considere dividir)")
                funcao_atual = linha.strip().split('(')[0].replace('def ', '')
                inicio_funcao = i
        
        # Verifica linhas muito longas
        linhas_longas = [i for i, l in enumerate(linhas, 1) if len(l) > 100]
        if linhas_longas:
            sugestoes.append(f"⚠️ {len(linhas_longas)} linhas com mais de 100 caracteres")
        
        # Verifica falta de docstrings
        if 'def ' in ''.join(linhas) and '"""' not in ''.join(linhas):
            sugestoes.append("💡 Código não tem docstrings (considere adicionar)")
        
        # Verifica complexidade
        complexidade = analisar_complexidade(caminho)
        if complexidade.get("avaliacao") == "alta":
            sugestoes.append(f"⚠️ Complexidade ciclomática alta ({complexidade['complexidade']})")
        
    except Exception as e:
        sugestoes.append(f"❌ Erro na análise: {e}")
    
    return sugestoes

def analisar_completo(caminho: str) -> str:
    """Análise completa do arquivo."""
    if not os.path.exists(caminho):
        return f"❌ Arquivo não encontrado: {caminho}"
    
    complexidade = analisar_complexidade(caminho)
    tamanho = analisar_tamanho(caminho)
    sugestoes = sugerir_melhorias(caminho)
    
    resultado = [
        f"📊 **Análise de {complexidade.get('arquivo', 'arquivo')}**",
        "",
        f"**Complexidade:** {complexidade.get('complexidade', '?')} ({complexidade.get('avaliacao', '?')})",
        f"**Tamanho:** {tamanho.get('total_linhas', '?')} linhas",
        f"  • Código: {tamanho.get('linhas_codigo', '?')}",
        f"  • Comentários: {tamanho.get('linhas_comentario', '?')} ({tamanho.get('proporcao_comentarios', '?')})",
        f"  • Vazias: {tamanho.get('linhas_vazias', '?')}",
        "",
        "**Sugestões:**"
    ]
    
    if sugestoes:
        resultado.extend([f"  {s}" for s in sugestoes])
    else:
        resultado.append("  ✅ Nenhuma sugestão crítica")
    
    return "\n".join(resultado)

# Registra comandos
COMANDOS = {
    "/analisar": "Análise completa de arquivo Python",
    "/complexidade": "Analisa complexidade ciclomática",
    "/tamanho": "Analisa tamanho e métricas"
}

def executar(comando: str, args: list) -> str:
    if not args:
        return "❌ Forneça o caminho do arquivo"
    
    caminho = args[0]
    
    if comando == "/analisar":
        return analisar_completo(caminho)
    elif comando == "/complexidade":
        resultado = analisar_complexidade(caminho)
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        return f"Complexidade: {resultado['complexidade']} ({resultado['avaliacao']})"
    elif comando == "/tamanho":
        resultado = analisar_tamanho(caminho)
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        return f"{resultado['total_linhas']} linhas ({resultado['linhas_codigo']} código, {resultado['linhas_comentario']} comentários)"
    
    return "❌ Comando desconhecido"
