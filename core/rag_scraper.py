"""Integração RAG local + Web scraping via Scrapling Selector."""
from core.web_scraper import WebScraper
from core.rag_local import RAGLocal

class RAGScraper:
    def __init__(self, db_path="data/rag_local.db"):
        self.scraper = WebScraper()
        self.rag = RAGLocal(db_path)

    def indexar_busca(self, query, max_results=3):
        """Busca na web e indexa resultados no RAG local."""
        results = self.scraper.search_ddg(query, max_results)
        indexed = []
        for r in results:
            if r.get('url'):
                md = self.scraper.to_markdown(r['url'])
                if md and len(md) > 50:
                    self.rag.indexar_arquivo(r['url'], md)
                    indexed.append({'url': r['url'], 'title': r['title']})
        return indexed

    def buscar_contexto(self, query, top_k=3):
        """Busca no RAG local enriquecido com web."""
        return self.rag.buscar(query, top_k=top_k)
