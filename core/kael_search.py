"""
Kael Search - Sistema de pesquisa inteligente unificado
Combina RAG local + Web scraping + APIs cloud
"""
import json
from datetime import datetime
from core.web_scraper import WebScraper
from core.rag_scraper import RAGScraper
from core.reasoning import ReasoningEngine

class KaelSearch:
    """Sistema de pesquisa Corrective RAG: local → web → cloud"""
    
    def __init__(self, db_path="data/kael_memory.db"):
        self.web_scraper = WebScraper()
        self.rag_scraper = RAGScraper(db_path)
        self.reasoning = ReasoningEngine(db_path)
        self.db_path = db_path
        
    def search(self, query: str, max_results: int = 5, use_cloud: bool = False) -> dict:
        """
        Pesquisa inteligente com fallback automático:
        1. RAG local (rápido, sem rede)
        2. Web search (Scrapling resiliente)
        3. APIs cloud (opcional, para raciocínio complexo)
        """
        resultado = {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "sources": [],
            "response": "",
            "method": ""
        }
        
        # 1. Tentar Hybrid RAG (FTS5 + vetorial via RRF), fallback para RAG local puro
        print(f"🔍 Buscando no Hybrid RAG: {query}")
        try:
            from core.hybrid_rag import buscar_hibrido
            hybrid = buscar_hibrido(query, top_k=max_results)
            if hybrid:
                local_results = [
                    {"caminho": h.get("id", ""),
                     "conteudo": h.get("content", ""),
                     "score": h.get("rrf_score", 0)}
                    for h in hybrid
                ]
                resultado["sources"] = [{"type": h["source"], "content": h["content"]} for h in hybrid]
                resultado["method"] = "hybrid_rag"
                resultado["response"] = self._format_response(local_results)
                print(f"✅ Encontrado {len(hybrid)} resultado(s) via Hybrid RAG")
                return resultado
        except Exception as e:
            print(f"[HYBRID-RAG] falhou: {e} — usando path antigo", flush=True)

        # 1b. Fallback: RAG local puro (código original)
        print(f"🔍 Buscando no RAG local (fallback): {query}")
        local_results = self.rag_scraper.buscar_contexto(query, top_k=max_results)
        
        if local_results and len(local_results) > 0:
            resultado["sources"] = [{"type": "local", "content": r} for r in local_results]
            resultado["method"] = "rag_local"
            resultado["response"] = self._format_response(local_results)
            print(f"✅ Encontrado {len(local_results)} resultado(s) no RAG local")
            return resultado
        
        # 2. Fallback: Web search
        print("🌐 RAG vazio, buscando na web...")
        try:
            web_results = self.web_scraper.search_ddg(query, max_results)
            if web_results and len(web_results) > 0:
                resultado["sources"] = [
                    {"type": "web", "url": r.get("url", ""), "title": r.get("title", "")}
                    for r in web_results
                ]
                resultado["method"] = "web_search"
                resultado["response"] = self._format_web_response(web_results)
                print(f"✅ Encontrado {len(web_results)} resultado(s) na web")
                
                # Opcionalmente indexar resultados da web no RAG
                self._index_web_results(web_results, query)
                
                return resultado
        except Exception as e:
            print(f"❌ Erro na busca web: {e}")
        
        # 3. Último recurso: APIs cloud
        if use_cloud:
            print("☁️ Buscando via APIs cloud...")
            cloud_result = self._search_via_cloud(query)
            if cloud_result:
                resultado["sources"] = [{"type": "cloud", "provider": "groq/gemini"}]
                resultado["method"] = "cloud_api"
                resultado["response"] = cloud_result
                return resultado
        
        resultado["response"] = "Nenhum resultado encontrado"
        resultado["method"] = "none"
        return resultado
    
    def _format_response(self, results: list) -> str:
        """Formata resultados do RAG para exibição"""
        if not results:
            return "Nenhum resultado encontrado no RAG local"
        
        formatted = []
        for i, r in enumerate(results, 1):
            content = r.get("content", "")[:200]  # Primeiros 200 chars
            formatted.append(f"{i}. {content}...")
        
        return "\n\n".join(formatted)
    
    def _format_web_response(self, results: list) -> str:
        """Formata resultados da web"""
        if not results:
            return "Nenhum resultado encontrado na web"
        
        formatted = []
        for i, r in enumerate(results, 1):
            title = r.get("title", "Sem título")
            url = r.get("url", "")
            formatted.append(f"{i}. **{title}**\n   {url}")
        
        return "\n\n".join(formatted)
    
    def _index_web_results(self, web_results: list, query: str):
        """Indexa resultados da web no RAG para uso futuro"""
        try:
            for r in web_results[:3]:  # Indexa apenas os 3 primeiros
                url = r.get("url", "")
                title = r.get("title", "")
                if url and title:
                    # Criar documento markdown simplificado
                    markdown = f"# {title}\n\nFonte: {url}\n\nQuery: {query}"
                    doc_id = f"web_{hash(url) % 100000}"
                    self.rag_scraper.rag.indexar_arquivo(doc_id, markdown)
            print("💾 Resultados da web indexados no RAG")
        except Exception as e:
            print(f"⚠️ Erro ao indexar web results: {e}")
    
    def _search_via_cloud(self, query: str) -> str:
        """Busca via APIs cloud (Groq/Gemini) como último recurso"""
        try:
            from core.api_caller import APICaller
            caller = APICaller()
            
            # Usar Groq para resposta rápida
            response = caller.call_groq(
                f"Responda de forma concisa: {query}",
                model="qwen/qwen3.8-27b"
            )
            return response if response else None
        except Exception as e:
            print(f"❌ Erro na busca cloud: {e}")
            return None
    
    def save_to_history(self, result: dict):
        """Salva resultado no histórico para aprendizado"""
        try:
            from core.kael_memory import KaelMemory
            memory = KaelMemory(self.db_path)
            memory.save_search_result(result)
        except Exception as e:
            print(f"⚠️ Não foi possível salvar no histórico: {e}")

# Função de conveniência para uso direto
def search(query: str, **kwargs) -> dict:
    """Interface simples para pesquisa"""
    searcher = KaelSearch()
    result = searcher.search(query, **kwargs)
    searcher.save_to_history(result)
    return result

if __name__ == "__main__":
    # Teste
    print("🧪 Testando Kael Search...")
    result = search("como criar um jogador em Godot", max_results=3)
    print(f"\n📊 Método usado: {result['method']}")
    print(f"📝 Resposta:\n{result['response']}")
