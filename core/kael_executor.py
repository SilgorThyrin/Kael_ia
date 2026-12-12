import os

def executar(acao: str, **parametros):
    """Dispatcher de ferramentas do Kael."""
    if acao == "ler_arquivo":
        caminho = (parametros.get("caminho") or parametros.get("arquivo") 
                   or parametros.get("file") or parametros.get("path") or "")
        if not caminho:
            for v in parametros.values():
                if isinstance(v, str) and ("/" in v or v.endswith((".py", ".txt", ".json"))):
                    caminho = v
                    break
        if not caminho:
            return {"sucesso": False, "erro": f"Nenhum caminho válido em {parametros}"}
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return {"sucesso": True, "conteudo": f.read()[:300]}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha ao ler '{caminho}': {str(e)}"}
    
    elif acao == "escrever_arquivo":
        caminho = parametros.get("caminho") or parametros.get("arquivo") or "saida.txt"
        conteudo = parametros.get("conteudo") or parametros.get("texto") or ""
        try:
            # Cria diretórios se não existirem
            os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(conteudo)
            return {"sucesso": True, "mensagem": f"Arquivo '{caminho}' criado com sucesso."}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha ao escrever '{caminho}': {str(e)}"}
    
    elif acao == "testar_falha":
        return {"sucesso": False, "erro": "Erro simulado de permissão negada"}
    
    return {"sucesso": False, "erro": f"Ação '{acao}' desconhecida. Válidas: ler_arquivo, escrever_arquivo, testar_falha"}
