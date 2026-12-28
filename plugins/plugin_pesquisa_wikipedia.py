"""Plugin de pesquisa na Wikipedia via API oficial (gratuita, ilimitada)."""
import urllib.request
import json
import urllib.parse

REGISTRO = {
    "nome": "Wikipedia",
    "versao": "1.0",
    "descricao": "Pesquisa na Wikipedia via API oficial (gratuita)",
    "comandos": ["/wiki", "/wikipedia", "/w"],
    "autor": "Kael"
}

def pesquisar_wikipedia(query: str, lang: str = "pt") -> dict:
    """Pesquisa na Wikipedia e retorna resumo + link."""
    # API de busca
    search_url = f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&srlimit=3&format=json"
    
    try:
        req = urllib.request.Request(search_url, headers={"User-Agent": "Kael/1.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            search_data = json.loads(response.read().decode())
            resultados = search_data.get("query", {}).get("search", [])
            
            if not resultados:
                return {"sucesso": True, "query": query, "resultados": [], "mensagem": "Nenhum resultado encontrado"}
            
            # Pega o primeiro resultado e busca o resumo
            titulo = resultados[0]["title"]
            snippet = resultados[0]["snippet"]
            
            # API de resumo
            summary_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(titulo)}"
            req2 = urllib.request.Request(summary_url, headers={"User-Agent": "Kael/1.0"})
            with urllib.request.urlopen(req2, timeout=10) as response2:
                summary_data = json.loads(response2.read().decode())
                extract = summary_data.get("extract", snippet)
                url = summary_data.get("content_urls", {}).get("desktop", {}).get("page", "")
                
                return {
                    "sucesso": True,
                    "query": query,
                    "titulo": titulo,
                    "resumo": extract[:500],
                    "url": url,
                    "snippet": snippet
                }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /wiki <termo>\nExemplo: /wiki Python (linguagem de programação)"
    
    query = " ".join(args)
    resultado = pesquisar_wikipedia(query)
    
    if resultado["sucesso"]:
        if resultado.get("titulo"):
            return (f"📚 **{resultado['titulo']}**\n\n"
                    f"{resultado['resumo']}\n\n"
                    f"🔗 {resultado['url']}")
        else:
            return f"📚 Nenhum artigo encontrado para '{query}'"
    else:
        return f"❌ Erro: {resultado['erro']}"

if __name__ == "__main__":
    print(handler("/wiki", ["Python", "(linguagem", "de", "programação)"]))
