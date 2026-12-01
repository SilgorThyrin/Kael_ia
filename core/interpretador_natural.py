import json
import requests
from core.api_manager import _load as carregar_config

def descobrir_intencao(mensagem):
    config = carregar_config()
    gemini = config.get("providers", {}).get("gemini", {})
    api_key = gemini.get("api_key")
    
    if not api_key:
        return {"acao": "conversa_geral"}

    prompt_sistema = """Você é um roteador de intenções do assistente Kael.
Analise a mensagem do usuário e retorne APENAS um JSON válido.
Ações disponíveis:
- {"acao": "listar_apis"}: quando o usuário quer ver as chaves/APIs salvas.
- {"acao": "testar_modelos"}: quando quer testar/validar as APIs ou modelos.
- {"acao": "conversa_geral"}: para qualquer outra conversa normal, perguntas gerais, etc.

Exemplos:
"Quais minhas apis?" -> {"acao": "listar_apis"}
"Mostre as chaves" -> {"acao": "listar_apis"}
"Testa os modelos pra mim" -> {"acao": "testar_modelos"}
"Groq tá funcionando?" -> {"acao": "testar_modelos"}
"Oi, quem é você?" -> {"acao": "conversa_geral"}
"Qual a capital da França?" -> {"acao": "conversa_geral"}
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": f"{prompt_sistema}\n\nMensagem: {mensagem}"}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }

    try:
        r = requests.post(url, json=payload, timeout=5)
        if r.status_code == 200:
            texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(texto)
    except Exception as e:
        print(f"Erro no interpretador: {e}")
        
    return {"acao": "conversa_geral"}
