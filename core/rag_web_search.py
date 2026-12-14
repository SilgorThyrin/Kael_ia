"""
Integração Scrapling + RAG Local (SQLite FTS5)
Busca web resiliente com fallback e indexação automática.
"""

import sqlite3
import re
import json
from pathlib import Path
from datetime import datetime
from .web_scraper import WebScraper

class RAGWebSearch:
    """Sistema de busca web com indexação no RAG local."""
    
    def __init__(self, db_path="data/kael_memory.db"):
        self.db_path = db_path
        self.scraper = WebScraper()
        self._init_db()
    
    def _init_db(self):
        """Inicializa tabelas necessárias no SQLite."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabela de documentos indexados
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS web_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT,
                content TEXT,
                markdown TEXT,
                indexed_at TEXT,
                relevance_score REAL DEFAULT 0.0
            )
        """)
        
        # Tabela FTS5 para busca full-text
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS web_documents_fts 
            USING fts5(
                url, 
                title, 
                content, 
                markdown,
                tokenize='porter'
            )
        """)
        
        conn.commit()
        conn.close()
        print(f"✅ Banco de dados inicializado: {self.db_path}")
    
    def fetch_and_index(self, url: str) -> bool:
        """Busca URL e indexa no RAG local."""
        try:
            print(f"🔍 Buscando: {url}")
            
            # Buscar conteúdo
            markdown = self.scraper.to_markdown(url)
            if not markdown:
                print(f"❌ Falha ao extrair markdown de {url}")
                return False
            
            # Extrair título (primeira linha não vazia)
            title = ""
            for line in markdown.split('\n'):
                line = line.strip()
                if line:
                    title = line[:100]
                    break
            
            # Indexar no banco
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Inserir documento principal
            cursor.execute("""
                INSERT OR REPLACE INTO web_documents 
                (url, title, content, markdown, indexed_at)
                VALUES (?, ?, ?, ?, ?)
            """, (url, title, "", markdown, datetime.now().isoformat()))
            
            # Remove documento antigo do FTS5 se existir
            cursor.execute("DELETE FROM web_documents_fts WHERE url = ?", (url,))
            
            # Inserir no FTS5
            cursor.execute("""
                INSERT INTO web_documents_fts (url, title, content, markdown)
                VALUES (?, ?, ?, ?)
            """, (url, title, "", markdown))
            
            conn.commit()
            conn.close()
            
            print(f"✅ Indexado: {title}")
            return True
            
        except Exception as e:
            print(f"❌ Erro ao processar {url}: {e}")
            return False
    
    def search(self, query: str, limit: int = 5) -> list:
        """Busca no RAG local usando FTS5."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Sanitiza query para FTS5 (remove caracteres especiais)
        sanitized_query = re.sub(r'[^a-zA-Z0-9\s]', '', query)
        
        # Busca com ranking
        cursor.execute("""
            SELECT 
                url, 
                title, 
                snippet(web_documents_fts, 3, '<mark>', '</mark>', '...', 64) as snippet,
                rank
            FROM web_documents_fts
            WHERE web_documents_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """, (sanitized_query, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                'url': row[0],
                'title': row[1],
                'snippet': row[2],
                'rank': row[3]
            }
            for row in results
        ]
    
    def get_stats(self) -> dict:
        """Retorna estatísticas do RAG web."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM web_documents")
        total_docs = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM web_documents_fts")
        total_fts = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_documents': total_docs,
            'total_fts_entries': total_fts,
            'db_path': self.db_path
        }

# Função de conveniência para uso rápido
def quick_search(query: str, limit: int = 5) -> list:
    """Busca rápida no RAG web."""
    rag = RAGWebSearch()
    return rag.search(query, limit)

def quick_index(url: str) -> bool:
    """Indexa URL rapidamente no RAG."""
    rag = RAGWebSearch()
    return rag.fetch_and_index(url)

if __name__ == "__main__":
    # Teste rápido
    print("🧪 Testando RAG Web Search...\n")
    
    rag = RAGWebSearch()
    
    # Testa indexação
    test_url = "https://docs.godotengine.org/en/stable/getting_started/first_2d_game/index.html"
    rag.fetch_and_index(test_url)
    
    # Testa busca
    print("\n🔍 Buscando 'Godot 2D game'...")
    results = rag.search("Godot 2D game", limit=3)
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result['title']}")
        print(f"   {result['url']}")
        print(f"   {result['snippet'][:150]}...")
    
    # Mostra estatísticas
    print("\n📊 Estatísticas:")
    stats = rag.get_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")
