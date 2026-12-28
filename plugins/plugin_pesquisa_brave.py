"""Plugin de pesquisa via Brave Search API (free tier: 2000 req/mês)."""
import urllib.request
import json
import urllib.parse
import os
from core.secrets_vault import vault

REGISTRO = {
    "nome": "Brave Search",
    "versao": "1.0",
    "descricao": "Pesquisa via Brave Search API (free tier 2000 req/mês)",
    "comandos": ["/brave", "/brave_search"],
    "autor": "Kael"
}

# API key gratuita (registre em https://brave.com/search/api/)
API_KEY = vault.obter_secret("brave_search", "api_key") or os.environ.get("BRAVE_API_KEY", "")

def pesquisar_brave(query: str, count: int = 5) -> dict:
    """Pesquisa via Brave Search API."""
    if not API_KEY:
        return {"sucesso": False, "erro": "BRAVE_API_KEY não configurada. Exporte a variável de ambiente."}
    
    url = f"https://api.search.brave.com/res/v1/web/search?q={urllib.parse.quote(query)}&count={count}&text_decorations=0"
    
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Kael/1.0",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": API_KEY
        })
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            resultados = data.get("web", {}).get("results", [])
            
            return {
                "sucesso": True,
                "query": query,
                "resultados": [
                    {
                        "titulo": r.get("title", ""),
                        "url": r.get("url", ""),
                        "descricao": r.get("description", "")[:200]
                    }
                    for r in resultados[:count]
                ]
            }
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return {"sucesso": False, "erro": "API key inválida"}
        elif e.code == 429:
            return {"sucesso": False, "erro": "Rate limit excedido (2000 req/mês)"}
        return {"sucesso": False, "erro": f"HTTP {e.code}"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /brave <termo>\nExemplo: /brave Python asyncio tutorial"
    
    query = " ".join(args)
    resultado = pesquisar_brave(query)
    
    if resultado["sucesso"]:
        if resultado["resultados"]:
            texto = "\n\n".join([
                f"  **{r['titulo']}**\n  {r['descricao']}\n  🔗 {r['url']}"
                for r in resultado["resultados"]
            ])
            return f"🔍 **Brave Search: '{query}'**\n\n{texto}"
        else:
            return f"🔍 Nenhum resultado para '{query}'"
    else:
        return f"❌ {resultado['erro']}"

if __name__ == "__main__":
    print(handler("/brave", ["Python asyncio"]))
