import json
import requests

class TaskPlanner:
    def __init__(self, llama_url="http://localhost:8080/v1/chat/completions", 
                 model="qwen2.5-0.5b.gguf"):
        self.llama_url = llama_url
        self.model = model

    def decompor(self, objetivo):
        # Prompt mínimo para o modelo 0.5B não travar
        prompt = f"""Divida em 2 passos simples. Responda APENAS com JSON:
{{"subtarefas": [{{"id": 1, "descricao": "passo 1", "criterio_sucesso": "ok", "depende_de": []}}]}}
Tarefa: {objetivo}"""
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        }
        
        try:
            response = requests.post(self.llama_url, json=payload, timeout=120)
            response.raise_for_status()
            res = json.loads(response.json()["choices"][0]["message"]["content"])
            if "subtarefas" not in res:
                raise ValueError("JSON sem chave subtarefas")
            return res
        except Exception as e:
            # Fallback seguro: executa a tarefa inteira de uma vez se o planner falhar
            return {
                "erro": str(e),
                "subtarefas": [{"id": 1, "descricao": objetivo, "criterio_sucesso": "concluído", "depende_de": []}]
            }

    def proxima_subtarefa(self, plano, concluidas):
        for t in plano.get("subtarefas", []):
            if t["id"] not in concluidas:
                deps = t.get("depende_de", [])
                if all(d in concluidas for d in deps):
                    return t
        return None
