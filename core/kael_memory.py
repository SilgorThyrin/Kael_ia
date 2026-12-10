"""Sistema de memória persistente do Kael"""
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

class KaelMemory:
    """Memória persistente baseada em SQLite"""
    
    def __init__(self, db_path: str = "data/kael_memory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Inicializa o banco de dados"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabela de memórias de curto prazo
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS short_term (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    context TEXT,
                    task_type TEXT,
                    result TEXT,
                    metadata TEXT
                )
            """)
            
            # Tabela de memórias de longo prazo
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS long_term (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    category TEXT,
                    key TEXT UNIQUE,
                    value TEXT,
                    importance INTEGER DEFAULT 5
                )
            """)
            
            # Tabela de decisões aprendidas
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    decision_type TEXT,
                    context TEXT,
                    choice TEXT,
                    outcome TEXT
                )
            """)
            
            # Índices
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_short_term_timestamp 
                ON short_term(timestamp)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_long_term_category 
                ON long_term(category)
            """)
            
            conn.commit()
    
    def add_short_term(self, context: str, task_type: str, result: str, metadata: Optional[Dict] = None):
        """Adiciona uma memória de curto prazo"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO short_term (context, task_type, result, metadata)
                VALUES (?, ?, ?, ?)
            """, (context, task_type, result, json.dumps(metadata or {})))
            conn.commit()
            return cursor.lastrowid
    
    def add_long_term(self, category: str, key: str, value: Any, importance: int = 5):
        """Adiciona ou atualiza uma memória de longo prazo"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO long_term (category, key, value, importance)
                VALUES (?, ?, ?, ?)
            """, (category, key, json.dumps(value), importance))
            conn.commit()
    
    def add_decision(self, decision_type: str, context: str, choice: str, outcome: str):
        """Registra uma decisão tomada"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO decisions (decision_type, context, choice, outcome)
                VALUES (?, ?, ?, ?)
            """, (decision_type, context, choice, outcome))
            conn.commit()
    
    def get_recent_short_term(self, limit: int = 10) -> List[Dict]:
        """Retorna as memórias de curto prazo mais recentes"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, timestamp, context, task_type, result, metadata
                FROM short_term
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'timestamp': row[1],
                    'context': row[2],
                    'task_type': row[3],
                    'result': row[4],
                    'metadata': json.loads(row[5]) if row[5] else {}
                })
            return results
    
    def get_long_term_by_category(self, category: str) -> Dict[str, Any]:
        """Retorna todas as memórias de longo prazo de uma categoria"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT key, value, importance
                FROM long_term
                WHERE category = ?
            """, (category,))
            
            results = {}
            for row in cursor.fetchall():
                results[row[0]] = {
                    'value': json.loads(row[1]),
                    'importance': row[2]
                }
            return results
    
    def search_long_term(self, keyword: str) -> List[Dict]:
        """Busca memórias de longo prazo por palavra-chave"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, category, key, value, importance
                FROM long_term
                WHERE key LIKE ? OR value LIKE ?
                ORDER BY importance DESC
            """, (f'%{keyword}%', f'%{keyword}%'))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'category': row[1],
                    'key': row[2],
                    'value': json.loads(row[3]),
                    'importance': row[4]
                })
            return results
    
    def compress_short_term(self, days_old: int = 7):
        """Comprime memórias antigas de curto prazo em resumos"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Busca memórias antigas
            cursor.execute("""
                SELECT id, context, task_type, result
                FROM short_term
                WHERE timestamp < datetime('now', ?)
                ORDER BY timestamp ASC
            """, (f'-{days_old} days',))
            
            old_memories = cursor.fetchall()
            
            if len(old_memories) > 10:
                # Cria um resumo
                summary = f"Resumo de {len(old_memories)} tarefas antigas"
                
                # Adiciona como memória de longo prazo
                self.add_long_term(
                    'compressed_summaries',
                    f'summary_{datetime.now().strftime("%Y%m%d_%H%M%S")}',
                    {
                        'count': len(old_memories),
                        'summary': summary,
                        'date_range': f"{old_memories[0][1]} até {old_memories[-1][1]}"
                    },
                    importance=3
                )
                
                # Remove as memórias antigas
                cursor.execute("""
                    DELETE FROM short_term
                    WHERE timestamp < datetime('now', ?)
                """, (f'-{days_old} days',))
                
                conn.commit()
                return len(old_memories)
            
            return 0


    def comprimir_memoria(self, dias: int = 7):
        """Resume registros antigos de curto prazo e move para longo prazo."""
        import sqlite3, json
        from datetime import datetime, timedelta
        corte = (datetime.now() - timedelta(days=dias)).isoformat()
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute("SELECT id, context, task_type, result FROM short_term WHERE timestamp < ?", (corte,))
            antigos = cur.fetchall()
            if len(antigos) < 5:
                conn.close()
                return 0
            resumo = f"{len(antigos)} tarefas antigas comprimidas"
            tipos = {}
            for _, ctx, tt, res in antigos:
                tipos[tt] = tipos.get(tt, 0) + 1
            cur.execute("INSERT OR REPLACE INTO long_term (category, key, value, importance) VALUES (?,?,?,?)",
                        ("resumos", f"resumo_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                         json.dumps({"total": len(antigos), "tipos": tipos, "resumo": resumo}), 3))
            cur.execute("DELETE FROM short_term WHERE timestamp < ?", (corte,))
            conn.commit()
            conn.close()
            print(f"🗜️ {len(antigos)} memórias antigas comprimidas em resumo")
            return len(antigos)
        except Exception as e:
            print(f"⚠️ erro ao comprimir: {e}")
            return 0

# Instância global
memory = KaelMemory()
