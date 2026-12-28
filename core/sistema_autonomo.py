"""
Sistema autônomo unificado: Mixture of Agents + Corrective RAG + APIs Públicas.
"""
from core.mixture_agents import mixture
from core.corrective_rag import corrective_rag
from core.public_apis import apis
from core.rag_scraper import RAGLocal

class SistemaAutonomo:
    def __init__(self):
        self.rag = RAGLocal()
        self.historico_consultas = []
    
    def responder_pergunta(self, pergunta: str) -> str:
        """Responde pergunta usando sistema completo."""
        print(f"\n🤔 Pergunta: {pergunta}")
        
        # 1. Tentar Corrective RAG primeiro (rápido e local)
        print("📚 Buscando no RAG local...")
        rag_result = corrective_rag.buscar_com_validacao(pergunta)
        
        if rag_result["sucesso"] and rag_result["qualidade"] > 0.7:
            print(f"✅ RAG local (qualidade: {rag_result['qualidade']:.2f})")
            return self._formatar_resposta_rag(rag_result["resultados"])
        
        # 2. Se RAG falhar, tentar APIs públicas
        if self._eh_pergunta_clima(pergunta):
            print("🌤️ Consultando API de clima...")
            resultado = self._responder_clima(pergunta)
            if resultado:
                return resultado
        
        if self._eh_pergunta_financas(pergunta):
            print("💰 Consultando API financeira...")
            resultado = self._responder_financas(pergunta)
            if resultado:
                return resultado
        
        if self._eh_pergunta_jogo(pergunta):
            print("🎮 Consultando API de jogos...")
            resultado = self._responder_jogo(pergunta)
            if resultado:
                return resultado
        
        # 3. Se tudo falhar, usar Mixture of Agents
        print("🧠 Consultando múltiplos LLMs...")
        mixture_result = mixture.consultar_todos(pergunta)
        
        if mixture_result["sucesso"]:
            melhor = mixture_result["melhor"]
            return f"[{melhor['fonte']}] {melhor['resposta']}"
        
        # 4. Último recurso: erro
        return "❌ Não foi possível encontrar uma resposta adequada."
    
    def _formatar_resposta_rag(self, resultados: list) -> str:
        """Formata resultados do RAG."""
        if not resultados:
            return "Nenhum resultado encontrado."
        
        # Pegar o melhor resultado
        melhor = max(resultados, key=lambda r: len(r.get("conteudo", "")))
        return melhor.get("conteudo", "")[:500]  # Limitar tamanho
    
    def _eh_pergunta_clima(self, pergunta: str) -> bool:
        """Detecta se é pergunta sobre clima."""
        palavras_chave = ["clima", "tempo", "temperatura", "chuva", "sol"]
        return any(p in pergunta.lower() for p in palavras_chave)
    
    def _eh_pergunta_financas(self, pergunta: str) -> bool:
        """Detecta se é pergunta sobre finanças."""
        palavras_chave = ["ação", "preço", "bolsa", "dólar", "bitcoin"]
        return any(p in pergunta.lower() for p in palavras_chave)
    
    def _eh_pergunta_jogo(self, pergunta: str) -> bool:
        """Detecta se é pergunta sobre jogos."""
        palavras_chave = ["jogo", "game", "plataforma", "gênero"]
        return any(p in pergunta.lower() for p in palavras_chave)
    
    def _responder_clima(self, pergunta: str) -> str:
        """Responde pergunta sobre clima."""
        # Extrair nome da cidade (simplificado)
        cidades = ["são paulo", "rio de janeiro", "belo horizonte", "curitiba"]
        for cidade in cidades:
            if cidade in pergunta.lower():
                resultado = apis.buscar_clima(cidade.title())
                if resultado["sucesso"]:
                    return f"🌤️ Clima em {resultado['cidade']}: {resultado['temperatura']}°C, {resultado['descricao']}"
        return None
    
    def _responder_financas(self, pergunta: str) -> str:
        """Responde pergunta sobre finanças."""
        # Extrair símbolo (simplificado)
        simbolos = ["PETR4", "VALE3", "BBAS3", "ITUB4"]
        for simbolo in simbolos:
            if simbolo.lower() in pergunta.lower():
                resultado = apis.buscar_acao(simbolo)
                if resultado["sucesso"]:
                    return f"💰 {resultado['simbolo']}: {resultado['moeda']} {resultado['preco']:.2f}"
        return None
    
    def _responder_jogo(self, pergunta: str) -> str:
        """Responde pergunta sobre jogos."""
        # Extrair nome do jogo (simplificado)
        jogos = ["minecraft", "fortnite", "roblox", "godot"]
        for jogo in jogos:
            if jogo in pergunta.lower():
                resultado = apis.buscar_jogo(jogo)
                if resultado["sucesso"]:
                    return f"🎮 {resultado['nome']} - Plataformas: {', '.join(resultado['plataformas'][:3])}"
        return None

# Instância global
sistema = SistemaAutonomo()
