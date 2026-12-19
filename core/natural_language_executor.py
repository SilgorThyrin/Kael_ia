import json
import re
import requests
from .reasoning import ReasoningEngine

class NaturalLanguageExecutor:
    def __init__(self, db_path="data/kael_memory.db"):
        self.reasoning = ReasoningEngine(db_path)
        self.llama_url = "http://localhost:8080/v1/chat/completions"
        self.model = "qwen2.5-0.5b.gguf"
        self.tools = self._load_tools()

    def _load_tools(self):
        """Carrega o dispatcher real de ferramentas do Kael."""
        tools = {}
        try:
            from core import kael_executor
            tools["dispatch"] = kael_executor.executar
        except ImportError:
            pass
        return tools

    def _sanitize_query(self, query):
        return re.sub(r'[^a-zA-Z0-9\s]', ' ', query)

    def execute_task(self, task, history=None):
        history = history or []
        keywords = self._sanitize_query(task)
        lessons = self.reasoning.get_lessons(keywords)
        prompt = self.reasoning.build_react_prompt(task, history, lessons)
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        }
        
        try:
            response = requests.post(self.llama_url, json=payload, timeout=60)
            response.raise_for_status()
            result_json = response.json()["choices"][0]["message"]["content"]
            plan = json.loads(result_json)
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha no LLM: {str(e)}"}

        acao = plan.get("acao", "")
        parametros = plan.get("parametros", {})
        resultado_ferramenta = self._run_tool(acao, parametros)
        
        # Aprendizado automático: salva lição se falhar
        if not resultado_ferramenta.get("sucesso"):
            falha = str(resultado_ferramenta.get("erro", "Desconhecido"))
            hint = f"Falha em '{acao}': {falha}. Dica: {plan.get('reflexao', '')}"
            self.reasoning.save_lesson(keywords, falha, hint)
            
        history.append({"plan": plan, "resultado": resultado_ferramenta})
        return resultado_ferramenta

    def _run_tool(self, acao, parametros):
        """Despacha a ação para o kael_executor com validação estrita."""
        if "dispatch" in self.tools:
            try:
                # Chama o dispatcher passando o nome da ação e os parâmetros
                res = self.tools["dispatch"](acao=acao, **parametros)
                if isinstance(res, dict) and "sucesso" in res:
                    return res
                return {"sucesso": True, "dados": res}
            except Exception as e:
                return {"sucesso": False, "erro": str(e)}
        
        return {"sucesso": False, "erro": f"Módulo kael_executor não carregado."}

# --- COMPATIBILIDADE WINDOWS / STUB DE SEGURANÇA ---
def processar_mensagem_natural(mensagem: str, contexto: dict = None) -> dict:
    """Stub de compatibilidade para evitar crash de importação no Windows."""
    return {
        "sucesso": True,
        "acao": "chat_normal",
        "mensagem": mensagem,
        "observacao": "Processado via fallback de compatibilidade"
    }



# --- STUBS DE COMPATIBILIDADE WINDOWS (CHAMADA REAL AO LLM) ---
def processar_mensagem_natural(mensagem: str, contexto: dict = None) -> dict:
    try:
        from core.api_caller import chamar_llm
        resp = chamar_llm([{"role": "user", "content": mensagem}])
        return {"sucesso": True, "resposta": resp}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def executar_acao_natural(mensagem: str, contexto: dict = None) -> dict:
    try:
        from core.api_caller import chamar_llm
        resp = chamar_llm([{"role": "user", "content": f"Execute: {mensagem}"}])
        return {"sucesso": True, "resposta": resp}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
    return {"sucesso": True, "acao": "executar", "mensagem": mensagem}
