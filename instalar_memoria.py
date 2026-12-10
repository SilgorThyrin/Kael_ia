#!/usr/bin/env python3
"""Instala o módulo de memória persistente no Kael"""

import os
import sys
from pathlib import Path

def criar_modulo_memoria():
    """Cria o módulo core/kael_memory.py"""
    
    codigo = '''"""Sistema de memória persistente do Kael"""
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

# Instância global
memory = KaelMemory()
'''
    
    # Cria o diretório core se não existir
    Path('core').mkdir(exist_ok=True)
    
    # Escreve o arquivo
    with open('core/kael_memory.py', 'w', encoding='utf-8') as f:
        f.write(codigo)
    
    print("✅ Módulo core/kael_memory.py criado com sucesso!")
    return True

def integrar_com_executor():
    """Integra a memória com o executor de tarefas"""
    
    executor_path = Path('core/natural_language_executor.py')
    if not executor_path.exists():
        print(f"❌ Arquivo {executor_path} não encontrado!")
        return False
    
    # Backup
    backup_path = executor_path.with_suffix('.py.backup-memoria')
    backup_path.write_text(executor_path.read_text(encoding='utf-8'), encoding='utf-8')
    print(f"📦 Backup criado: {backup_path.name}")
    
    # Lê o conteúdo
    content = executor_path.read_text(encoding='utf-8')
    
    # Adiciona import da memória no topo
    if 'from core.kael_memory import memory' not in content:
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('import ') or line.startswith('from '):
                continue
            else:
                lines.insert(i, 'from core.kael_memory import memory')
                lines.insert(i + 1, 'from datetime import datetime')
                break
        content = '\n'.join(lines)
    
    # Adiciona salvamento automático após cada tarefa bem-sucedida
    # Procura pela função executar_tarefa_inteligente
    if 'memory.add_short_term' not in content:
        # Encontra onde o resultado é retornado
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'return {' in line and '"sucesso"' in line:
                # Insere código de salvamento antes do return
                indent = '    '
                memory_code = f'''
{indent}# Salva na memória de curto prazo
{indent}if resultado.get("sucesso"):
{indent}    memory.add_short_term(
{indent}        context=objetivo,
{indent}        task_type="tarefa_inteligente",
{indent}        result=resultado.get("resultado", ""),
{indent}        metadata={{
{indent}            "nota": resultado.get("nota"),
{indent}            "tentativas": resultado.get("tentativas"),
{indent}            "arquivo": resultado.get("arquivo_salvo"),
{indent}            "timestamp": datetime.now().isoformat()
{indent}        }}
{indent}    )
'''
                lines.insert(i, memory_code)
                break
        content = '\n'.join(lines)
    
    # Salva
    executor_path.write_text(content, encoding='utf-8')
    print("✅ Executor integrado com sistema de memória!")
    
    # Valida sintaxe
    import subprocess
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(executor_path)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Erro de sintaxe: {result.stderr}")
        # Restaura backup
        executor_path.write_text(backup_path.read_text(encoding='utf-8'), encoding='utf-8')
        return False
    
    return True

if __name__ == '__main__':
    print("=" * 60)
    print("Instalando Sistema de Memória Persistente")
    print("=" * 60)
    
    success = True
    
    if not criar_modulo_memoria():
        success = False
    
    if not integrar_com_executor():
        success = False
    
    if success:
        print("\n✅ Sistema de memória instalado com sucesso!")
        print("\nTeste com:")
        print("  python3 -c \"from core.kael_memory import memory; print('OK')\"")
    else:
        print("\n❌ Falha na instalação. Verifique os erros acima.")
