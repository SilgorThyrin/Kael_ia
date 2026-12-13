"""
Corrective RAG: RAG que se auto-avalia e corrige.
"""
import re
from typing import Dict, List
from core.rag_scraper import RAGLocal

class CorrectiveRAG:
    def __init__(self, db_path="data/rag.db"):
        self.rag = RAGLocal(db_path)
        self.limiar_qualidade = 0.6  # 60% de similaridade mínima
    
    def buscar_com_validacao(self, query: str, top_k: int = 5) -> Dict:
        """Busca no RAG e valida qualidade dos resultados."""
        # Busca inicial
        resultados = self.rag.buscar(query, top_k=top_k)
        
        if not resultados:
            return {
                "sucesso": False,
                "qualidade": 0,
                "resultados": [],
                "acao": "nenhum_resultado"
            }
        
        # Avaliar qualidade
        qualidade = self._avaliar_qualidade(query, resultados)
        
        # Decidir ação
        if qualidade >= self.limiar_qualidade:
            return {
                "sucesso": True,
                "qualidade": qualidade,
                "resultados": resultados,
                "acao": "usar_resultados"
            }
        else:
            # Tentar reformular query
            nova_query = self._reformular_query(query)
            novos_resultados = self.rag.buscar(nova_query, top_k=top_k)
            
            if novos_resultados:
                nova_qualidade = self._avaliar_qualidade(nova_query, novos_resultados)
                if nova_qualidade > qualidade:
                    return {
                        "sucesso": True,
                        "qualidade": nova_qualidade,
                        "resultados": novos_resultados,
                        "acao": "query_reformulada",
                        "query_original": query,
                        "query_nova": nova_query
                    }
            
            return {
                "sucesso": False,
                "qualidade": qualidade,
                "resultados": resultados,
                "acao": "qualidade_insuficiente"
            }
    
    def _avaliar_qualidade(self, query: str, resultados: List[Dict]) -> float:
        """Avalia qualidade dos resultados baseado em similaridade."""
        if not resultados:
            return 0.0
        
        # Critérios de qualidade
        score = 0.0
        
        # 1. Similaridade de palavras-chave
        query_words = set(query.lower().split())
        for r in resultados:
            content = r.get("conteudo", "").lower()
            content_words = set(content.split())
            overlap = len(query_words & content_words)
            score += overlap / max(len(query_words), 1)
        
        # Normalizar
        score = score / len(resultados)
        
        # 2. Bônus por tamanho (resultados muito curtos são ruins)
        avg_length = sum(len(r.get("conteudo", "")) for r in resultados) / len(resultados)
        if avg_length < 50:
            score *= 0.5
        elif avg_length > 200:
            score *= 1.2
        
        return min(score, 1.0)
    
    def _reformular_query(self, query: str) -> str:
        """Reformula a query para melhor busca."""
        # Remover stopwords comuns
        stopwords = {"como", "fazer", "criar", "usar", "para", "de", "da", "do", "em", "no", "na"}
        words = query.lower().split()
        palavras_chave = [w for w in words if w not in stopwords and len(w) > 3]
        
        # Adicionar termos técnicos
        if "godot" in query.lower():
            palavras_chave.append("gdscript")
        if "roblox" in query.lower():
            palavras_chave.append("luau")
        
        return " ".join(palavras_chave[:5])  # Máximo 5 palavras-chave

# Instância global
corrective_rag = CorrectiveRAG()
