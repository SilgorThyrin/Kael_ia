"""Agente Planejador: Quebra solicitações complexas em tarefas atômicas antes da execução."""
from __future__ import annotations
import json
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
API_FUNCIONAL = BASE_DIR / "data" / "api_funcional.json"
CONFIG_APIS = BASE_DIR / "config_apis.json"

def obter_api_config() -> dict:
    """Retorna a primeira API funcional com chave real, ignorando case-sensitivity."""
    if not API_FUNCIONAL.exists() or not CONFIG_APIS.exists():
        return {}
    try:
        with open(API_FUNCIONAL, 'r', encoding='utf-8') as f:
            dados_funcionais = json.load(f)
            apis = dados_funcionais.get('todas_funcionais', [])
        
        with open(CONFIG_APIS, 'r', encoding='utf-8') as f:
            config = json.load(f)
            providers = config.get('providers', {})
        
        # Normaliza as chaves do config para minúsculas para garantir o match
        providers_lower = {k.lower().strip(): v for k, v in providers.items()}

        for api in apis:
            provedor = api.get('provedor', '').lower().strip()
            if provedor in providers_lower:
                api['api_key'] = providers_lower[provedor].get('api_key', '')
                return api  # Retorna a primeira que tiver a chave real
    except Exception as e:
        print(f"⚠️ Erro ao carregar config de API: {e}")
    return {}

def planejar(solicitacao: str, contexto: str = "") -> dict:
    api = obter_api_config()
    if not api or not api.get('api_key'):
        return {"erro": "Nenhuma API funcional com chave disponível. Rode testar_ias.py", "tarefas": []}
    
    prompt = f"""Você é um Arquiteto de Software Sênior. Analise a solicitação e quebre em tarefas atômicas.
SOLICITAÇÃO: {solicitacao}
CONTEXTO: {contexto or 'Nenhum'}
RESPOSTA (JSON estrito):
{{
  "objetivo": "resumo em 1 frase",
  "tarefas": [{{"id": 1, "descricao": "o que fazer", "depende_de": [], "arquivos_envolvidos": ["caminho.py"], "complexidade": "baixa|media|alta"}}],
  "riscos": ["possíveis problemas"]
}}"""
    
    try:
        url = api['base_url'].rstrip('/') + '/chat/completions'
        resp = requests.post(url, 
            headers={'Authorization': f"Bearer {api['api_key']}", 'Content-Type': 'application/json'},
            json={'model': api['modelo'], 'messages': [{'role': 'user', 'content': prompt}],
                  'temperature': 0.1, 'max_tokens': 1500, 'response_format': {'type': 'json_object'}},
            timeout=60)
        resp.raise_for_status()
        return json.loads(resp.json()['choices'][0]['message']['content'])
    except Exception as e:
        return {"erro": str(e), "tarefas": []}

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: python3 agents/planner.py 'solicitação'")
        sys.exit(1)
    print(json.dumps(planejar(sys.argv[1]), indent=2, ensure_ascii=False))
