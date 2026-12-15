"""Testes do agendador de tarefas."""
import sys
import unittest
import tempfile
import os
import json
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Patch dos arquivos de dados para diretório temporário
temp_dir = tempfile.mkdtemp()
TASKS_FILE = os.path.join(temp_dir, "tasks.json")
NOTIF_FILE = os.path.join(temp_dir, "notifs.json")

import core.task_scheduler as ts
ts.TASKS_FILE = TASKS_FILE
ts.NOTIF_FILE = NOTIF_FILE

class TaskSchedulerTests(unittest.TestCase):
    def setUp(self):
        # Resetar instância global para cada teste
        ts._scheduler_instance = None
        self.scheduler = ts.get_scheduler()
        # Parar o worker real para os testes não rodarem em background
        self.scheduler.parar()

    def test_agendar_e_listar(self):
        res = self.scheduler.agendar("Teste", "echo hello", delay_segundos=0)
        self.assertTrue(res["sucesso"])
        self.assertIn("task_id", res)
        
        tarefas = self.scheduler.listar()
        self.assertEqual(len(tarefas), 1)
        self.assertEqual(tarefas[0]["descricao"], "Teste")

    def test_pausar_e_retomar(self):
        res = self.scheduler.agendar("Teste Pausa", "sleep 10")
        task_id = res["task_id"]
        
        self.assertTrue(self.scheduler.pausar(task_id)["sucesso"])
        tarefas = self.scheduler.listar(status="paused")
        self.assertEqual(len(tarefas), 1)
        
        self.assertTrue(self.scheduler.retomar(task_id)["sucesso"])
        tarefas = self.scheduler.listar(status="pending")
        self.assertEqual(len(tarefas), 1)

    def test_cancelar(self):
        res = self.scheduler.agendar("Teste Cancelar", "echo cancel")
        task_id = res["task_id"]
        
        self.assertTrue(self.scheduler.cancelar(task_id)["sucesso"])
        tarefas = self.scheduler.listar(status="cancelled")
        self.assertEqual(len(tarefas), 1)

    def test_notificacoes_geradas(self):
        res = self.scheduler.agendar("Teste Notif", "echo notif")
        task_id = res["task_id"]
        self.scheduler.cancelar(task_id)
        
        # Verificar se o arquivo de notificações foi criado e tem conteúdo
        self.assertTrue(os.path.exists(NOTIF_FILE))
        with open(NOTIF_FILE, 'r', encoding='utf-8') as f:
            notifs = json.load(f)
        self.assertGreaterEqual(len(notifs), 2)  # Agendada + Cancelada

if __name__ == '__main__':
    unittest.main()
