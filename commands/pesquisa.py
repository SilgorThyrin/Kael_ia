"""Comando /pesquisa para o chat do Kael."""
from core.orchestrator import orchestrator

def executar(query):
    """Executa pesquisa completa."""
    res = orchestrator.responder(query)
    return f"[{res['fonte']}] {res['resposta']}"

def registrar():
    return {
        "nome": "pesquisa",
        "comando": "/pesquisa <query>",
        "descricao": "Busca inteligente (RAG + Web + APIs + LLMs)",
        "executar": executar
    }
