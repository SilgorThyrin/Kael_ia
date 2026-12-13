"""Orquestrador unificado: RAG -> Web -> APIs -> Mixture."""
from core.rag_scraper import RAGScraper
from core.web_scraper import WebScraper
from core.public_apis import PublicAPIs
from core.mixture_agents import MixtureOfAgents
from core.corrective_rag import CorrectiveRAG

class Orchestrator:
    def __init__(self):
        self.rag = RAGScraper()
        self.web = WebScraper()
        self.apis = PublicAPIs()
        self.mixture = MixtureOfAgents()
        self.corrective = CorrectiveRAG()

    def responder(self, pergunta):
        """Fluxo: RAG -> Web -> APIs -> Mixture."""
        # 1. RAG local com auto-correção
        rag_res = self.corrective.buscar_com_validacao(pergunta)
        if rag_res.get("sucesso") and rag_res.get("qualidade", 0) > 0.5:
            return {"fonte": "rag_local", "resposta": rag_res["resultados"][0].get("conteudo", "")[:500]}

        # 2. Detectar tipo e usar API pública
        q = pergunta.lower()
        if any(w in q for w in ["clima", "tempo", "temperatura"]):
            r = self.apis.buscar_clima("São Paulo")
            if r.get("sucesso"):
                return {"fonte": "api_clima", "resposta": f"{r['cidade']}: {r['temperatura']}°C"}
        if any(w in q for w in ["ação", "preço", "bolsa", "dólar"]):
            r = self.apis.buscar_acao("PETR4")
            if r.get("sucesso"):
                return {"fonte": "api_financas", "resposta": f"{r['simbolo']}: {r['preco']}"}
        if any(w in q for w in ["jogo", "game"]):
            r = self.apis.buscar_jogo("Minecraft")
            if r.get("sucesso"):
                return {"fonte": "api_jogos", "resposta": r['nome']}

        # 3. Busca web com indexação
        web_res = self.web.search_ddg(pergunta, 3)
        if web_res:
            self.rag.indexar_busca(pergunta, 2)
            return {"fonte": "web", "resposta": web_res[0]["title"]}

        # 4. Mixture of Agents (último recurso)
        mix = self.mixture.consultar_todos(pergunta)
        if mix.get("sucesso"):
            return {"fonte": mix["melhor"]["fonte"], "resposta": mix["melhor"]["resposta"][:500]}

        return {"fonte": "nenhuma", "resposta": "Não encontrei resposta."}

    def buscar_erro(self, erro, linguagem="python"):
        """Busca erro no Stack Overflow com fallback web."""
        r = self.apis.buscar_stackoverflow(erro, linguagem)
        if r.get("sucesso") and r.get("resultados"):
            return r["resultados"][0]
        # Fallback: busca web
        web = self.web.search_ddg(f"{erro} {linguagem} site:stackoverflow.com", 2)
        if web:
            return web[0]
        return None

orchestrator = Orchestrator()
