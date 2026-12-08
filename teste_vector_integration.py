"""Teste integrado: Vector Store + React Loop."""
from core.vector_store import vector_store
from agents.react_loop import executar_tarefa_autonoma

# Adiciona contexto específico
vector_store.add_document(
    "Para criar jogos em Godot, sempre use GDScript 2.0 com tipagem forte",
    {"tipo": "tutorial", "prioridade": "alta"}
)

vector_store.add_document(
    "O Kael deve pedir confirmação antes de deletar arquivos importantes",
    {"tipo": "regra", "prioridade": "crítica"}
)

print("📚 Contexto adicionado ao Vector Store")
print(f"Total de documentos: {vector_store.stats()['total_documents']}")

# Busca contexto relevante
query = "como criar jogo godot"
resultados = vector_store.search(query, top_k=3)

print(f"\n🔍 Busca: '{query}'")
for i, (doc, score) in enumerate(resultados, 1):
    print(f"{i}. [Score: {score:.3f}] {doc['text'][:60]}...")
