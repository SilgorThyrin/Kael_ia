"""Aprendizado por reforço simples: registra quais abordagens funcionam melhor."""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
Q_TABLE_FILE = DATA_DIR / "q_table.json"

class QTable:
    """Tabela Q simplificada: mapeia (tipo_tarefa, abordagem) -> score."""
    
    def __init__(self):
        self.data = self._carregar()
    
    def _carregar(self) -> dict:
        if Q_TABLE_FILE.exists():
            try:
                raw = json.loads(Q_TABLE_FILE.read_text())
                # Reconverte dict comum em defaultdict (json.loads perde o tipo)
                return defaultdict(lambda: defaultdict(float), {
                    k: defaultdict(float, v) for k, v in raw.items()
                })
            except Exception:
                pass
        return defaultdict(lambda: defaultdict(float))
    
    def _salvar(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        Q_TABLE_FILE.write_text(json.dumps(dict(self.data), indent=2))
    
    def registrar_sucesso(self, tipo_tarefa: str, abordagem: str, reward: float = 1.0):
        """Registra que uma abordagem funcionou para um tipo de tarefa."""
        self.data[tipo_tarefa][abordagem] += reward
        self._salvar()
    
    def registrar_falha(self, tipo_tarefa: str, abordagem: str, penalty: float = -0.5):
        """Registra que uma abordagem falhou."""
        self.data[tipo_tarefa][abordagem] += penalty
        self._salvar()
    
    def melhor_abordagem(self, tipo_tarefa: str) -> str | None:
        """Retorna a melhor abordagem para um tipo de tarefa."""
        if tipo_tarefa not in self.data:
            return None
        abordagens = self.data[tipo_tarefa]
        if not abordagens:
            return None
        return max(abordagens, key=abordagens.get)
    
    def estatisticas(self) -> dict:
        """Retorna estatísticas gerais."""
        total = sum(len(v) for v in self.data.values())
        return {
            "tipos_tarefas": len(self.data),
            "total_aprendizados": total,
            "top_abordagens": {
                tipo: max(abordagens, key=abordagens.get)
                for tipo, abordagens in self.data.items()
            }
        }

def classificar_tarefa(texto: str) -> str:
    """Classifica o tipo de tarefa baseado no texto."""
    texto = texto.lower()
    if any(p in texto for p in ["crie", "criar", "faça", "fazer", "implemente"]):
        return "criar_arquivo"
    if any(p in texto for p in ["liste", "listar", "mostre", "buscar"]):
        return "listar"
    if any(p in texto for p in ["corrija", "corrigir", "conserte", "fix"]):
        return "corrigir"
    if any(p in texto for p in ["execute", "rodar", "teste"]):
        return "executar"
    return "geral"

if __name__ == "__main__":
    q = QTable()
    q.registrar_sucesso("criar_arquivo", "escrever_direto")
    q.registrar_sucesso("criar_arquivo", "escrever_direto")
    q.registrar_falha("criar_arquivo", "tentar_outro_caminho")
    print("Melhor abordagem para criar_arquivo:", q.melhor_abordagem("criar_arquivo"))
    print("Estatísticas:", json.dumps(q.estatisticas(), indent=2))
