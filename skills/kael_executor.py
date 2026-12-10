import os
from pathlib import Path

def escrever_arquivo(caminho: str, conteudo: str) -> dict:
    try:
        caminho_real = os.path.expanduser(caminho)
        path_obj = Path(caminho_real)
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        # Garante quebra de linha no final para limpeza visual no terminal
        if not conteudo.endswith('\n'):
            conteudo += '\n'
            
        path_obj.write_text(conteudo, encoding="utf-8")
        return {"sucesso": True, "mensagem": f"Salvo em: {caminho_real}", "caminho": caminho_real}
    except Exception as e:
        return {"sucesso": False, "mensagem": f"Erro: {str(e)}", "caminho": caminho}

def ler_arquivo(caminho: str) -> dict:
    try:
        caminho_real = os.path.expanduser(caminho)
        return {"sucesso": True, "conteudo": Path(caminho_real).read_text(encoding="utf-8"), "caminho": caminho_real}
    except Exception as e:
        return {"sucesso": False, "mensagem": f"Erro: {str(e)}", "caminho": caminho}
