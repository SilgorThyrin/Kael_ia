"""
Loop autônomo principal do Kael.
"""
import time
from core.orchestrator import orchestrator
from core.sistema_autonomo import sistema
from core.corrective_rag import corrective_rag
from core.mixture_agents import mixture

class LoopAutonomo:
    def __init__(self):
        self.ativo = False
        self.intervalo = 5  # segundos entre iterações
        self.max_iteracoes = 100
        self.iteracao_atual = 0
    
    def iniciar(self):
        """Inicia o loop autônomo."""
        print("🚀 Iniciando loop autônomo do Kael...")
        self.ativo = True
        self.iteracao_atual = 0
        
        while self.ativo and self.iteracao_atual < self.max_iteracoes:
            self.iteracao_atual += 1
            print(f"\n{'='*60}")
            print(f"🔄 Iteração {self.iteracao_atual}/{self.max_iteracoes}")
            print(f"{'='*60}")
            
            try:
                self._executar_iteracao()
            except Exception as e:
                print(f"❌ Erro na iteração: {e}")
            
            time.sleep(self.intervalo)
        
        print("\n🏁 Loop autônomo finalizado.")
    
    def parar(self):
        """Para o loop autônomo."""
        self.ativo = False
        print("⏹️ Parando loop autônomo...")
    
    
    def corrigir_erro(self, erro, linguagem="python"):
        """Busca solução no Stack Overflow."""
        sol = orchestrator.buscar_erro(erro, linguagem)
        if sol:
            return f"Solução: {sol['titulo']}\n{sol['link']}"
        return "Nenhuma solução encontrada."

    def _executar_iteracao(self):
        """Executa uma iteração do loop."""
        # Aqui você pode adicionar lógica específica
        # Por enquanto, apenas mostra status
        print("✅ Sistema autônomo ativo")
        print(f"   - Mixture of Agents: {len(mixture.apis)} APIs configuradas")
        print(f"   - Corrective RAG: limiar {corrective_rag.limiar_qualidade}")
        print(f"   - APIs Públicas: clima, finanças, jogos, Stack Overflow")

# Instância global
loop = LoopAutonomo()

if __name__ == "__main__":
    loop.iniciar()
