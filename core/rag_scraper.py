"""Pipeline: WebScraper -> Markdown -> RAG Local (FTS5)."""
import re
from core.web_scraper import WebScraper
from core.rag_local import RAGLocal

class RagScraper:
    def __init__(self, db_path="data/rag_local.db"):
        self.scraper = WebScraper()
        self.rag = RAGLocal(db_path)

    def indexar_url(self, url, topico="geral"):
        """Baixa página, converte em Markdown e indexa no FTS5."""
        md = self.scraper.to_markdown(url)
        if not md or len(md) < 50:
            return {"sucesso": False, "erro": "Conteúdo insuficiente"}
        self.rag.indexar_arquivo(caminho=url, conteudo=md)
        return {"sucesso": True, "chars": len(md), "fonte": url}

    def indexar_docs_godot(self):
        """Indexa páginas principais da documentação Godot 4."""
        urls = [
            "https://docs.godotengine.org/en/stable/getting_started/first_2d_game/index.html",
            "https://docs.godotengine.org/en/stable/getting_started/first_3d_game/index.html",
            "https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html",
            "https://docs.godotengine.org/en/stable/tutorials/physics/physics_introduction.html",
            "https://docs.godotengine.org/en/stable/tutorials/inputs/input_examples.html",
        ]
        resultados = []
        for url in urls:
            try:
                r = self.indexar_url(url, topico="godot")
                resultados.append(r)
                print(f"  {'✅' if r['sucesso'] else '❌'} {url.split('/')[-1]} ({r.get('chars', 0)} chars)")
            except Exception as e:
                print(f"  ❌ {url.split('/')[-1]}: {e}")
        return resultados

    def buscar(self, query, top_k=3):
        """Busca no RAG local com sanitização FTS5."""
        query_limpa = re.sub(r'[^a-zA-Z0-9\s]', ' ', query)
        return self.rag.buscar(query_limpa, top_k=top_k)
