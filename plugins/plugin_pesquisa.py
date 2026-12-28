"""Plugin de pesquisa web usando DuckDuckGo Instant Answer API (gratuita)."""
import urllib.request
import json
import urllib.parse
from html import unescape

REGISTRO = {
    "nome": "Pesquisa Web",
    "versao": "1.0",
    "descricao": "Pesquisa na web via DuckDuckGo (gratuita, sem API key)",
    "comandos": ["/pesquisar", "/search", "/web"],
    "autor": "Kael"
}

def pesquisar(query: str) -> dict:
    """Pesquisa usando DuckDuckGo Instant Answer API."""
    url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Kael/1.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            
            # Extrai resposta instantânea
            abstract = data.get("Abstract", "")
            abstract_text = data.get("AbstractText", "")
            answer = data.get("Answer", "")
            related = data.get("RelatedTopics", [])
            
            resultados = []
            if abstract_text:
                resultados.append(abstract_text)
            if answer:
                resultados.append(answer)
            
            # Tópicos relacionados (até 3)
            for topic in related[:3]:
                text = topic.get("Text", "")
                if text:
                    resultados.append(text)
            
            return {
                "sucesso": True,
                "query": query,
                "resultados": resultados[:5],
                "url": data.get("AbstractURL", "")
            }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /pesquisar <termo>\nExemplo: /pesquisar Python asyncio"
    
    query = " ".join(args)
    resultado = pesquisar(query)
    
    if resultado["sucesso"]:
        if resultado["resultados"]:
            texto = "\n".join([f"  • {r}" for r in resultado["resultados"]])
            return f"🔍 **Resultados para '{query}':**\n{texto}"
        else:
            return f"🔍 Nenhum resultado instantâneo para '{query}'"
    else:
        return f"❌ Erro na pesquisa: {resultado['erro']}"

if __name__ == "__main__":
    print(handler("/pesquisar", ["Python", "asyncio"]))
