"""Memória vetorial com TF-IDF puro Python + SQLite FTS5 + similaridade cosseno."""
import json
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import List, Dict, Tuple

DB_PATH = Path("data/memoria_vetorial.db")

def _tokenizar(texto: str) -> List[str]:
    """Tokeniza texto em palavras lowercase, remove pontuação."""
    return re.findall(r'[a-zà-ÿ0-9]+', texto.lower())

def _tf_idf_vetor(tokens: List[str], idf: Dict[str, float]) -> Dict[str, float]:
    """Calcula vetor TF-IDF para um documento."""
    tf = Counter(tokens)
    total = len(tokens) or 1
    vetor = {}
    for token, count in tf.items():
        if token in idf:
            vetor[token] = (count / total) * idf[token]
    return vetor

def _similaridade_cosseno(v1: Dict[str, float], v2: Dict[str, float]) -> float:
    """Calcula similaridade cosseno entre dois vetores esparsos."""
    comum = set(v1.keys()) & set(v2.keys())
    if not comum:
        return 0.0
    produto = sum(v1[t] * v2[t] for t in comum)
    norma1 = math.sqrt(sum(v * v for v in v1.values()))
    norma2 = math.sqrt(sum(v * v for v in v2.values()))
    if norma1 == 0 or norma2 == 0:
        return 0.0
    return produto / (norma1 * norma2)

class MemoriaVetorial:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._criar_tabelas()
        self.idf = self._calcular_idf()
    
    def _criar_tabelas(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS memorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                texto TEXT NOT NULL,
                metadata TEXT,
                tokens TEXT,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memorias_fts USING fts5(texto, metadata)
        """)
        self.conn.commit()
    
    def _calcular_idf(self) -> Dict[str, float]:
        """Calcula IDF de todos os documentos."""
        cursor = self.conn.execute("SELECT tokens FROM memorias")
        documentos = [json.loads(row[0]) for row in cursor if row[0]]
        if not documentos:
            return {}
        N = len(documentos)
        freq_documento = Counter()
        for tokens in documentos:
            freq_documento.update(set(tokens))
        return {token: math.log((N + 1) / (freq + 1)) + 1 
                for token, freq in freq_documento.items()}
    
    def adicionar(self, texto: str, metadata: str = "") -> int:
        """Adiciona memória e retorna ID."""
        tokens = _tokenizar(texto)
        cursor = self.conn.execute(
            "INSERT INTO memorias (texto, metadata, tokens) VALUES (?, ?, ?)",
            (texto, metadata, json.dumps(tokens))
        )
        memoria_id = cursor.lastrowid
        self.conn.execute(
            "INSERT INTO memorias_fts (rowid, texto, metadata) VALUES (?, ?, ?)",
            (memoria_id, texto, metadata)
        )
        self.conn.commit()
        self.idf = self._calcular_idf()  # Recalcula IDF
        return memoria_id
    
    def buscar(self, query: str, top_k: int = 5) -> List[Dict]:
        """Busca memórias por similaridade semântica."""
        query_tokens = _tokenizar(query)
        query_vetor = _tf_idf_vetor(query_tokens, self.idf)
        
        cursor = self.conn.execute("SELECT id, texto, metadata, tokens FROM memorias")
        resultados = []
        for row in cursor:
            memoria_id, texto, metadata, tokens_json = row
            tokens = json.loads(tokens_json) if tokens_json else []
            doc_vetor = _tf_idf_vetor(tokens, self.idf)
            similaridade = _similaridade_cosseno(query_vetor, doc_vetor)
            if similaridade > 0:
                resultados.append({
                    "id": memoria_id,
                    "texto": texto,
                    "metadata": metadata,
                    "similaridade": similaridade
                })
        
        resultados.sort(key=lambda x: x["similaridade"], reverse=True)
        return resultados[:top_k]
    
    def listar(self, limite: int = 20) -> List[Dict]:
        """Lista memórias recentes."""
        cursor = self.conn.execute(
            "SELECT id, texto, metadata, criado_em FROM memorias ORDER BY criado_em DESC LIMIT ?",
            (limite,)
        )
        return [{"id": r[0], "texto": r[1], "metadata": r[2], "criado_em": r[3]} for r in cursor]
    
    def remover(self, memoria_id: int) -> bool:
        """Remove memória por ID."""
        self.conn.execute("DELETE FROM memorias WHERE id = ?", (memoria_id,))
        self.conn.execute("DELETE FROM memorias_fts WHERE rowid = ?", (memoria_id,))
        self.conn.commit()
        self.idf = self._calcular_idf()
        return True
    
    def fechar(self):
        self.conn.close()

# Instância global
_memoria = None

def get_memoria() -> MemoriaVetorial:
    global _memoria
    if _memoria is None:
        _memoria = MemoriaVetorial()
    return _memoria

def adicionar_memoria(texto: str, metadata: str = "") -> int:
    return get_memoria().adicionar(texto, metadata)

def buscar_memoria(query: str, top_k: int = 5) -> List[Dict]:
    return get_memoria().buscar(query, top_k)

def listar_memorias(limite: int = 20) -> List[Dict]:
    return get_memoria().listar(limite)
