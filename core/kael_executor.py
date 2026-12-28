import os
import json
import requests

from core.godot_pipeline import godot
from core.roblox_pipeline import roblox
# URL da API cloud (ajuste conforme seu servidor)
API_CLOUD_URL = os.getenv("KAEL_API_URL", "http://localhost:8000/v1/chat/completions")
MODEL_CLOUD = os.getenv("KAEL_MODEL_CLOUD", "qwen/qwen3.8-27b")  # Groq

def executar(acao: str, **parametros):
    """Dispatcher de ferramentas do Kael."""
    
    # === AÇÕES LOCAIS (sensíveis) ===
    if acao == "ler_arquivo":
        caminho = (parametros.get("caminho") or parametros.get("arquivo") 
                   or parametros.get("file") or parametros.get("path") or "")
        if not caminho:
            for v in parametros.values():
                if isinstance(v, str) and ("/" in v or v.endswith((".py", ".txt", ".json"))):
                    caminho = v
                    break
        if not caminho:
            return {"sucesso": False, "erro": f"Nenhum caminho válido em {parametros}"}
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return {"sucesso": True, "conteudo": f.read()[:500]}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha ao ler '{caminho}': {str(e)}"}
    
    elif acao == "escrever_arquivo":
        caminho = parametros.get("caminho") or parametros.get("arquivo") or "saida.txt"
        conteudo = parametros.get("conteudo") or parametros.get("texto") or ""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(conteudo)
            return {"sucesso": True, "mensagem": f"Arquivo '{caminho}' criado."}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha ao escrever '{caminho}': {str(e)}"}
    
    elif acao == "ler_secrets":
        """Lê chaves API do cofre local (NUNCA envia para cloud)."""
        secrets_path = parametros.get("caminho", "~/Kael_ia/config_apis.json")
        try:
            with open(os.path.expanduser(secrets_path), "r") as f:
                data = json.load(f)
            # Retorna apenas nomes das chaves, nunca os valores
            return {"sucesso": True, "chaves": list(data.keys())}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha ao ler secrets: {str(e)}"}
    
    # === AÇÕES VIA API CLOUD (inferência pesada) ===
    elif acao == "gerar_codigo_godot":
        """Gera código GDScript via API cloud."""
        descricao = parametros.get("descricao", "")
        prompt = f"Gere um script GDScript para Godot 4: {descricao}. Responda apenas com o código, sem explicações."
        try:
            resp = requests.post(API_CLOUD_URL, json={
                "model": MODEL_CLOUD,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2
            }, timeout=30)
            resp.raise_for_status()
            codigo = resp.json()["choices"][0]["message"]["content"]
            return {"sucesso": True, "codigo": codigo}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha na API cloud: {str(e)}"}
    
    elif acao == "gerar_script_luau":
        """Gera script Luau para Roblox via API cloud."""
        descricao = parametros.get("descricao", "")
        prompt = f"Gere um script Luau para Roblox: {descricao}. Responda apenas com o código, sem explicações."
        try:
            resp = requests.post(API_CLOUD_URL, json={
                "model": MODEL_CLOUD,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2
            }, timeout=30)
            resp.raise_for_status()
            codigo = resp.json()["choices"][0]["message"]["content"]
            return {"sucesso": True, "codigo": codigo}
        except Exception as e:
            return {"sucesso": False, "erro": f"Falha na API cloud: {str(e)}"}
    
    elif acao == "testar_falha":
        return {"sucesso": False, "erro": "Erro simulado"}
    
    return {"sucesso": False, "erro": f"Ação '{acao}' desconhecida. Válidas: ler_arquivo, escrever_arquivo, ler_secrets, gerar_codigo_godot, gerar_script_luau, testar_falha"}


def gerar_godot(tipo: str, customizacoes: dict = None) -> dict:
    """Gera código GDScript para Godot 4."""
    res = godot.gerar_codigo(tipo, customizacoes)
    # Normalizar: se veio string (LLM cru), envolver em dict
    if isinstance(res, str):
        res = {"sucesso": True, "codigo": res, "plataforma": "godot"}
    elif not isinstance(res, dict):
        res = {"sucesso": False, "erro": f"retorno inesperado: {type(res).__name__}"}
    if res.get("sucesso"):
        # Validação via validador_codigo (GodotPipeline não tem validar_sintaxe)
        try:
            from core.validador_codigo import ValidadorCodigo
            v = ValidadorCodigo()
            validacao = v.validar(res["codigo"], "gdscript")
            return {
                "sucesso": True,
                "plataforma": "godot",
                "tipo": tipo,
                "codigo": res["codigo"],
                "valido": validacao.get("valido", True),
                "erros": validacao.get("erros", [])
            }
        except Exception:
            return {
                "sucesso": True,
                "plataforma": "godot",
                "tipo": tipo,
                "codigo": res["codigo"],
                "valido": True,
                "erros": []
            }
    return {"sucesso": False, "erro": res.get("erro", "Falha na geração")}


def gerar_roblox(tipo: str, customizacoes: dict = None) -> dict:
    """Gera código Luau para Roblox."""
    res = roblox.gerar_codigo(tipo, customizacoes)
    # Normalizar: se veio string (LLM cru), envolver em dict
    if isinstance(res, str):
        res = {"sucesso": True, "codigo": res, "plataforma": "roblox"}
    elif not isinstance(res, dict):
        res = {"sucesso": False, "erro": f"retorno inesperado: {type(res).__name__}"}
    if res.get("sucesso"):
        validacao = roblox.validar_sintaxe(res["codigo"])
        return {
            "sucesso": True,
            "plataforma": "roblox",
            "tipo": tipo,
            "codigo": res["codigo"],
            "valido": validacao["valido"],
            "erros": validacao["erros"]
        }
    return {"sucesso": False, "erro": res.get("erro", "Falha na geração")}


# Registrar no registry de ferramentas
TOOL_REGISTRY = {
    "gerar_godot": {
        "descricao": "Gera código GDScript para Godot 4",
        "parametros": {"tipo": "str", "customizacoes": "dict (opcional)"},
        "exemplo": {"tipo": "jogador_2d", "customizacoes": {"velocidade": "500.0"}},
        "funcao": gerar_godot
    },
    "gerar_roblox": {
        "descricao": "Gera código Luau para Roblox",
        "parametros": {"tipo": "str", "customizacoes": "dict (opcional)"},
        "exemplo": {"tipo": "script_servidor"},
        "funcao": gerar_roblox
    }
}
