#!/usr/bin/env python3
"""Implementa sistema de memória persistente no Kael"""
import shutil
from pathlib import Path
import subprocess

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
        self.db_path.parent.mkdir(exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Inicializa o banco de dados"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    categoria TEXT NOT NULL,
                    chave TEXT NOT NULL,
                    valor TEXT NOT NULL,
                    tags TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(categoria, chave)
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_categoria 
                ON memories(categoria)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_chave 
                ON memories(chave)
            """)
            conn.commit()
    
    def lembrar(self, categoria: str, chave: str, valor: Any, 
                tags: Optional[List[str]] = None) -> bool:
        """
        Armazena uma informação na memória.
        
        Args:
            categoria: Categoria da memória (ex: "preferencias", "contexto")
            chave: Chave única dentro da categoria
            valor: Valor a ser armazenado (convertido para JSON)
            tags: Lista opcional de tags para facilitar busca
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                valor_json = json.dumps(valor, ensure_ascii=False)
                tags_str = json.dumps(tags or [], ensure_ascii=False)
                
                conn.execute("""
                    INSERT OR REPLACE INTO memories 
                    (categoria, chave, valor, tags, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                """, (categoria, chave, valor_json, tags_str, 
                      datetime.now().isoformat()))
                conn.commit()
                return True
        except Exception as e:
            print(f"⚠️ Erro ao lembrar: {e}")
            return False
    
    def recuperar(self, categoria: str, chave: str) -> Optional[Any]:
        """
        Recupera uma informação da memória.
        
        Args:
            categoria: Categoria da memória
            chave: Chave única dentro da categoria
        
        Returns:
            O valor armazenado ou None se não encontrado
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT valor FROM memories 
                    WHERE categoria = ? AND chave = ?
                """, (categoria, chave))
                result = cursor.fetchone()
                if result:
                    return json.loads(result[0])
                return None
        except Exception as e:
            print(f"⚠️ Erro ao recuperar: {e}")
            return None
    
    def buscar_por_tag(self, tag: str) -> List[Dict[str, Any]]:
        """
        Busca todas as memórias que contêm uma tag específica.
        
        Args:
            tag: Tag para buscar
        
        Returns:
            Lista de dicionários com categoria, chave, valor e timestamp
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT categoria, chave, valor, tags, timestamp 
                    FROM memories 
                    WHERE tags LIKE ?
                    ORDER BY timestamp DESC
                """, (f'%"{tag}"%',))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        'categoria': row[0],
                        'chave': row[1],
                        'valor': json.loads(row[2]),
                        'tags': json.loads(row[3]),
                        'timestamp': row[4]
                    })
                return results
        except Exception as e:
            print(f"⚠️ Erro ao buscar por tag: {e}")
            return []
    
    def listar_categoria(self, categoria: str) -> List[Dict[str, Any]]:
        """
        Lista todas as memórias de uma categoria.
        
        Args:
            categoria: Categoria para listar
        
        Returns:
            Lista de dicionários com chave, valor e timestamp
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT chave, valor, tags, timestamp 
                    FROM memories 
                    WHERE categoria = ?
                    ORDER BY timestamp DESC
                """, (categoria,))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        'chave': row[0],
                        'valor': json.loads(row[1]),
                        'tags': json.loads(row[2]),
                        'timestamp': row[3]
                    })
                return results
        except Exception as e:
            print(f"⚠️ Erro ao listar categoria: {e}")
            return []
    
    def esquecer(self, categoria: str, chave: str) -> bool:
        """
        Remove uma informação da memória.
        
        Args:
            categoria: Categoria da memória
            chave: Chave única dentro da categoria
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    DELETE FROM memories 
                    WHERE categoria = ? AND chave = ?
                """, (categoria, chave))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"⚠️ Erro ao esquecer: {e}")
            return False

# Instância global
memory = KaelMemory()
'''
    
    # Cria o arquivo
    output_path = Path("core/kael_memory.py")
    output_path.write_text(codigo, encoding='utf-8')
    
    # Valida sintaxe
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(output_path)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Erro de sintaxe em kael_memory.py:")
        print(result.stderr)
        output_path.unlink()
        return False
    
    print("✅ Módulo core/kael_memory.py criado com sucesso")
    return True

def integrar_com_executor():
    """Integra memória com o executor de tarefas"""
    executor_path = Path("core/natural_language_executor.py")
    
    # Backup
    backup_path = Path("core/natural_language_executor.py.backup-memoria")
    shutil.copy2(executor_path, backup_path)
    
    # Lê o conteúdo atual
    content = executor_path.read_text(encoding='utf-8')
    
    # Adiciona import no topo
    if "from core.kael_memory import memory" not in content:
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('from core.notificador import'):
                lines.insert(i + 1, "from core.kael_memory import memory")
                break
        content = '\n'.join(lines)
    
    # Adiciona contexto de memória na função gerar_solucao
    if "# Contexto da memória" not in content:
        # Encontra a função gerar_solucao
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'def gerar_solucao(' in line:
                # Adiciona contexto após a docstring
                for j in range(i + 1, min(i + 10, len(lines))):
                    if '"""' in lines[j] and j > i + 1:
                        # Insere após a docstring
                        context_code = '''
    # Contexto da memória
    try:
        contexto_memoria = memory.listar_categoria("contexto_projeto")
        if contexto_memoria:
            print(f"📚 Usando {len(contexto_memoria)} itens de memória como contexto")
    except Exception as e:
        print(f"⚠️ Erro ao carregar contexto da memória: {e}")
'''
                        lines.insert(j + 1, context_code)
                        break
                break
        content = '\n'.join(lines)
    
    # Adiciona salvamento após sucesso
    if "memory.lembrar('tarefas_concluidas'" not in content:
        # Encontra onde o resultado é retornado
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'return {' in line and '"sucesso"' in line:
                # Insere antes do return
                memory_code = '''
    # Salva na memória se foi sucesso
    if resultado.get("sucesso"):
        try:
            memory.lembrar(
                "tarefas_concluidas",
                objetivo[:50],  # Limita tamanho da chave
                {
                    "objetivo": objetivo,
                    "nota": resultado.get("nota"),
                    "arquivo": resultado.get("arquivo_salvo"),
                    "timestamp": datetime.now().isoformat()
                },
                tags=["tarefa", "concluida"]
            )
        except Exception as e:
            print(f"⚠️ Erro ao salvar na memória: {e}")
'''
                lines.insert(i, memory_code)
                break
        content = '\n'.join(lines)
    
    # Salva o arquivo modificado
    executor_path.write_text(content, encoding='utf-8')
    
    # Valida sintaxe
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(executor_path)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Erro de sintaxe após integração:")
        print(result.stderr)
        # Restaura backup
        shutil.copy2(backup_path, executor_path)
        return False
    
    print("✅ Memória integrada com executor de tarefas")
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("Implementando Sistema de Memória Persistente")
    print("=" * 60)
    
    if not criar_modulo_memoria():
        print("❌ Falha ao criar módulo de memória")
        exit(1)
    
    if not integrar_com_executor():
        print("❌ Falha ao integrar com executor")
        exit(1)
    
    print("\n" + "=" * 60)
    print("✅ Sistema de memória implementado com sucesso!")
    print("=" * 60)
