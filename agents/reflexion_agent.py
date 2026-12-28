"""Agente Reflexion: Analisa erros de validação e gera uma tentativa corrigida."""
from __future__ import annotations
import json
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
API_FUNCIONAL = BASE_DIR / "data" / "api_funcional.json"
CONFIG_APIS = BASE_DIR / "config_apis.json"

def obter_api_config() -> dict:
    """Retorna a primeira API funcional com chave real (mesma lógica do planner)."""
    if not API_FUNCIONAL.exists() or not CONFIG_APIS.exists():
        return {}
    try:
        with open(API_FUNCIONAL, 'r', encoding='utf-8') as f:
            apis = json.load(f).get('todas_funcionais', [])
        with open(CONFIG_APIS, 'r', encoding='utf-8') as f:
            providers = json.load(f).get('providers', {})
        providers_lower = {k.lower().strip(): v for k, v in providers.items()}
        for api in apis:
            provedor = api.get('provedor', '').lower().strip()
            if provedor in providers_lower:
                api['api_key'] = providers_lower[provedor].get('api_key', '')
                return api
    except Exception:
        pass
    return {}

def refletir_e_corrigir(codigo_original: str, erro_validacao: str, objetivo_original: str) -> dict:
    """
    Analisa o erro e gera uma versão corrigida do código.
    Retorna: {"pensamento_reflexivo": str, "codigo_corrigido": str, "sucesso_estimado": bool}
    """
    api = obter_api_config()
    if not api or not api.get('api_key'):
        return {"erro": "Nenhuma API funcional disponível"}
    
    prompt = f"""Você é um Engenheiro de Software Sênior fazendo uma revisão pós-falha (Reflexion).
OBJETIVO ORIGINAL: {objetivo_original}
CÓDIGO QUE FALHOU:
```python
{codigo_original[:2000]}
```
ERRO DE VALIDAÇÃO RECEBIDO:
{erro_validacao}

TAREFA:
1. Pense em voz alta: Por que esse erro ocorreu? O que está faltando ou sobrando?
2. Forneça o código Python/Luau COMPLETO e CORRIGIDO.

RESPOSTA (JSON estrito):
{{
  "pensamento_reflexivo": "análise concisa do erro e da solução",
  "codigo_corrigido": "o código completo corrigido",
  "sucesso_estimado": true
}}"""
    
    try:
        url = api['base_url'].rstrip('/') + '/chat/completions'
        resp = requests.post(url, 
            headers={'Authorization': f"Bearer {api['api_key']}", 'Content-Type': 'application/json'},
            json={'model': api['modelo'], 'messages': [{'role': 'user', 'content': prompt}],
                  'temperature': 0.1, 'max_tokens': 2000, 'response_format': {'type': 'json_object'}},
            timeout=60)
        resp.raise_for_status()
        return json.loads(resp.json()['choices'][0]['message']['content'])
    except Exception as e:
        return {"erro": str(e)}

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Uso: python3 agents/reflexion_agent.py 'código' 'erro'")
        sys.exit(1)
    resultado = refletir_e_corrigir(sys.argv[1], sys.argv[2], "Correção automática")
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
