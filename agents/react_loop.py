"""Loop ReAct do Kael — wrapper de compatibilidade sobre agent/loop.py.

A execução real (function calling nativo, guardrails, failure budget,
verify-first) vive no núcleo unificado `agent/`. Este módulo preserva a API
`executar(objetivo, contexto)` usada pelo chat e por scripts CLI.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.loop import executar_tarefa, MAX_ITERACOES  # noqa: E402


def _imprimir_evento(ev: dict):
    tipo = ev.get("type")
    texto = ev.get("text", "")
    prefixos = {"thinking": "💭", "tool_call": "🔧", "tool_result": "📋",
                "error": "❌", "done": "✅"}
    print(f"{prefixos.get(tipo, '•')} {texto}")


def executar(objetivo: str, contexto: str = "") -> dict:
    """Executa tarefa com o loop unificado do agente (compatível com a API antiga)."""
    print(f"\n{'=' * 50}")
    print("🤖 KAEL AUTÔNOMO")
    print(f"🎯 Objetivo: {objetivo}")
    print(f"🔄 Máximo de iterações: {MAX_ITERACOES}")
    print(f"{'=' * 50}\n")
    return executar_tarefa(objetivo, contexto=contexto, on_event=_imprimir_evento)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        objetivo = " ".join(sys.argv[1:])
    else:
        objetivo = input("🎯 Objetivo: ")
    resultado = executar(objetivo)
    print(f"\n{'=' * 50}")
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
