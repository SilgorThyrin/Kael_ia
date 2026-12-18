import json
import subprocess
import os

def escrever_arquivo(caminho: str, conteudo: str) -> dict:
    try:
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(conteudo)
        return {"sucesso": True, "mensagem": f"Arquivo salvo em {caminho}"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def ler_arquivo(caminho: str) -> dict:
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            return {"sucesso": True, "conteudo": f.read()[:2000]} # Limita a 2000 chars
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def executar_acao(acao: str, args: dict) -> dict:
    """Roteador de ações para o loop ReAct."""
    acao = acao.lower().strip()
    
    if acao in ["escrever_arquivo", "salvar_arquivo", "write_file"]:
        return escrever_arquivo(args.get("caminho", "saida.txt"), args.get("conteudo", ""))
    
    elif acao in ["ler_arquivo", "read_file"]:
        return ler_arquivo(args.get("caminho", ""))
    
    elif acao in ["executar_comando", "run_command", "shell"]:
        cmd = args.get("comando", "")
        try:
            # Segurança básica: bloquear comandos perigosos no Windows
            if any(x in cmd.lower() for x in ["format", "del ", "remove-item", "rd /s"]):
                return {"sucesso": False, "erro": "Comando bloqueado por segurança"}
            
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            return {
                "sucesso": resultado.returncode == 0,
                "stdout": resultado.stdout[:1000],
                "stderr": resultado.stderr[:1000]
            }
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}
    
    elif acao in ["pesquisar", "search", "pesquisa"]:
        return {"sucesso": True, "mensagem": "Use o endpoint /pesquisa para buscas na web"}
    
    else:
        return {"sucesso": False, "erro": f"Ação '{acao}' não reconhecida. Use: escrever_arquivo, ler_arquivo, executar_comando"}
