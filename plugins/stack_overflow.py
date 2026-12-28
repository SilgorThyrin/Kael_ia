"""
Plugin Stack Overflow: busca soluções para erros de código.
"""
from core.public_apis import apis

def buscar_solucao_erro(erro: str, linguagem: str = "python") -> str:
    """Busca soluções para um erro específico."""
    print(f"🔍 Buscando solução para: {erro}")
    
    resultado = apis.buscar_stackoverflow(erro, linguagem)
    
    if not resultado["sucesso"]:
        return "❌ Não foi possível buscar soluções."
    
    if not resultado["resultados"]:
        return "❌ Nenhuma solução encontrada."
    
    # Formatar resultados
    resposta = f"✅ Encontrei {len(resultado['resultados'])} soluções:\n\n"
    
    for i, r in enumerate(resultado["resultados"], 1):
        resposta += f"{i}. **{r['titulo']}**\n"
        resposta += f"   Score: {r['score']} | Respostas: {r['respostas']}\n"
        resposta += f"   Link: {r['link']}\n\n"
    
    return resposta

# Registrar no sistema de plugins
def registrar():
    return {
        "nome": "Stack Overflow",
        "versao": "1.0",
        "descricao": "Busca soluções para erros de código",
        "comandos": ["/buscar_erro <erro>"],
        "funcoes": {
            "buscar_erro": buscar_solucao_erro
        }
    }
