import sqlite3
import hashlib
import os
from pathlib import Path

class RAGLocal:
    def __init__(self, db_path: str = "data/rag_index.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self._criar_tabelas()

    def _criar_tabelas(self):
        # Tabela principal com FTS5 para busca de texto completo ultra-rápida
        self.conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS documentos USING fts5(
                caminho,
                conteudo,
                hash,
                tokenize='unicode61'
            )
        """)
        self.conn.commit()

    def _gerar_hash(self, texto: str) -> str:
        return hashlib.md5(texto.encode('utf-8')).hexdigest()

    def indexar_arquivo(self, caminho: str, conteudo: str):
        doc_hash = self._gerar_hash(conteudo)
        
        # Verifica se já existe e se o conteúdo mudou
        cursor = self.conn.execute("SELECT hash FROM documentos WHERE caminho = ?", (caminho,))
        row = cursor.fetchone()
        
        if row and row[0] == doc_hash:
            return False # Já indexado e sem mudanças

        # Upsert no documento (FTS5 usa INSERT OR REPLACE)
        self.conn.execute("""
            INSERT OR REPLACE INTO documentos (caminho, conteudo, hash)
            VALUES (?, ?, ?)
        """, (caminho, conteudo, doc_hash))
        
        self.conn.commit()
        return True

    def buscar(self, query: str, top_k: int = 3) -> list:
        # Busca semântica aproximada via FTS5 (encontra palavras-chave e variações)
        # Substitui espaços por OR para busca mais flexível
        termos = " OR ".join(query.split())
        
        cursor = self.conn.execute("""
            SELECT caminho, conteudo, bm25(documentos) as score
            FROM documentos
            WHERE documentos MATCH ?
            ORDER BY score ASC
            LIMIT ?
        """, (termos, top_k))
        
        resultados = []
        for row in cursor.fetchall():
            resultados.append({
                "caminho": row[0],
                "conteudo": row[1],
                "score": row[2]
            })
        return resultados

    def indexar_diretorio(self, diretorio: str, extensoes: list = [".py", ".gd", ".lua", ".txt", ".md"]):
        dir_path = Path(diretorio)
        if not dir_path.exists():
            return 0
        
        count = 0
        for ext in extensoes:
            for file_path in dir_path.rglob(f"*{ext}"):
                # Ignora pastas de ambiente virtual ou ocultas
                if any(parte.startswith('.') or parte in ['venv', '__pycache__'] for parte in file_path.parts):
                    continue
                    
                if file_path.is_file():
                    try:
                        conteudo = file_path.read_text(encoding="utf-8")
                        # Indexa apenas arquivos com conteúdo relevante (> 20 chars)
                        if len(conteudo.strip()) > 20:
                            if self.indexar_arquivo(str(file_path), conteudo):
                                count += 1
                    except Exception:
                        pass # Ignora arquivos binários ou com erro de leitura
        return count

    def limpar_indice(self):
        self.conn.execute("DELETE FROM documentos")
        self.conn.commit()
