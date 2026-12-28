"""Núcleo de agente unificado do Kael.

Um único loop Pensar -> Chamar Ferramenta -> Observar com function calling
nativo (fallback JSON), catálogo único de ferramentas com guardrails e
eventos para streaming SSE.
"""
from agent.llm import LLMClient
from agent.tools import ToolCatalog, ToolSpec
from agent.loop import executar_tarefa, MAX_ITERACOES

__all__ = ["LLMClient", "ToolCatalog", "ToolSpec", "executar_tarefa", "MAX_ITERACOES"]
