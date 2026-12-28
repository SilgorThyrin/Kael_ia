"""Executor de linguagem natural — fachada de compatibilidade sobre agent/.

A execução real de tarefas vive no núcleo unificado `agent/loop.py`.
Este módulo preserva as APIs usadas por kael_autonomo.py, core/scheduler.py
e diagnósticos, delegando tudo ao mesmo loop com guardrails.
"""
from agent.loop import executar_tarefa


class NaturalLanguageExecutor:
    """API antiga (execute_task) delegando ao loop unificado do agente."""

    def __init__(self, db_path="data/kael_memory.db", objetivo: str = "", caminho_projeto: str = ""):
        # Mantém assinatura flexível para compatibilidade com chamadas antigas quebradas
        self.db_path = db_path
        self.objetivo = objetivo
        self.caminho_projeto = caminho_projeto

    def execute_task(self, task, history=None):
        res = executar_tarefa(str(task))
        if res.get("success"):
            return {"sucesso": True, "mensagem": res.get("resultado", "Concluído"),
                    "historico": res.get("historico", [])}
        return {"sucesso": False, "erro": res.get("erro", "falha desconhecida"),
                "historico": res.get("historico", [])}


def executar_tarefa_inteligente(objetivo: str, caminho_projeto: str | None = None) -> dict:
    """Usada pelo core/scheduler.py para tarefas agendadas em background."""
    contexto = f"Projeto alvo: {caminho_projeto}" if caminho_projeto else ""
    res = executar_tarefa(str(objetivo), contexto=contexto)
    return {
        "sucesso": bool(res.get("success")),
        "feedback": res.get("resultado") or res.get("erro") or "",
        "iteracoes": res.get("iteracoes", 0),
        "historico": res.get("historico", []),
    }


def processar_mensagem_natural(mensagem: str, contexto: dict = None) -> dict:
    """Compatibilidade (diagnóstico): resposta direta do LLM, sem executar ações."""
    try:
        from core.api_caller import chamar_llm
        resp = chamar_llm([{"role": "user", "content": mensagem}])
        return {"sucesso": True, "resposta": resp}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}


def executar_acao_natural(mensagem: str, contexto: dict = None) -> dict:
    """Compatibilidade: executa a mensagem como tarefa no loop unificado."""
    res = executar_tarefa(str(mensagem))
    return {"sucesso": bool(res.get("success")),
            "resposta": res.get("resultado") or res.get("erro") or ""}
