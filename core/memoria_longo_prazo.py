import sqlite3
import os
import json
from datetime import datetime

# Caminho do banco de dados na pasta do usuário (persistente)
DB_PATH = os.path.expanduser("~/.kael_memoria_longo_prazo.db")

def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    # Habilita Full-Text Search (FTS5) - nativo do Python, 0 dependências
    conn.execute("PRAGMA journal_mode=WAL") # Mais rápido e seguro
    return conn

def _inicializar_tabela():
    conn = _get_conn()
    try:
        # Cria a tabela virtual de busca de texto completo
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memorias 
            USING fts5(conteudo, contexto, data_criacao)
        """)
        conn.commit()
    finally:
        conn.close()

def salvar_lembranca(conteudo: str, contexto: str = ""):
    """Salva uma lembrança importante (ex: erro corrigido, preferência do usuário)."""
    _inicializar_tabela()
    conn = _get_conn()
    try:
        data = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn.execute(
            "INSERT INTO memorias (conteudo, contexto, data_criacao) VALUES (?, ?, ?)",
            (conteudo, contexto, data)
        )
        conn.commit()
    finally:
        conn.close()

def buscar_lembrancas(termo: str, limite: int = 3) -> list:
    """Busca as lembranças mais relevantes para um termo ou problema."""
    _inicializar_tabela()
    conn = _get_conn()
    try:
        # Busca fuzzy usando FTS5 (ex: "erro spawn" encontra textos com essas palavras)
        query = f"SELECT conteudo, contexto, data_criacao FROM memorias WHERE memorias MATCH '{termo}' ORDER BY rank LIMIT {limite}"
        cursor = conn.execute(query)
        resultados = []
        for row in cursor.fetchall():
            resultados.append({
                "conteudo": row[0],
                "contexto": row[1],
                "data": row[2]
            })
        return resultados
    except sqlite3.OperationalError:
        # Fallback se a sintaxe de busca for muito complexa
        return []
    finally:
        conn.close()

def resumir_e_salvar_se_novo(assunto: str, resolucao: str):
    """Atalho para salvar lições aprendidas pelo game_critic ou autonomous_engine."""
    # Evita duplicatas exatas
    existentes = buscar_lembrancas(assunto, limite=1)
    if existentes and resolucao in existentes[0]["conteudo"]:
        return False # Já salvo
    
    salvar_lembranca(
        conteudo=f"Problema: {assunto} | Solução: {resolucao}",
        contexto="Lição aprendida pelo Kael"
    )
    return True

# Inicializa na importação
_inicializar_tabela()
