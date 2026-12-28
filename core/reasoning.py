import sqlite3
import json
import re
from datetime import datetime

class ReasoningEngine:
    def __init__(self, db_path="data/kael_memory.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_pattern TEXT,
                failure_reason TEXT,
                solution_hint TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )''')

    def get_lessons(self, task_keywords):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            query = "SELECT solution_hint FROM lessons WHERE task_pattern LIKE ? ORDER BY timestamp DESC LIMIT 3"
            cursor.execute(query, ("%" + str(task_keywords) + "%",))  # parametrizado via ?
            return [row[0] for row in cursor.fetchall()]

    def save_lesson(self, task_pattern, failure_reason, solution_hint):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (task_pattern, failure_reason, solution_hint) VALUES (?, ?, ?)",
                (task_pattern, failure_reason, solution_hint)
            )

    def build_react_prompt(self, task, history, lessons):
        lessons_text = "\n".join([f"- {l}" for l in lessons]) if lessons else "Nenhuma lição prévia."
        history_text = json.dumps(history[-2:], ensure_ascii=False) if history else "Início."
        
        return f"""[SISTEMA] Você é o Kael. Use raciocínio ReAct. Responda APENAS com JSON válido.
TAREFA: {task}
LIÇÕES (NÃO repita estes erros):
{lessons_text}
HISTÓRICO: {history_text}

FORMATO OBRIGATÓRIO:
{{
  "pensamento": "Analise o estado atual.",
  "acao": "escrever_arquivo OU ler_arquivo (NUNCA use 'concluido' antes de terminar a tarefa real)",
  "parametros": {{"caminho": "nome_do_arquivo", "conteudo": "texto_se_escrita"}}
}}"""
