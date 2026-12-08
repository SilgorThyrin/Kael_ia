"""Executor de tarefas baseado em linguagem natural."""
import json
import re
from pathlib import Path
from .intent_detector import detectar_intencao, deve_ativar_autonomo

def _pre_deterministica(mensagem: str):
    """Roteamento rápido sem LLM para intents óbvios."""
    m = mensagem.lower()
    if any(k in m for k in ("qual o resultado","resultado da tarefa","o que voce fez",
            "o que você fez","como ficou","ultimo resultado","último resultado")):
        return {"intent":"gerenciar_resultado","confidence":0.95,"params":{}}
    if any(k in m for k in ("clima", "previsão", "previsao")):
        mm = re.search(r"\bem\s+([a-zà-ú\s]+)$", m)
        cidade = mm.group(1).strip() if mm else "São Paulo"
        return {"intent": "clima", "confidence": 0.95, "params": {"cidade": cidade}}
    return None


def _salvar_resultado_nl(objetivo, r):
    """Grava o resultado do loop autônomo em data/ultimo_autonomo.json."""
    try:
        import json as _j
        from pathlib import Path as _P
        from datetime import datetime as _dt
        data = _P(__file__).resolve().parent.parent / "data"
        data.mkdir(parents=True, exist_ok=True)
        payload = {
            "status": "concluido" if r.get("success") else "falhou",
            "objetivo": objetivo,
            "resultado": str(r.get("resultado") or r.get("erro") or "")[:1500],
            "iteracoes": r.get("iteracoes"),
            "timestamp": _dt.now().isoformat(),
            "origem": "nl",
        }
        (data / "ultimo_autonomo.json").write_text(_j.dumps(payload, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"⚠️ salvar resultado: {e}")


def processar_mensagem_natural(mensagem: str) -> dict:
    """Processa mensagem em linguagem natural e retorna ação recomendada."""
    
    intent = _pre_deterministica(mensagem) or detectar_intencao(mensagem)
    
    if not intent or intent.get("confidence", 0) < 0.6:
        return {
            "acao": "conversa_normal",
            "dados": {"mensagem": mensagem}
        }
    
    intent_type = intent.get("intent")
    params = intent.get("params", {})
    
    # Mapear intenções para ações
    if intent_type == "criar_codigo":
        objetivo = mensagem  # verbatim: preserva caminho e conteúdo exatos
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo {objetivo}",
                "mensagem_original": mensagem
            }
        }
    
    elif intent_type == "pesquisar":
        query = params.get("query", mensagem)
        # Tenta Wikipedia primeiro, depois Brave
        return {
            "acao": "pesquisar_web",
            "dados": {"query": query}
        }
    
    elif intent_type == "calcular":
        expressao = params.get("expressao", mensagem)
        return {
            "acao": "calcular",
            "dados": {"expressao": expressao}
        }
    
    elif intent_type == "traduzir":
        texto = params.get("texto", mensagem)
        idioma = params.get("idioma", "en")
        return {
            "acao": "traduzir",
            "dados": {"texto": texto, "idioma": idioma}
        }
    
    elif intent_type == "executar":
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo {mensagem}",
                "mensagem_original": mensagem
            }
        }
    
    elif intent_type == "analisar":
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo analisar {params.get('alvo', mensagem)}",
                "mensagem_original": mensagem
            }
        }
    
    elif intent_type == "gerenciar_git":
        operacao = params.get("operacao", "status")
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "git",
                "comando": f"/git {operacao}"
            }
        }
    
    elif intent_type == "gerenciar_resultado":
        return {"acao":"executar_plugin","dados":{"plugin":"resultado","comando":"/resultado"}}

    elif intent_type == "gerenciar_backup":
        operacao = params.get("operacao") or ("criar" if any(k in mensagem.lower() for k in ("faça","faca","criar","gerar","novo")) else "listar")
        if operacao == "list":
            operacao = "listar"
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "backup",
                "comando": f"/backup {operacao}"
            }
        }
    
    elif intent_type == "gerar_imagem":
        prompt = params.get("prompt", mensagem)
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "imagem",
                "comando": f"/img {prompt}"
            }
        }
    
    elif intent_type == "clima":
        cidade = params.get("cidade", "São Paulo")
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "clima_real",
                "comando": f"/clima {cidade}"
            }
        }
    
    elif intent_type == "lembrete":
        texto = params.get("texto", mensagem)
        tempo = params.get("tempo", "30")
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "lembrete",
                "comando": f"/lembrete {tempo} {texto}"
            }
        }
    
    elif intent_type in ("corrigir_codigo", "atualizar_codigo", "refatorar"):
        return {
            "acao": "ativar_autonomo",
            "dados": {"comando": f"/autonomo {mensagem}", "mensagem_original": mensagem}
        }

    elif intent_type == "gerar_resumo":
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo resumir {mensagem}",
                "mensagem_original": mensagem
            }
        }
    
    else:
        return {
            "acao": "conversa_normal",
            "dados": {"mensagem": mensagem}
        }

def executar_acao_natural(acao_info: dict) -> str:
    """Executa a ação determinada pelo processador de linguagem natural."""
    
    acao = acao_info.get("acao")
    dados = acao_info.get("dados", {})
    
    if acao == "conversa_normal":
        return None  # Deixa o fluxo normal continuar
    
    elif acao == "ativar_autonomo":
        comando = dados.get("comando")
        msg_original = dados.get("mensagem_original", "")
        
        # Importa e executa o comando autônomo
        import threading
        objetivo = comando.replace("/autonomo ", "")
        def _bg():
            try:
                from agents.react_loop import executar
                _r = executar(objetivo)
                _salvar_resultado_nl(objetivo, _r)
            except Exception as e:
                print(f"⚠️ NL autônomo: {e}")
                _salvar_resultado_nl(objetivo, {"success": False, "erro": str(e)})
        threading.Thread(target=_bg, daemon=True).start()
        return f"🤖 Entendi que você quer: {msg_original}\n\n⏳ Executando em segundo plano. Pergunte o resultado em instantes."
    
    elif acao == "executar_plugin":
        plugin = dados.get("plugin")
        comando = dados.get("comando")
        
        try:
            import importlib
            modulo_plugin = importlib.import_module(f"plugins.plugin_{plugin}")
            if modulo_plugin and hasattr(modulo_plugin, 'handler'):
                # Extrai args do comando
                partes = comando.split()
                cmd = partes[0] if partes else comando
                args = partes[1:] if len(partes) > 1 else []
                
                resultado = modulo_plugin.handler(cmd, args)
                return f"🔌 Executei automaticamente: {comando}\n\n{resultado}"
        except Exception as e:
            return f"❌ Erro ao executar plugin: {e}"
    
    elif acao == "calcular":
        expressao = dados.get("expressao")
        try:
            from plugins.plugin_calculadora import handler
            resultado = handler("/calc", [expressao])
            return resultado
        except Exception as e:
            return f"❌ Erro no cálculo: {e}"
    
    elif acao == "traduzir":
        texto = dados.get("texto")
        idioma = dados.get("idioma", "en")
        try:
            from plugins.plugin_tradutor_real import handler
            resultado = handler("/traduzir", [texto, "auto", idioma])
            return resultado
        except Exception as e:
            return f"❌ Erro na tradução: {e}"
    
    elif acao == "pesquisar_web":
        query = dados.get("query")
        try:
            from plugins.plugin_pesquisa_wikipedia import handler
            resultado = handler("/wiki", [query])
            return f"🔍 Pesquisei sobre: {query}\n\n{resultado}"
        except Exception as e:
            return f"❌ Erro na pesquisa: {e}"
    
    return None

if __name__ == "__main__":
    testes = [
        "crie um jogo da velha em Python",
        "pesquise sobre Python asyncio",
        "quanto é 15 * 7 + 3",
        "traduza hello world para português",
        "qual a previsão do tempo em São Paulo"
    ]
    
    for teste in testes:
        print(f"\n{'='*60}")
        print(f"Mensagem: {teste}")
        acao = processar_mensagem_natural(teste)
        print(f"Ação: {json.dumps(acao, indent=2, ensure_ascii=False)}")
