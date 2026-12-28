"""Agendador de Tarefas Longas: background, pause/resume, notificações."""
import json
import os
import threading
import time
import uuid
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

TASKS_FILE = "data/scheduled_tasks.json"
NOTIF_FILE = "data/notifications.json"


class TaskScheduler:
    def __init__(self):
        self.tasks = self._load_tasks()
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._thread.start()

    def _load_tasks(self) -> List[Dict]:
        if not os.path.exists(TASKS_FILE):
            return []
        try:
            with open(TASKS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []

    def _save_tasks(self):
        os.makedirs(os.path.dirname(TASKS_FILE), exist_ok=True)
        with open(TASKS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=2)

    def _add_notification(self, task_id: str, message: str, level: str = "info"):
        os.makedirs(os.path.dirname(NOTIF_FILE), exist_ok=True)
        notif = {
            "id": str(uuid.uuid4()),
            "task_id": task_id,
            "message": message,
            "level": level,
            "timestamp": datetime.now().isoformat()
        }
        try:
            with open(NOTIF_FILE, 'r+', encoding='utf-8') as f:
                notifs = json.load(f)
                notifs.append(notif)
                f.seek(0)
                json.dump(notifs, f, ensure_ascii=False, indent=2)
        except Exception:
            with open(NOTIF_FILE, 'w', encoding='utf-8') as f:
                json.dump([notif], f, ensure_ascii=False, indent=2)

    def agendar(self, descricao: str, comando: str, delay_segundos: int = 0) -> Dict:
        task_id = str(uuid.uuid4())
        task = {
            "id": task_id,
            "descricao": descricao,
            "comando": comando,
            "status": "pending",
            "agendado_em": datetime.now().isoformat(),
            "inicio_em": None,
            "fim_em": None,
            "resultado": None,
            "delay_segundos": delay_segundos
        }
        with self._lock:
            self.tasks.append(task)
            self._save_tasks()
        self._add_notification(task_id, f"Tarefa agendada: {descricao}")
        return {"sucesso": True, "task_id": task_id}

    def listar(self, status: str = None) -> List[Dict]:
        with self._lock:
            if status:
                return [t for t in self.tasks if t["status"] == status]
            return list(self.tasks)

    def pausar(self, task_id: str) -> Dict:
        with self._lock:
            for t in self.tasks:
                if t["id"] == task_id and t["status"] in ("pending", "running"):
                    t["status"] = "paused"
                    self._save_tasks()
                    self._add_notification(task_id, "Tarefa pausada", "warning")
                    return {"sucesso": True}
        return {"sucesso": False, "erro": "Tarefa não encontrada ou não pode ser pausada"}

    def retomar(self, task_id: str) -> Dict:
        with self._lock:
            for t in self.tasks:
                if t["id"] == task_id and t["status"] == "paused":
                    t["status"] = "pending"
                    self._save_tasks()
                    self._add_notification(task_id, "Tarefa retomada", "info")
                    return {"sucesso": True}
        return {"sucesso": False, "erro": "Tarefa não encontrada ou não está pausada"}

    def cancelar(self, task_id: str) -> Dict:
        with self._lock:
            for i, t in enumerate(self.tasks):
                if t["id"] == task_id and t["status"] in ("pending", "paused", "running"):
                    t["status"] = "cancelled"
                    t["fim_em"] = datetime.now().isoformat()
                    self._save_tasks()
                    self._add_notification(task_id, "Tarefa cancelada", "error")
                    return {"sucesso": True}
        return {"sucesso": False, "erro": "Tarefa não encontrada ou já finalizada"}

    def _worker_loop(self):
        """Loop em background que processa tarefas pendentes."""
        while self._running:
            with self._lock:
                agora = datetime.now()
                for t in self.tasks:
                    if t["status"] == "pending":
                        # Verificar delay
                        agendado = datetime.fromisoformat(t["agendado_em"])
                        if (agora - agendado).total_seconds() >= t.get("delay_segundos", 0):
                            t["status"] = "running"
                            t["inicio_em"] = agora.isoformat()
                            self._save_tasks()
                            
                            # Simular execução (aqui entraria a chamada real ao executor do Kael)
                            time.sleep(1)  # Simula trabalho
                            
                            t["status"] = "completed"
                            t["fim_em"] = datetime.now().isoformat()
                            t["resultado"] = "Execução simulada com sucesso"
                            self._save_tasks()
                            self._add_notification(t["id"], "Tarefa concluída", "success")
            time.sleep(2)  # Polling a cada 2 segundos

    def parar(self):
        self._running = False
        self._thread.join(timeout=3)


# Instância global
_scheduler_instance = None

def get_scheduler() -> TaskScheduler:
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = TaskScheduler()
    return _scheduler_instance
