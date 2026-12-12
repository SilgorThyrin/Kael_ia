import json
import threading
import time
import traceback
from pathlib import Path
from datetime import datetime, timedelta

class TaskScheduler:
    def __init__(self, data_file: str = "data/tarefas_agendadas.json"):
        self.data_file = Path(data_file)
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self.running = False
        self.thread = None
        self._garantir_arquivo()

    def _garantir_arquivo(self):
        if not self.data_file.exists():
            self.data_file.write_text("[]", encoding="utf-8")

    def _ler_tarefas(self) -> list:
        try:
            return json.load(open(self.data_file, "r", encoding="utf-8"))
        except Exception:
            return []

    def _salvar_tarefas(self, tarefas: list):
        json.dump(tarefas, open(self.data_file, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    def agendar(self, objetivo: str, intervalo_horas: float, projeto: str = None) -> dict:
        tarefas = self._ler_tarefas()
        nova_tarefa = {
            "id": f"task_{int(time.time())}",
            "objetivo": objetivo,
            "intervalo_horas": intervalo_horas,
            "projeto": projeto,
            "proxima_execucao": (datetime.now() + timedelta(hours=intervalo_horas)).isoformat(),
            "ativa": True,
            "historico": []
        }
        tarefas.append(nova_tarefa)
        self._salvar_tarefas(tarefas)
        return nova_tarefa

    def _executar_tarefa(self, tarefa: dict):
        print(f"🤖 [SCHEDULER] Iniciando tarefa real: {tarefa['objetivo']}")
        try:
            from core.natural_language_executor import executar_tarefa_inteligente
            
            resultado = executar_tarefa_inteligente(
                objetivo=tarefa["objetivo"],
                caminho_projeto=tarefa.get("projeto")
            )
            
            registro = {
                "data": datetime.now().isoformat(),
                "status": "concluido" if resultado.get("sucesso") else "falhou",
                "nota": resultado.get("nota", 0),
                "arquivo_salvo": resultado.get("arquivo_salvo", ""),
                "mensagem": resultado.get("feedback", "Executado em background")
            }
            
            msg_notif = f"✅ Tarefa concluída (Nota {registro['nota']}): {tarefa['objetivo']}"
            if not resultado.get("sucesso"):
                msg_notif = f"❌ Falha na tarefa: {tarefa['objetivo']} - {registro['mensagem']}"
                
        except Exception as e:
            erro_detalhado = traceback.format_exc()
            print(f"⚠️ [SCHEDULER] ERRO CRÍTICO NA TAREFA:\n{erro_detalhado}")
            registro = {"data": datetime.now().isoformat(), "status": "erro", "mensagem": str(e)}
            msg_notif = f"❌ Erro crítico na tarefa agendada: {tarefa['objetivo']} - {e}"

        # Atualiza histórico e próxima execução
        tarefa["historico"].append(registro)
        tarefa["proxima_execucao"] = (datetime.now() + timedelta(hours=tarefa["intervalo_horas"])).isoformat()
        tarefa["ativa"] = True # Reativa para o próximo ciclo
        
        # Salva notificação
        self._adicionar_notificacao(msg_notif)
        
        # Atualiza a lista no disco
        tarefas = self._ler_tarefas()
        for i, t in enumerate(tarefas):
            if t["id"] == tarefa["id"]:
                tarefas[i] = tarefa
                break
        self._salvar_tarefas(tarefas)
        print(f"✅ [SCHEDULER] Tarefa finalizada. Próxima: {tarefa['proxima_execucao']}")

    def _adicionar_notificacao(self, mensagem: str):
        notif_file = Path("data/notificacoes.json")
        try:
            notifs = json.load(open(notif_file, "r", encoding="utf-8")) if notif_file.exists() else []
            notifs.append({"id": int(time.time()), "msg": mensagem, "lida": False, "data": datetime.now().isoformat()})
            json.dump(notifs[-50:], open(notif_file, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Erro ao salvar notificação: {e}")

    def _loop_background(self):
        print("💤 [SCHEDULER] Iniciado. Verificando tarefas a cada 30s...")
        while self.running:
            try:
                tarefas = self._ler_tarefas()
                agora = datetime.now()
                for tarefa in tarefas:
                    if tarefa.get("ativa"):
                        proxima = datetime.fromisoformat(tarefa["proxima_execucao"])
                        if agora >= proxima:
                            tarefa["ativa"] = False # Evita execução duplicada
                            self._salvar_tarefas(tarefas)
                            threading.Thread(target=self._executar_tarefa, args=(tarefa,)).start()
            except Exception as e:
                print(f"⚠️ [SCHEDULER] Erro no loop: {e}")
            time.sleep(30)

    def iniciar(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._loop_background, daemon=True)
            self.thread.start()

    def parar(self):
        self.running = False

scheduler = TaskScheduler()
