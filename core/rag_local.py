import sqlite3
import hashlib
import os
import re
from pathlib import Path

class RAGLocal:
    def __init__(self, db_path: str = "data/rag_index.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._criar_tabelas()

    def _criar_tabelas(self):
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
        cursor = self.conn.execute("SELECT hash FROM documentos WHERE caminho = ?", (caminho,))
        row = cursor.fetchone()
        
        if row and row[0] == doc_hash:
            return False

        self.conn.execute("""
            INSERT OR REPLACE INTO documentos (caminho, conteudo, hash)
            VALUES (?, ?, ?)
        """, (caminho, conteudo, doc_hash))
        
        self.conn.commit()
        return True

    def buscar(self, query: str, top_k: int = 3) -> list:
        # Sanitiza a query: remove caracteres que quebram o FTS5 (., ', ", *, etc.)
        query_limpa = re.sub(r'[^a-zA-Z0-9\s]', ' ', query)
        
        if not query_limpa.strip():
            return []
            
        termos = " OR ".join(query_limpa.split())
        
        try:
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
        except Exception as e:
            print(f"⚠️ Erro na busca FTS5: {e}")
            return []

    def indexar_diretorio(self, diretorio: str, extensoes: list = [".py", ".gd", ".lua", ".txt", ".md"]):
        dir_path = Path(diretorio)
        if not dir_path.exists():
            return 0
        
        count = 0
        for ext in extensoes:
            for file_path in dir_path.rglob(f"*{ext}"):
                if any(parte.startswith('.') or parte in ['venv', '__pycache__'] for parte in file_path.parts):
                    continue
                    
                if file_path.is_file():
                    try:
                        conteudo = file_path.read_text(encoding="utf-8")
                        if len(conteudo.strip()) > 20:
                            if self.indexar_arquivo(str(file_path), conteudo):
                                count += 1
                    except Exception:
                        pass
        return count

    def limpar_indice(self):
        self.conn.execute("DELETE FROM documentos")
        self.conn.commit()
