import json
from pathlib import Path

def ler_secreto(nome_arquivo: str) -> dict:
    """Lê um arquivo JSON da pasta .secreto de forma segura."""
    try:
        caminho = Path("data/.secreto") / nome_arquivo
        if not caminho.exists():
            return {"sucesso": False, "mensagem": f"Arquivo secreto não encontrado: {nome_arquivo}"}
        
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
            
        return {"sucesso": True, "dados": dados}
    except Exception as e:
        return {"sucesso": False, "mensagem": f"Erro ao ler segredo: {str(e)}"}

def obter_chave(nome_arquivo: str, caminho_chave: str, padrao: str = "") -> str:
    """Obtém uma chave específica de forma segura (ex: obter_chave('config.json', 'api_keys/exemplo')"""
    res = ler_secreto(nome_arquivo)
    if not res["sucesso"]:
        return padrao
    
    chaves = caminho_chave.split("/")
    valor = res["dados"]
    for chave in chaves:
        if isinstance(valor, dict) and chave in valor:
            valor = valor[chave]
        else:
            return padrao
    return str(valor)
