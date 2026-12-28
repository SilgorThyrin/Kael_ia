import json
import sys
from core.task_planner import TaskPlanner
from core.natural_language_executor import NaturalLanguageExecutor

class KaelAutonomo:
    def __init__(self):
        self.planner = TaskPlanner()
        self.executor = NaturalLanguageExecutor()
        self.max_iteracoes = 5

    def run(self, objetivo: str):
        print(f"🎯 Objetivo: {objetivo}\n")
        
        # 1. Planejamento
        print("🧠 Planejando subtarefas...")
        plano = self.planner.decompor(objetivo)
        
        if "erro" in plano:
            print(f"❌ Falha no planejamento: {plano['erro']}")
            return False
            
        subtarefas = plano.get("subtarefas", [])
        concluidas = []
        
        print(f"✅ {len(subtarefas)} subtarefas geradas.\n")

        # 2. Loop de Execução
        for i in range(self.max_iteracoes):
            proxima = self.planner.proxima_subtarefa(plano, concluidas)
            
            if not proxima:
                print("🏁 Todas as subtarefas concluídas com sucesso!")
                return True

            print(f"▶️ Iteração {i+1}: {proxima['descricao']}")
            
            # Executa a subtarefa usando o executor ReAct
            resultado = self.executor.execute_task(
                task=f"Execute: {proxima['descricao']}. Critério de sucesso: {proxima['criterio_sucesso']}",
                history=[]
            )
            
            if resultado.get("sucesso"):
                print(f"  ✅ Sucesso: {resultado.get('mensagem') or 'Concluído'}")
                concluidas.append(proxima["id"])
            else:
                print(f"  ❌ Falha: {resultado.get('erro')}")
                print("  💡 Kael aprendeu com o erro e tentará ajustar na próxima iteração.")
                # Não adiciona a concluidas, o loop tentará de novo ou falhará no max_iteracoes

        print("\n⚠️ Limite de iterações atingido. Tarefa incompleta.")
        return False

if __name__ == "__main__":
    objetivo = sys.argv[1] if len(sys.argv) > 1 else "Leia o arquivo core/reasoning.py e diga quantas linhas tem"
    kael = KaelAutonomo()
    kael.run(objetivo)
