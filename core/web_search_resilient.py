"""Busca web resiliente com Scrapling - substitui parsers regex frágeis."""
from core.web_scraper import WebScraper

class WebSearch:
    def __init__(self):
        self.scraper = WebScraper()

    def buscar(self, query, max_results=5):
        """Busca na web com fallback automático DDG → Bing."""
        resultados = self.scraper.search_ddg(query, max_results=max_results)
        
        # Formata resposta limpa
        formatted = []
        for r in resultados:
            if r.get("titulo"):
                formatted.append({
                    "titulo": r["titulo"],
                    "url": r["url"],
                    "snippet": r["snippet"] or ""
                })
        
        return {
            "sucesso": len(formatted) > 0,
            "resultados": formatted,
            "total": len(formatted)
        }

    def buscar_e_resumir(self, query, max_results=3):
        """Busca e retorna texto pronto para LLM."""
        res = self.buscar(query, max_results=max_results)
        if not res["sucesso"]:
            return "Nenhum resultado encontrado."
        
        linhas = []
        for i, r in enumerate(res["resultados"], 1):
            linhas.append(f"{i}. **{r['titulo']}**")
            linhas.append(f"   {r['url']}")
            if r['snippet']:
                linhas.append(f"   {r['snippet']}")
            linhas.append("")
        
        return "\n".join(linhas)
