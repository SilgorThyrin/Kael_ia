"""Plugin de resumo de texto usando IA."""

import json
from core.api_caller import call_llm

def resumo(texto: str, tipo: str = "curto") -> str:
    """
    Resume um texto.
    
    Args:
        texto: Texto para resumir
        tipo: 'curto' (1-2 frases), 'medio' (parágrafo), 'longo' (vários parágrafos)
    """
    
    if not texto or len(texto) < 50:
        return "❌ Texto muito curto para resumir"
    
    # Define prompt baseado no tipo
    prompts = {
        "curto": f"Resuma o texto a seguir em 1-2 frases concisas:\n\n{texto}",
        "medio": f"Resuma o texto a seguir em um parágrafo bem estruturado:\n\n{texto}",
        "longo": f"Faça um resumo detalhado do texto a seguir, mantendo os pontos principais:\n\n{texto}"
    }
    
    if tipo not in prompts:
        return f"❌ Tipo inválido. Use: curto, medio, longo"
    
    try:
        resposta = call_llm(prompts[tipo], temperature=0.3, max_tokens=500)
        return resposta
    except Exception as e:
        return f"❌ Erro ao resumir: {e}"

def resumo_arquivo(caminho: str, tipo: str = "medio") -> str:
    """Resume o conteúdo de um arquivo."""
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            texto = f.read()
        
        if len(texto) < 50:
            return "❌ Arquivo muito pequeno"
        
        return resumo(texto, tipo)
    except Exception as e:
        return f"❌ Erro ao ler arquivo: {e}"

# Registra comandos
COMANDOS = {
    "/resumo": "Resume texto (use: /resumo <texto>)",
    "/resumo_curto": "Resumo curto (1-2 frases)",
    "/resumo_medio": "Resumo médio (parágrafo)",
    "/resumo_longo": "Resumo longo (detalhado)",
    "/resumo_arquivo": "Resume arquivo (use: /resumo_arquivo <caminho> [tipo])"
}

def executar(comando: str, args: list) -> str:
    if comando == "/resumo_arquivo":
        if not args:
            return "❌ Use: /resumo_arquivo <caminho> [tipo]"
        caminho = args[0]
        tipo = args[1] if len(args) > 1 else "medio"
        return resumo_arquivo(caminho, tipo)
    
    elif comando == "/resumo_curto":
        if not args:
            return "❌ Forneça o texto para resumir"
        return resumo(" ".join(args), "curto")
    
    elif comando == "/resumo_medio":
        if not args:
            return "❌ Forneça o texto para resumir"
        return resumo(" ".join(args), "medio")
    
    elif comando == "/resumo_longo":
        if not args:
            return "❌ Forneça o texto para resumir"
        return resumo(" ".join(args), "longo")
    
    elif comando == "/resumo":
        if not args:
            return "❌ Forneça o texto para resumir"
        return resumo(" ".join(args), "medio")
    
    return "❌ Comando desconhecido"
