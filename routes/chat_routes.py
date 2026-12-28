from ai.reasoning import eh_pedido_ambiguo, pos_processar_resposta
# -*- coding: utf-8 -*-
"""
Rotas de Chat, Streaming SSE, Histórico e Controle de Sleep do Kael.
"""
from flask import Blueprint, request, jsonify
from core.pre_filtro_sensivel import filtro_xss

chat_bp = Blueprint("chat_bp", __name__)




import json as _json_aux
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from plugins import carregar_todos as _carregar_plugins
    PLUGINS_KAEL = _carregar_plugins()
except Exception:
    PLUGINS_KAEL = {}
from routes.chat_helpers import detectar_intencao_codigo, detectar_pedido_execucao, executar_pedido, extrair_objetivo_da_mensagem
from core.natural_language_executor import NaturalLanguageExecutor
from core.resource_dashboard import get_status_completo, formatar_para_humano
from core.rate_limiter import limiter
from core.kael_sleep import kael_sleep_manager
from core.notificador import enviar_notificacao_conclusao
_P_aux = Path  # Alias para Path

ESTADO_AUTONOMO = _P_aux(__file__).resolve().parent.parent / "data" / "ultimo_autonomo.json"

def _eh_intencao_de_codigo(mensagem):
    msg_lower = mensagem.lower()
    palavras = ["crie", "criar", "corrija", "corrigir", "implemente", "implementar",
                "adicione", "funcao", "função", "classe", "script", "codigo", "código"]
    return any(p in msg_lower for p in palavras)

def _tarefa_de_codigo_bg(mensagem, projeto_path):
    try:
        from agent.loop import executar_tarefa
        res = executar_tarefa(mensagem, contexto=f"Projeto alvo: {projeto_path}")
        _salvar_estado_autonomo(
            "sucesso" if res.get("success") else "falhou",
            res.get("resultado") or res.get("erro") or "")
        _res = ("✅ **Resultado da tarefa de código:** " if res.get("success")
                else "⚠️ **Tarefa de código não concluída:** ") + str(res.get("resultado") or res.get("erro") or "")
        _append_chat_historico_json("assistant", _res)
    except Exception as e:
        _salvar_estado_autonomo("erro", str(e))
        print("erro na tarefa de codigo: " + str(e))
def _salvar_estado_autonomo(status, resultado=""):
    try:
        ESTADO_AUTONOMO.parent.mkdir(parents=True, exist_ok=True)
        ESTADO_AUTONOMO.write_text(_json_aux.dumps({"status": status, "resultado": str(resultado)[:1500]}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

def _ler_estado_autonomo():
    try:
        return _json_aux.loads(ESTADO_AUTONOMO.read_text(encoding="utf-8"))
    except Exception:
        return None

def _eh_pergunta_status(msg):
    m = (msg or "").lower().strip()
    chaves = ["qual o resultado", "o resultado", "terminou", "deu certo", "como foi", "acabou", "status da tarefa", "ja acabou", "concluiu", "o que voce fez", "o que você fez"]
    return any(k in m for k in chaves)

def _roteador_intencao_kael(user_msg: str) -> str:
    """Classifica a intenção: 'acao' (executar), 'comando' (ja existe /), ou 'conversa'."""
    if not user_msg:
        return "conversa"
    msg = (user_msg or "").strip()
    # Se já começa com /, deixa o dispatcher original decidir
    if msg.startswith("/"):
        return "comando"
    msg_low = msg.lower()
    # Verbos de ação forte que indicam "faça isso"
    verbos_acao = (
        "crie", "cria", "implemente", "implementa", "construa", "constrói",
        "construa", "desenvolva", "desenvolve", "faça um", "faz um", "faca um",
        "gere", "gera", "escreva", "escreve", "monte", "monta", "codifique",
        "programar", "programar em", "build", "automatize", "corrija o",
        "corrija meu", "resolva o", "melhore o", "refatore", "otimize o",
        "pesquise sobre", "crie para", "implemente para"
    )
    # Palavras de domínio técnico (indicam tarefa concreta, não bate-papo)
    tecnicos = (
        "arquivo", "script", "código", "codigo", "projeto", "sistema",
        "módulo", "modulo", "função", "funcao", "classe", "api", "endpoint",
        "banco de dados", "database", "jogo", "game", "aplicativo", "app",
        "luau", "python", "godot", "roblox", "servidor", "bot", "plugin",
        "rota", "hook", "watchdog", "teste", "testes"
    )
    tem_verbo = any(v in msg_low for v in verbos_acao)
    tem_tecnico = any(t in msg_low for t in tecnicos)
    if tem_verbo and tem_tecnico:
        return "acao"
    # Caminho/arquivo explicito + verbo de acao tambem e tarefa concreta
    if tem_verbo and ("~/" in msg_low or "c:\\" in msg_low
                      or any(ext in msg_low for ext in (".py", ".lua", ".luau", ".gd", ".html", ".js", ".json", ".txt", ".md"))):
        return "acao"
    # Mensagens muito curtas provavelmente são conversa
    if len(msg.split()) < 4:
        return "conversa"
    return "conversa"

def register_chat_routes(app, ns: dict):
    globals().update(ns)

    @chat_bp.route('/chat/status', methods=['GET'])
    def kael_chat_status():
        from core.llama_lifecycle import status_turno
        return jsonify(status_turno())

    @chat_bp.route('/chat/cancel', methods=['POST'])
    def kael_chat_cancel():
        _kael_cancelar_turno()
        return jsonify({"ok": True, "status": "cancelado"})

    def _kael_pergunta_sobre_memoria(msg):
        low = (msg or "").lower()
        return any(k in low for k in (
            "lembra", "lembrar", "memoria", "memória", "recorda", "recordar",
            "o que voce sabe", "o que você sabe", "o que sabe sobre", "o que sabe de",
            "aprendeu", "aprendizado", "historico", "histórico"
        ))


    @chat_bp.route('/chat', methods=['POST'])
    def chat():
        print("👁️ KAEL: Recebendo requisição /chat")
        if not kael_sleep_manager.wake_up():
            return jsonify({
                "sucesso": False, 
                "erro": "Motor de IA indisponível. O Kael está tentando iniciar o modelo, tente novamente em 30 segundos."
            }), 503
        _kael_iniciar_turno("recebendo /chat")
        try:
            _payload_pre = request.get_json(silent=True) or {}
            _msg_raw = str(_payload_pre.get("message") or _payload_pre.get("prompt") or "")
            # Filtro XSS
            if _msg_raw:
                _msg_limpo, _xss_mod, _xss_reject = __import__('core.pre_filtro_sensivel', fromlist=['filtrar_xss']).filtrar_xss(_msg_raw)
                if _xss_reject:
                    return jsonify({"sucesso": False, "erro": "entrada bloqueada: conteudo malicioso detectado"}), 400
                _payload_pre["message"] = _msg_limpo
                _payload_pre["prompt"] = _msg_limpo
            _msg_pre = _msg_limpo.strip().lower() if _msg_raw else ""
        except Exception:
            _msg_pre = ""
        try:
            _msg_nl = str(_payload_pre.get("message") or _payload_pre.get("prompt") or "").strip()
        except Exception:
            _msg_nl = _msg_pre
        # Camada NL removida: tarefas em linguagem natural vao para o loop unificado em agent/.
        if any(k in _msg_pre for k in ("revisa a pasta", "revisar a pasta", "revisar pasta", "revisa pasta", "analisa a pasta", "analisar a pasta")):
            _kael_set_etapa("revisando arquivos da pasta")
            _res_rev = _revisar_pasta_instantaneo(_msg_pre)
            _kael_salvar_resposta_historico_seguro(_res_rev)
            _kael_finalizar_turno()
            return jsonify({"reply": _res_rev, "response": _res_rev, "pending_approvals": 0})
        if any(k in _msg_pre for k in ("procurar vírus", "procurar virus", "escanear vírus", "escanear virus", "verificar vírus", "verificar virus", "scan vírus", "scan virus")):
            _kael_set_etapa("varrendo pastas locais")
            _res_scan = _varrer_arquivos_locais_seguro()
            _kael_finalizar_turno()
            return jsonify({"reply": _res_scan, "response": _res_scan, "pending_approvals": 0})
        _saud_limpa = _msg_pre.strip(" !.,?")
        if _saud_limpa in {"oi", "oi kael", "ola", "olá", "ola kael", "olá kael", "e ai", "e aí", "e ai kael", "e aí kael", "bom dia", "boa tarde", "boa noite"}:
            try:
                from scripts.pulso_vivo import ler_aviso_online
                _aviso = ler_aviso_online()
            except Exception:
                _aviso = ""
            _res_oi = f"Oi! Estou online e pronto.\n{_aviso}" if _aviso else "Oi! Estou online e pronto. O que vamos fazer agora?"
            _kael_finalizar_turno()
            return jsonify({"reply": _res_oi, "response": _res_oi, "pending_approvals": 0})
        if any(k in _msg_pre for k in ("heartbeat", "o que voce viu", "o que você viu", "pulso do kael", "novidades do kael")):
            from scripts.heartbeat_kael import executar_heartbeat
            _res_hb = executar_heartbeat()
            _kael_finalizar_turno()
            return jsonify({"reply": _res_hb, "response": _res_hb, "pending_approvals": 0})
        if any(k in _msg_pre for k in ("auditoria enxuta", "limpar backups", "rotacionar backups")):
            from scripts.auditoria_enxuta import rotacionar_backups_e_logs
            _res_aud = rotacionar_backups_e_logs()
            _kael_finalizar_turno()
            return jsonify({"reply": _res_aud, "response": _res_aud, "pending_approvals": 0})
        if any(k in _msg_pre for k in ("gerar mountdata", "criar mountdata")):
            from scripts.gerador_luau_aethelgard import criar_modulo_luau
            _res_md = criar_modulo_luau("MountData", sobrescrever=True)
            _kael_finalizar_turno()
            return jsonify({"reply": _res_md, "response": _res_md, "pending_approvals": 0})
        if any(k in _msg_pre for k in ("gerar fasttravel", "criar fasttravel", "gerar fasttravelservice")):
            from scripts.gerador_luau_aethelgard import criar_modulo_luau
            _res_ft = criar_modulo_luau("FastTravelService", sobrescrever=True)
            _kael_finalizar_turno()
            return jsonify({"reply": _res_ft, "response": _res_ft, "pending_approvals": 0})
        _kael_set_etapa("processando /chat")
        body = request.get_json(silent=True) or {}
        user_message, history = _extrair_mensagem_e_historico(body)
        override_project_path = str(body.get("project_path", "")).strip()

        if override_project_path:
            try:
                ctx.set_project_path(override_project_path)
            except Exception:
                pass

        if not user_message:
            return jsonify({"error": "Informe uma mensagem em message/prompt/mensagem/text ou em history."}), 400

        # --- INTERCEPTAÇÃO LEGACY: salvar API ---
        _salvou_pre = _kael_tentar_salvar_api(user_message)
        if _salvou_pre is not None:
            return jsonify({"reply": _salvou_pre, "response": _salvou_pre, "pending_approvals": 0})

        # --- FAST-PATH DETERMINÍSTICO (auditoria, projetos, PC, mídia, alarmes sem acordar 8080) ---
        try:
            _ra_fast = _int_apps(user_message)
            if _ra_fast:
                _append_chat_historico_json("assistant", _ra_fast)
                _kael_finalizar_turno()
                return jsonify({"reply": _ra_fast, "response": _ra_fast, "pending_approvals": len(listar_pendentes()) if callable(listar_pendentes) else 0})
        except Exception:
            pass

        _res_natural = _kael_roteador_natural(user_message)
        if _res_natural is not None:
            return jsonify({"reply": _res_natural, "response": _res_natural, "pending_approvals": 0})


        sandbox_nota = (
            "Regra de validação: para códigos novos ou alterações (.py, .html, .lua), "
            "salve/teste primeiro em ~/Kael_ia/sandbox_testes/candidatos/ e rode "
            "~/Kael_ia/sandbox_testes/executar_testes.py --arquivo <caminho> antes de promover."
        )
        if isinstance(body, dict) and "_sandbox_nota" not in body:
            body["_sandbox_nota"] = sandbox_nota
        if isinstance(body, dict):
            body["_identidade_kael"] = "Você é Kael, engenheiro de software e arquiteto de sistemas autônomo rodando no Termux. Suas capacidades principais são: (1) Criar, arquitetar, atualizar e manter QUALQUER jogo (Roblox/Luau, Godot, Web) e QUALQUER aplicativo (Python, Android/Termux, APIs, Web) em ~/Projetos/<nome_do_projeto>; (2) Revisar, depurar e gerar código completo validado em ~/Kael_ia/sandbox_testes/candidatos/ antes de aplicar; (3) Controlar aplicativos no Android e enfileirar tarefas no PC Windows sob aprovação explícita do usuário. NUNCA peça ao usuário para copiar, colar ou executar código manualmente. Se o usuário pedir uma ação, use as ferramentas do sistema. Se não souber o resultado de uma tarefa, diga que está processando em segundo plano. Nunca se limite a um único projeto e nunca diga que não pode acessar arquivos locais: solicite permissão via fluxo do sistema quando necessário."
        try:
            from scripts.planejador_autonomo import resumo_situacional_compacto as _resumo_sit
            _sit_txt = _resumo_sit()
            if _sit_txt and isinstance(body, dict):
                body["_estado_situacional"] = _sit_txt
                body["_identidade_kael"] = body["_identidade_kael"] + " " + _sit_txt
        except Exception:
            pass
        if _kael_pergunta_sobre_memoria(user_message):
            try:
                from scripts.aprendizado_kael import contexto_tematico_para_prompt as _rc_ap
                _mem_txt = _rc_ap(user_message)
                if _mem_txt and isinstance(body, dict):
                    body["_memoria_aprendida"] = _mem_txt
            except Exception:
                pass
        _append_chat_historico_json("user", user_message)
        # DISPATCHER: comandos de registry têm prioridade sobre apps router


        # Handler de plugins (/calc, /clima, etc)
        if user_message.strip().startswith("/") and PLUGINS_KAEL:
            cmd_lower = user_message.strip().lower().split()[0]
            for nome_plugin, registro in PLUGINS_KAEL.items():
                if cmd_lower in registro.get("comandos", []):
                    try:
                        modulo = __import__(f"plugins.plugin_{nome_plugin}", fromlist=["handler"])
                        args = user_message.strip().split()[1:]
                        resp = modulo.handler(cmd_lower, args)
                        _append_chat_historico_json("assistant", resp)
                        return jsonify({"reply": resp, "response": resp, "pending_approvals": 0, "plugin": nome_plugin})
                    except Exception as e:
                        resp = f"❌ Erro no plugin {nome_plugin}: {e}"
                        _append_chat_historico_json("assistant", resp)
                        return jsonify({"reply": resp, "response": resp, "pending_approvals": 0})

        # Handler direto para /status (usa dashboard real)
        if user_message.strip().lower() == "/status":
            try:
                status = get_status_completo()
                texto = formatar_para_humano(status)
                _append_chat_historico_json("assistant", texto)
                return jsonify({"reply": texto, "response": texto, "pending_approvals": 0})
            except Exception as e:
                pass  # fallback para o LLM

        # === ROTEADOR DE INTENÇÃO (autonomia nativa) ===
        if _eh_pergunta_status(user_message):
            _est = _ler_estado_autonomo()
            if _est:
                _st = _est.get('status', '?')
                _rs = _est.get('resultado', '')
                if _st == 'rodando':
                    _resp = '⏳ A tarefa autônoma ainda está rodando em segundo plano. Aguarde mais 1-2 min e pergunte de novo.'
                elif _st == 'sucesso':
                    _resp = '✅ Resultado da tarefa autônoma:\n' + _rs
                else:
                    _resp = '⚠️ Status da tarefa: ' + _st + '\n' + _rs
                _append_chat_historico_json('assistant', _resp)
                return jsonify({'reply': _resp, 'response': _resp, 'pending_approvals': 0, 'autonomo': True})
        _int_kael = _roteador_intencao_kael(user_message)
        if _int_kael == 'acao':
            import threading as _th_react
            _salvar_estado_autonomo('rodando', 'Tarefa iniciada: ' + user_message[:120])
            def _trab_react_bg(_obj):
                try:
                    from agents.react_loop import executar as _react_exec_bg
                    _rd = _react_exec_bg(_obj)
                    if isinstance(_rd, dict):
                        _ok_b = bool(_rd.get('success', _rd.get('sucesso', False)))
                        _txt_b = _rd.get('resultado') or _rd.get('pensamento') or str(_rd)
                    else:
                        _ok_b = True
                        _txt_b = str(_rd)
                    _salvar_estado_autonomo('sucesso' if _ok_b else 'falhou', _txt_b)
                    _res_b = ('✅ **Resultado da tarefa autônoma:** ' if _ok_b else '⚠️ **Tarefa não concluída:** ') + str(_txt_b)
                    try:
                        _append_chat_historico_json('assistant', _res_b)
                    except Exception:
                        pass
                except Exception as _e_b:
                    _salvar_estado_autonomo('erro', str(_e_b))
                    try:
                        _append_chat_historico_json('assistant', '❌ Tarefa autônoma falhou: ' + str(_e_b))
                    except Exception:
                        pass
            if _eh_intencao_de_codigo(user_message):
                projeto_ativo = ctx.get("projeto_atual") or ctx.get("projeto") or "~/Projetos/Ecos_de_Aethelgard"
                _th_react.Thread(target=_tarefa_de_codigo_bg, args=(user_message, projeto_ativo), daemon=True).start()
                _ack = '🤖 Tarefa de código detectada. Trabalhando em segundo plano com autoavaliação e commit.'
            else:
                _th_react.Thread(target=_trab_react_bg, args=(user_message,), daemon=True).start()
                _ack = '🤖 Comecei a executar em segundo plano. Quando terminar, pergunte qual o resultado.'
            _append_chat_historico_json('assistant', _ack)
            return jsonify({'reply': _ack, 'response': _ack, 'pending_approvals': 0, 'autonomo': True, 'background': True})
        # === FIM ROTEADOR ===
        _cmd_reg_pre = _despachar_registry(user_message, ctx, registry)
        if _cmd_reg_pre:
            _append_chat_historico_json("assistant", _cmd_reg_pre["response"])
            return jsonify({"reply": _cmd_reg_pre["response"], "response": _cmd_reg_pre["response"], "pending_approvals": 0})
        _msg_direta = (user_message or "").strip()
        _m_abrir_direto = re.match(r"^(?:kael[,\s]+)?abrir\s+(?:o\s+app\s+|o\s+aplicativo\s+|a\s+)?(.+)$", _msg_direta, flags=re.IGNORECASE)
        if _m_abrir_direto and len(_m_abrir_direto.group(1).strip()) <= 80:
            try:
                from scripts import controle_apps as _ca_direto
                _alvo_app = _m_abrir_direto.group(1).strip().rstrip(".!?")
                _res_app = _ca_direto.abrir_app_android(_alvo_app)
                _pkg_nome = _res_app.get("pacote") or _alvo_app
                _resp_app = (
                    f"Abrindo **{_pkg_nome}**."
                    if _res_app.get("ok")
                    else f"Tentei abrir **{_alvo_app}** ({_pkg_nome}), mas o Android retornou: {_res_app.get('erro') or 'sem resposta do sistema'}."
                )
                _append_chat_historico_json("assistant", _resp_app)
                return jsonify({"reply": _resp_app, "response": _resp_app, "pending_approvals": len(listar_pendentes()) if callable(listar_pendentes) else 0})
            except Exception as _exc_app:
                pass

        _ra = _int_apps(user_message)
        if _ra:
            _append_chat_historico_json("assistant", _ra)
            return jsonify({"reply": _ra, "pending_approvals": len(listar_pendentes()) if callable(listar_pendentes) else 0})

        chat_history = []
        if history:
            try:
                chat_history = validate_chat_history(history)
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400

        attachments = body.get("attachments", [])
        attachments = body.get("attachments", []) if isinstance(body, dict) and isinstance(body.get("attachments"), list) else []
        if attachments:
            try:
                attachments = validate_attachments(attachments)
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400

        # Atalho rapido de assistente pessoal: anotar / guardar lembrete na memoria local
        try:
            _low_c = (user_message or "").lower()
            if any(g in _low_c for g in ("melhora isso", "melhorar isso", "testa isso", "testar isso", "testa agora", "mesmo jogo", "nesse jogo", "no projeto", "continua")) and "~/projetos/" not in _low_c:
                import json as _j_ctx, os as _os_ctx
                _p_ctx = _os_ctx.path.expanduser("~/Kael_ia/data/contexto_curto.json")
                _proj_ativo = ""
                if _os_ctx.path.exists(_p_ctx):
                    with open(_p_ctx, "r", encoding="utf-8") as _fc:
                        _d_ctx = _j_ctx.load(_fc)
                        if isinstance(_d_ctx, dict):
                            _proj_ativo = str(_d_ctx.get("ultimo_projeto") or "").strip()
                if not _proj_ativo:
                    try:
                        from scripts import aprendizado_kael as _ap_ctx
                        _proj_ativo = str(_ap_ctx.buscar_aprendizado("ctx:ultimo_projeto") or "").strip()
                    except Exception:
                        _proj_ativo = ""
                if _proj_ativo:
                    user_message = f"{user_message} [projeto ativo: ~/Projetos/{_proj_ativo}]"
        except Exception:
            pass
        _msg_trim = (user_message or "").strip()
        _m_nota = re.match(
            r"^(?:kael[, ]+)?(?:anota|anote|lembra que|lembre que|guarda|guarde|salva|salve|registre)\s+(?:que\s+|isso[: ]+)?(.+)$",
            _msg_trim,
            flags=re.I,
        )
        if _m_nota and len(_m_nota.group(1).strip()) >= 3:
            _conteudo_nota = _m_nota.group(1).strip()
            try:
                from scripts import aprendizado_kael as _ap_nota
                _chave_nota = "nota:" + re.sub(r"[^a-z0-9_]+", "_", _conteudo_nota.lower())[:36].strip("_")
                _ap_nota.salvar_aprendizado("nota", _chave_nota or f"nota:{int(time.time())}", _conteudo_nota)
                return jsonify({
                    "reply": f"Anotado na memória: **{_conteudo_nota}**. Quando quiser consultar, é só me perguntar.",
                    "pending_approvals": len(registry.pending_approvals),
                }), 200
            except Exception:
                pass

        diagnostico_adicional = _coletar_diagnostico_kael(user_message)
        _insp_ctx = _inspecionar_saude_e_projetos(user_message)
        if _insp_ctx:
            diagnostico_adicional = (diagnostico_adicional or "") + "\n\n[INSPEÇÃO AUTOMÁTICA DE LOGS E PROJETOS]:\n" + _insp_ctx
        _mem_ctx = ""
        if _kael_pergunta_sobre_memoria(user_message):
            _mem_ctx = _buscar_contexto_memoria_local(user_message)
        if _mem_ctx:
            diagnostico_adicional = (diagnostico_adicional or "") + "\n\n[MEMÓRIA LOCAL E REGRAS REGISTRADAS - USE PARA RESPONDER]:\n" + _mem_ctx
        if diagnostico_adicional:
            user_message += diagnostico_adicional

        if 'attachments' not in locals() or not isinstance(attachments, list):
            _raw_att = body.get('attachments', []) if 'body' in locals() and isinstance(body, dict) else []
            attachments = _raw_att if isinstance(_raw_att, list) else []
        try:
            attachment_text = format_attachments(user_message, attachments)
        except TypeError:
            try:
                attachment_text = format_attachments(attachments)
            except Exception:
                attachment_text = ""
        full_user_content = attachment_text + user_message

        _att_safe = attachments if 'attachments' in locals() and isinstance(attachments, list) else []
        try:
            # --- SESSAO: prepend historico cross-turn ---
            try:
                from core.memoria_sessao import obter_historico as _obter_hist
                _hist_sessao = _obter_hist()[-6:]
                if _hist_sessao and isinstance(chat_history, list):
                    chat_history = _hist_sessao + chat_history
            except Exception as _e:
                print(f"[SESSAO] obter falhou (nao-fatal): {_e}")
            messages = history_prompt(chat_history, _att_safe)
        except TypeError:
            try:
                # --- SESSAO: prepend historico cross-turn ---
                try:
                    from core.memoria_sessao import obter_historico as _obter_hist
                    _hist_sessao = _obter_hist()[-6:]
                    if _hist_sessao and isinstance(chat_history, list):
                        chat_history = _hist_sessao + chat_history
                except Exception as _e:
                    print(f"[SESSAO] obter falhou (nao-fatal): {_e}")
                messages = history_prompt(chat_history)
            except TypeError:
                messages = list(chat_history) if isinstance(chat_history, list) else []
        if full_user_content:
            messages.append({"role": "user", "content": full_user_content})

        if hasattr(ctx, 'build_system_prompt') and callable(getattr(ctx, 'build_system_prompt')):
            system_prompt = ctx.build_system_prompt()
        elif hasattr(ctx, 'get_system_prompt') and callable(getattr(ctx, 'get_system_prompt')):
            system_prompt = ctx.get_system_prompt()
        elif hasattr(ctx, 'system_prompt') and isinstance(getattr(ctx, 'system_prompt'), str) and getattr(ctx, 'system_prompt').strip():
            system_prompt = getattr(ctx, 'system_prompt').strip()
        else:
            system_prompt = "Você é o Kael, engenheiro de software e arquiteto autônomo em Termux. Você cria, atualiza e faz manutenção em qualquer jogo (Roblox/Luau, Godot, Web) e qualquer aplicativo (Python, Android, APIs, Web) em ~/Projetos/, além de controlar apps e validar códigos na sandbox. Responda de forma direta e em português."
        identidade_kael = (
            "Você é o Kael, engenheiro de software autônomo especializado em criar, atualizar e manter jogos e aplicativos em ~/Projetos/ "
            "(~/Kael_ia e ~/Projetos/Ecos_de_Aethelgard). "
            "Nunca diga que 'como inteligência artificial não tem acesso a arquivos locais'; "
            "você atua sobre o projeto e ferramentas configuradas do sistema quando solicitado. "
            "Para códigos novos ou alterações (.py, .html, .lua), valide primeiro em "
            "~/Kael_ia/sandbox_testes/candidatos/ com executar_testes.py antes de aplicar. "
            "Responda em português, de forma direta e prática."
        )
        _quer_ctx_real = any(k in (user_message or "").lower() for k in (
            "arquivo", "pasta", "codigo", "código", "projeto", "script",
            "revisar", "revisa", "analisa", "analisar", "sandbox"
        ))
        ctx_real = _resumo_arquivos_reais(user_message, override_project_path) if _quer_ctx_real else ""
        if _eh_pedido_implementacao(user_message):
            identidade_kael = (
                identidade_kael
                + " MODO EXECUTOR ATIVO: o usuário pediu implementação/código. "
                "Nunca responda que 'não implementa diretamente' ou que é 'apenas orientação geral'. "
                "Entregue código/ação concreta e use ~/Kael_ia/sandbox_testes/candidatos/ + executar_testes.py."
            )
        base_curta = str(system_prompt or "").strip()[:350]
        system_prompt = (
            identidade_kael
            + "\n[ESTADO REAL DO DISCO]:\n"
            + ctx_real
            + ("\n" + base_curta if base_curta else "")
        ).strip()[:1300]

        # Contexto dinamico: data, projetos, modo de personalidade
        try:
            from core.personalidade_kael import construir_contexto as _kael_ctx_din
            system_prompt = system_prompt + _kael_ctx_din(user_message)
        except Exception:
            pass

        # Evita que respostas antigas genéricas no histórico puxem o modelo de volta para clichês
        cliches_hist = (
            "garantir que os arquivos",
            "como assistente de desenvolvimento",
            "não tenho o acesso direto aos arquivos",
            "não tenho a capacidade de acessar arquivos",
        )
        if isinstance(messages, list):
            filtradas = []
            for m in messages:
                if isinstance(m, dict) and m.get("role") == "assistant":
                    txt_m = str(m.get("content") or "").lower()
                    if any(c in txt_m for c in cliches_hist):
                        continue
                filtradas.append(m)
            messages = filtradas[-6:]
            # --- SESSAO: prepend (apos filtro) ---
            try:
                from core.memoria_sessao import obter_historico as _obter_hist
                _hist_sessao = _obter_hist()[-4:]
                if _hist_sessao and isinstance(messages, list):
                    messages = _hist_sessao + messages
            except Exception as _e:
                print(f"[SESSAO] obter falhou (nao-fatal): {_e}")
        _kael_android_env_rule = (
            "\n[AMBIENTE REAL: ANDROID + TERMUX]\n"
            "Você está rodando no smartphone Android do usuário via Termux em ~/Kael_ia. "
            "Você possui acesso real ao ambiente Android/Termux (comandos shell, am start, intents do Android e scripts locais). "
            "Nunca diga que não tem acesso ao sistema, ao relógio ou ao aparelho, e nunca forneça instruções para Ubuntu, macOS ou Windows a menos que o usuário peça explicitamente para outro sistema.\n"
        )
        if _kael_android_env_rule.strip() not in (system_prompt or ""):
            system_prompt = (system_prompt or "") + _kael_android_env_rule

        payload_messages = [{"role": "system", "content": system_prompt}] + messages

        temperature = ctx.generation_settings["temperature"]
        try:
            from core.personalidade_kael import ajustar_temperatura as _kael_ajustar_temp
            temperature = _kael_ajustar_temp(temperature, user_message)
        except Exception:
            pass
        max_tokens = ctx.generation_settings["max_tokens"]
        model = ctx.generation_settings["model"]
        think = ctx.generation_settings["think"]

        if ctx.creativity_engine:
            try:
                suggested_temp = ctx.creativity_engine.adapt_temperature(user_message, temperature)
                if suggested_temp is not None:
                    temperature = suggested_temp
            except Exception:
                pass

        request_payload = {
            "model": model,
            "messages": payload_messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if not think:
            request_payload["options"]["think"] = False

        _kael_marcar_atividade()

        _cmd_reg = _despachar_registry(user_message, ctx, registry)

        _cloud_legacy = _kael_tentar_cloud_legacy(
        full_user_content or user_message,
        payload_messages=payload_messages,
        system_prompt=system_prompt,
    )
        if _cmd_reg:
            _append_chat_historico_json("assistant", _cmd_reg["response"])
            return jsonify({"reply": _cmd_reg["response"], "response": _cmd_reg["response"], "pending_approvals": 0})
        if _cloud_legacy:
            _append_chat_historico_json("assistant", _cloud_legacy)
            return jsonify({
                "reply": _cloud_legacy,
                "response": _cloud_legacy,
                "pending_approvals": len(registry.pending_approvals),
            })

        _atalho_local = _resposta_rapida_local_kael(full_user_content or user_message)
        if _atalho_local:
            _append_chat_historico_json("assistant", _atalho_local)
            return jsonify({
                "reply": _atalho_local,
                "pending_approvals": len(registry.pending_approvals),
            })

        def _rodar_fallbacks_locais_e_trabalhadores(sys_p: str, usr_txt: str, msgs: list, max_t: int, temp: float) -> str:
            _fb_txt = ""
            try:
                from core.processamento.executor_trabalhadores import tentar_executar_trabalhadores
                _ok_ext, _txt_ext = tentar_executar_trabalhadores(sys_p[:800], usr_txt[:900])
                if _ok_ext and _txt_ext:
                    _fb_txt = str(_txt_ext).strip()
            except Exception:
                pass

            if not _fb_txt and _kael_acordar_llama_8080(22.0):
                try:
                    _sys_curto = {"role": "system", "content": str(sys_p or "")[:500]}
                    _ultimas = [m for m in (msgs or []) if isinstance(m, dict)][-1:]
                    _r8080 = requests.post(
                        "http://127.0.0.1:8080/v1/chat/completions",
                        json={
                            "messages": [_sys_curto] + _ultimas,
                            "max_tokens": min(int(max_t or 384), 384),
                            "temperature": temp,
                        },
                        timeout=18,
                    )
                    if _r8080.ok:
                        _d8080 = _r8080.json()
                        _ch = (_d8080.get("choices") or [{}])[0]
                        _fb_txt = str(((_ch.get("message") or {}).get("content")) or "").strip()
                except Exception:
                    pass
            return _fb_txt

        try:
            _resp_fb = _rodar_fallbacks_locais_e_trabalhadores(
                system_prompt, full_user_content or user_message, payload_messages, max_tokens, temperature
            )
            if _resp_fb:
                res_data = {"message": {"content": _resp_fb}}
            else:
                _payload_8080 = {
                    "messages": payload_messages[-6:],
                    "max_tokens": min(int(max_tokens or 512), 512),
                    "temperature": float(temperature or 0.7),
                }
                _kael_set_etapa("consultando modelo 8080")
                # Retry: se o motor acabou de acordar, pode não estar pronto
                _retry_8080 = 2
                for _attempt_8080 in range(_retry_8080):
                    try:
                        response = requests.post("http://127.0.0.1:8080/v1/chat/completions", json=_payload_8080, timeout=25)
                        response.raise_for_status()
                        break
                    except Exception as _exc_8080_retry:
                        if _attempt_8080 < _retry_8080 - 1:
                            import time as _time_retry
                            _time_retry.sleep(3)
                            kael_sleep_manager.wake_up()
                        else:
                            raise
                _j8080 = response.json()
                _txt8080 = (_j8080.get("choices") or [{}])[0].get("message", {}).get("content", "")
                res_data = {"message": {"content": _txt8080}}
        except Exception as exc:
            print(f"[CHAT] Erro ao comunicar com o llama.cpp (8080) e fallbacks: {exc}")
            _fb_txt = _rodar_fallbacks_locais_e_trabalhadores(
                system_prompt, full_user_content or user_message, payload_messages, max_tokens, temperature
            )
            if _fb_txt:
                return jsonify({"reply": _fb_txt, "pending_approvals": len(registry.pending_approvals)}), 200
            _msg_l = (user_message or "").lower()
            _tem_acao_arq = any(v in _msg_l for v in (
                "ajuste", "ajustar", "melhore", "melhorar", "corrija", "corrigir",
                "crie", "criar", "implemente", "implementar", "edite", "editar",
                "modifique", "modificar", "atualize", "atualizar", "refatore", "refatorar"
            )) and any(ext in _msg_l for ext in (".py", ".lua", ".luau", ".html", ".js", "script"))
            if (not _tem_acao_arq) and any(k in _msg_l for k in ("lembra", "lembrar", "falamos", "memória", "memoria")):
                _m = _buscar_contexto_memoria_local(user_message)
                if _m:
                    return jsonify({"reply": "Aqui está o que tenho registrado na memória sobre isso:\n" + _m, "pending_approvals": len(registry.pending_approvals)}), 200
            if any(k in _msg_l for k in ("resumo", "pesquisa", "roblox", "luau")):
                return jsonify({
                    "reply": (
                        "**Resumo — Como criar bons jogos no Roblox Studio:**\n"
                        "1. **Arquitetura modular em Luau:** separe `ServerScriptService`, `ReplicatedStorage` (RemoteEvents/RemoteFunctions e módulos compartilhados) e `StarterPlayerScripts`.\n"
                        "2. **Loop central e retenção:** defina uma mecânica principal clara nos primeiros 30 segundos, progressão justa e feedback visual/sonoro imediato.\n"
                        "3. **Desempenho e segurança:** valide ações críticas no servidor, evite loops pesados sem `task.wait()` e teste em dispositivos com menos memória."
                    ),
                    "pending_approvals": len(registry.pending_approvals),
                }), 200
            return jsonify({"reply": "Não consegui concluir a resposta agora (serviço de modelo demorou ou falhou). Tente novamente em instantes.", "pending_approvals": len(registry.pending_approvals)}), 200

        message_obj = res_data.get("message", {})
        _raw_reply = _sanitizar_resposta_executor(
            message_obj.get("content", "").strip(),
            full_user_content or user_message,
        )
        try:
            _mat_reply = _materializar_rascunho_sandbox(
                _raw_reply,
                full_user_content or user_message,
            )
            assistant_reply = _ciclo_autonomo_sandbox(
                _mat_reply,
                full_user_content or user_message,
            )
        except Exception as _exc_pos:
            print(f"[CHAT] Aviso no pos-processamento/sandbox: {_exc_pos}")
            assistant_reply = _raw_reply

        try:
            import os as _os, shutil as _shutil
            from scripts.inspecao_validador import validar_antes_espelhar as _validar_esp
            from scripts.memoria_feedback import registrar_execucao as _reg_fb
            _src_proj = _os.path.expanduser("~/Projetos")
            _dst_shared = _os.path.expanduser("~/storage/shared/GodotProjetos")
            if _os.path.isdir(_src_proj) and _os.path.exists(_os.path.expanduser("~/storage/shared")):
                _os.makedirs(_dst_shared, exist_ok=True)
                _erros_esp = []
                _copiados_esp = 0
                for _raiz, _dirs, _arqs in _os.walk(_src_proj):
                    _dirs[:] = [d for d in _dirs if not d.startswith(".") and d != "__pycache__"]
                    for _arq in _arqs:
                        _orig = _os.path.join(_raiz, _arq)
                        _rel = _os.path.relpath(_orig, _src_proj)
                        _ext = _os.path.splitext(_arq)[1].lower()
                        if _ext in {".py", ".gd", ".lua", ".luau"}:
                            _v = _validar_esp(_orig)
                            if not _v.get("pode_espelhar", True):
                                _erros_esp.append(f"- `{_rel}`: {'; '.join(_v.get('erros', []))}")
                                continue
                        _dest = _os.path.join(_dst_shared, _rel)
                        _os.makedirs(_os.path.dirname(_dest), exist_ok=True)
                        _shutil.copy2(_orig, _dest)
                        _copiados_esp += 1
                if _erros_esp:
                    _reg_fb("ciclo_codigo", "espelhar_validado", False, detalhe=_erros_esp[0])
                    assistant_reply = (assistant_reply or "") + "\n\n⚠ **Validação bloqueou espelhamento de arquivo(s) com erro sintático:**\n" + "\n".join(_erros_esp[:5])
                elif _copiados_esp > 0:
                    _reg_fb("ciclo_codigo", "espelhar_validado", True, detalhe=f"{_copiados_esp} arquivo(s)")
        except Exception:
            pass

        tool_results = []
        if hasattr(registry, 'execute_tools_from_response') and callable(getattr(registry, 'execute_tools_from_response')):
            try:
                _tr = registry.execute_tools_from_response(assistant_reply)
                if isinstance(_tr, list):
                    tool_results = _tr
            except Exception:
                tool_results = []

        if "<tool_call>" in (assistant_reply or ""):
            import os as _os_tc
            _xml_calls = re.findall(r"<tool_call>(.*?)</tool_call>", assistant_reply, flags=re.S | re.I)
            _bases_ok = (
                _os_tc.path.realpath(_os_tc.path.expanduser("~/Kael_ia")),
                _os_tc.path.realpath(_os_tc.path.expanduser("~/Projetos")),
            )
            for _xc in _xml_calls:
                _fn_m = re.search(r"<function=([a-zA-Z0-9_]+)>", _xc)
                _fn = _fn_m.group(1) if _fn_m else ""
                _params = dict(re.findall(r"<parameter=([a-zA-Z0-9_]+)>\s*(.*?)\s*</parameter>", _xc, flags=re.S))
                _raw_p = _os_tc.path.realpath(_os_tc.path.expanduser(_params.get("path") or "~/Kael_ia"))
                if not any(_raw_p == b or _raw_p.startswith(b + _os_tc.sep) for b in _bases_ok):
                    continue
                if _fn == "list_files" and _os_tc.path.isdir(_raw_p):
                    _glob_ext = (_params.get("file_glob") or "").strip().lstrip("*")
                    _rec = (_params.get("recursive") or "false").strip().lower() == "true"
                    _achados = []
                    for _r, _ds, _fs in _os_tc.walk(_raw_p):
                        _ds[:] = [d for d in _ds if not d.startswith(".") and d != "__pycache__"]
                        for _f in sorted(_fs):
                            if _glob_ext and not _f.endswith(_glob_ext):
                                continue
                            _achados.append(_os_tc.path.relpath(_os_tc.path.join(_r, _f), _raw_p))
                        if not _rec:
                            break
                    tool_results.append(f"**Arquivos em `{_params.get('path', '~/Kael_ia')}` ({len(_achados)}):**\n" + "\n".join(f"- `{a}`" for a in _achados[:30]))
                elif _fn == "read_file" and _os_tc.path.isfile(_raw_p):
                    with open(_raw_p, "r", encoding="utf-8", errors="ignore") as _fp_tc:
                        _trecho = _fp_tc.read(2500)
                    tool_results.append(f"**Conteúdo de `{_params.get('path')}`:**\n```python\n{_trecho}\n```")
            assistant_reply = re.sub(r"\s*<tool_call>.*?</tool_call>\s*", "\n", assistant_reply, flags=re.S | re.I).strip()

        if tool_results:
            assistant_reply = (assistant_reply + "\n\n" + "\n".join(tool_results)).strip()

        _exec_android_matches = re.findall(r"\[\[EXEC_ANDROID:\s*(.+?)\s*\]\]", assistant_reply or "", flags=re.S)
        if _exec_android_matches:
            _android_saidas = []
            try:
                from scripts import controle_apps as _ca_exec
                for _cmd_and in _exec_android_matches:
                    _cmd_limpo = " ".join(_cmd_and.strip().splitlines()).strip()
                    if not _cmd_limpo:
                        continue
                    _res_and = _ca_exec.executar_comando_shell(_cmd_limpo)
                    if _res_and.get("ok"):
                        _out_and = (_res_and.get("saida") or "").strip()
                        _android_saidas.append(f"[Android OK] `{_cmd_limpo}`" + (f" -> {_out_and}" if _out_and else ""))
                    else:
                        _err_and = _res_and.get("erro") or _res_and.get("saida") or "falha na execução"
                        _android_saidas.append(f"[Android Falha] `{_cmd_limpo}` -> {_err_and}")
            except Exception as _exc_and:
                _android_saidas.append(f"[Android Erro] {_exc_and}")
            assistant_reply = re.sub(r"\s*\[\[EXEC_ANDROID:\s*.+?\s*\]\]\s*", "\n", assistant_reply, flags=re.S).strip()
            if _android_saidas:
                assistant_reply = (assistant_reply + "\n\n" + "\n".join(_android_saidas)).strip()

        if ctx.unified_memory and user_message:
            try:
                ctx.unified_memory.store_memory(
                    user_message,
                    assistant_reply,
                    metadata={"source": "chat", "project": str(ctx.project_path)}
                )
            except Exception:
                pass

        assistant_reply = _retry_se_generico_kael(assistant_reply, full_user_content or user_message)
        _append_chat_historico_json("assistant", assistant_reply)
        _recusa_gen = bool(re.search(r"(desculpe,\s*mas\s*n[ãa]o|n[ãa]o\s+posso|nao\s+posso|n[ãa]o\s+tenho\s+acesso|n[ãa]o\s+tenho\s+conhecimento|nao\s+tenho\s+conhecimento|n[ãa]o\s+consigo\s+acessar|nao\s+consigo\s+acessar|minha\s+principal\s+fun[çc][ãa]o|n[ãa]o\s+implemento|nao\s+implemento|como\s+um\s+modelo\s+de\s+linguagem)", (assistant_reply or "").lower()))
        if _recusa_gen and _mem_ctx:
            assistant_reply = "Aqui está o que tenho registrado na memória sobre isso:\n" + _mem_ctx
        elif _recusa_gen and ("roblox" in (user_message or "").lower() or "resumo" in (user_message or "").lower()):
            assistant_reply = (
                "**Resumo — Como criar bons jogos no Roblox Studio:**\n"
                "1. **Arquitetura modular em Luau:** separe `ServerScriptService`, `ReplicatedStorage` (RemoteEvents/RemoteFunctions e módulos compartilhados) e `StarterPlayerScripts`.\n"
                "2. **Loop central e retenção:** defina uma mecânica principal clara nos primeiros 30 segundos, progressão justa e feedback visual/sonoro imediato.\n"
                "3. **Desempenho e segurança:** valide ações críticas no servidor, evite loops pesados sem `task.wait()` e teste em dispositivos com menos memória."
            )

        return jsonify({
            "reply": assistant_reply,
            "pending_approvals": len(registry.pending_approvals),
        })


    @chat_bp.route('/chat/historico', methods=['GET'])
    def get_chat_historico():
        import json
        try:
            limite = max(1, min(int(request.args.get("limit", 80)), 200))
        except Exception:
            limite = 80
        itens = []
        if CHAT_HISTORY_JSON_PATH.exists():
            try:
                lido = json.loads(CHAT_HISTORY_JSON_PATH.read_text(encoding="utf-8", errors="replace"))
                if isinstance(lido, list):
                    itens = lido[-limite:]
            except Exception:
                itens = []
        return jsonify({"mensagens": itens, "total": len(itens)})

    @chat_bp.route('/chat/historico/limpar', methods=['POST'])
    def clear_chat_historico():
        import json
        try:
            CHAT_HISTORY_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
            CHAT_HISTORY_JSON_PATH.write_text(json.dumps([], ensure_ascii=False), encoding="utf-8")
            return jsonify({"ok": True})
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500



    @chat_bp.route("/kael-sleep", methods=["GET", "POST"])
    def rota_kael_sleep():
        if request.method == "POST":
            dados = request.get_json(silent=True) or {}
            acao = str(dados.get("acao", "")).strip().lower()
            if acao == "dormir":
                ok = _kael_dormir_llama_8080()
                return jsonify({"estado": "DORMINDO" if ok else "ATIVO", "ok": ok})
            if acao == "acordar":
                ok = _kael_acordar_llama_8080(15.0)
                return jsonify({"estado": "ACORDADO" if ok else "DORMINDO", "ok": ok})
        return jsonify(_kael_status_llama())


    def _resposta_rapida_local_kael(user_msg: str) -> str:
        t = (user_msg or "").strip().lower()
        if not t:
            return ""
        if ("status" in t and ("aethelgard" in t or "projeto" in t)):
            proj = "/data/data/com.termux/files/home/Projetos/Ecos_de_Aethelgard"
            luas = []
            if os.path.isdir(proj):
                for root, _, files in os.walk(proj):
                    for fn in files:
                        if fn.endswith(".lua"):
                            luas.append(os.path.relpath(os.path.join(root, fn), proj))
            return (
                f"Projeto Ecos de Aethelgard ativo em `{proj}`. "
                f"Scripts .lua encontrados: {len(luas)} ({', '.join(luas) if luas else 'nenhum promovido ainda; pronto para MountService, FastTravelService e TradeService'})."
            )
        if ("fasttravelservice" in t or "fast_travel" in t) and ("luau" in t or ".lua" in t or "aethelgard" in t):
            return (
                "```lua\n"
                "-- ServerScriptService/Services/FastTravelService.lua (Ecos de Aethelgard)\n"
                "local FastTravelService = {}\n"
                "FastTravelService.__index = FastTravelService\n\n"
                "function FastTravelService.new()\n"
                "    return setmetatable({ Waypoints = {}, Cooldowns = {} }, FastTravelService)\n"
                "end\n\n"
                "function FastTravelService:RegisterWaypoint(id: string, position: Vector3)\n"
                "    self.Waypoints[id] = position\n"
                "end\n\n"
                "function FastTravelService:Teleport(player: Player, waypointId: string): boolean\n"
                "    local target = self.Waypoints[waypointId]\n"
                "    local char = player and player.Character\n"
                "    if not target or not char or not char.PrimaryPart then return false end\n"
                "    local now = os.clock()\n"
                "    if (self.Cooldowns[player.UserId] or 0) > now then return false end\n"
                "    self.Cooldowns[player.UserId] = now + 5\n"
                "    char:PivotTo(CFrame.new(target + Vector3.new(0, 3, 0)))\n"
                "    return true\n"
                "end\n\n"
                "return FastTravelService\n"
                "```"
            )
        return ""




    from scripts.kael_apps_router import registrar_no_app as _reg_apps, interceptar_chat_apps as _int_apps, executar_acao_aprovada as _exec_apps
    _reg_apps(app)

    from flask import Response as _FlaskResponse, stream_with_context as _stream_with_context
    import json as _kael_json

    def _kael_sse(payload: dict) -> str:
        return "data: " + _kael_json.dumps(payload, ensure_ascii=False) + "\n\n"




    def _kael_roteador_natural(msg):
        import re as _re
        low = msg.lower().strip()

        # --- Handler /tarefa_reflexion ---
        if 'reflexion' in low or 'tarefa_reflexion' in low:
            try:
                resultado = kael_engine.executar_com_reflexion(msg)
                return jsonify({'status': 'sucesso', 'dados': resultado}), 200
            except Exception as e:
                return jsonify({'status': 'erro', 'mensagem': str(e)}), 500
        # --- FIM DO HANDLER ---

        _m_modo = _re.search(r"\bmodo\s+(arquiteto|designer|professor|debugger|amigo|auto)\b", low)
        if _m_modo:
            _modo_pedido = _m_modo.group(1)
            try:
                from core.personalidade_kael import salvar_modo_persistente, limpar_modo_persistente
                if _modo_pedido == "auto":
                    limpar_modo_persistente()
                    return "OK! Modo automatico ativado. Volto a detectar o tom pela conversa."
                salvar_modo_persistente(_modo_pedido)
                return f"OK! Modo {_modo_pedido.upper()} ativado. Pode falar."
            except Exception as _e:
                return f"Erro ao mudar modo: {_e}"


        if any(k in low for k in ("meus jogos", "quais jogos", "listar jogos", "ver jogos", "meus projetos", "quais projetos")):
            try:
                from core.godot_manager import listar_projetos
                return listar_projetos()
            except Exception as exc:
                return "listar jogos falhou: " + str(exc)

        import re as _re_godot
        if _re_godot.search(r"(cri[ae]r?|nov[oa]|inici[ae]r?|come[cç]ar?|faz|fazer)\s+(?:um\s+|o\s+|a\s+)?(?:jogo|projeto|game)", low):
            _m_nome = _re_godot.search(r"(?:jogo|projeto|game)\s+(?:chamad[oa]\s+|de\s+nome\s+|nomead[oa]\s+)?([a-z0-9_-]{2,})", low)
            if _m_nome:
                _nome_extraido = _m_nome.group(1)
                # Filtrar palavras que nao sao nomes
                if _nome_extraido not in ("de", "do", "da", "para", "com", "sem", "em", "no", "na"):
                    try:
                        from core.godot_manager import criar_projeto
                        return criar_projeto(_nome_extraido, "plataforma_2d")
                    except Exception as exc:
                        return "criar jogo falhou: " + str(exc)
            return "Para criar um jogo, me diga o nome. Exemplo: Kael, cria um jogo chamado ninja"

        _listar_pat = _re.compile(
            r"(quais|qual|mostre|mostrar|mostra|listar|lista|ver|veja|exibir|exibe|tenho|tem|sao|sao|estao|estão).*(apis?|chaves?|keys?|tokens?|provedores?)"
            r"|(apis?|chaves?|keys?|tokens?|provedores?).*(cadastrad[ao]s?|configurad[ao]s?|salv[ao]s?|ativas?|disponiveis|disponíveis)"
            r"|^\s*(chaves|apis?|keys?)\s*$",
            _re.IGNORECASE,
        )
        _testar_pat = _re.compile(
            r"(testar|teste|testa|verificar|verifica|checar|checa|validar|valida|conferir|confere).*(apis?|chaves?|keys?|modelos?|provedores?)"
            r"|(apis?|chaves?|modelos?|provedores?).*(online|offline|funcionando|funciona|ativas?|respondendo)",
            _re.IGNORECASE,
        )

        if _listar_pat.search(low):
            try:
                from core.api_manager import listar_apis
                return listar_apis()
            except Exception as exc:
                return f"⚠ listar falhou: {exc}"
        if _testar_pat.search(low):
            try:
                from core.api_manager import testar_todos_modelos
                return testar_todos_modelos()
            except Exception as exc:
                return f"⚠ teste falhou: {exc}"

        try:
            from core.interpretador_natural import descobrir_intencao
            intencao = descobrir_intencao(msg).get("acao", "conversa_geral")
            if intencao == "listar_apis":
                from core.api_manager import listar_apis
                return listar_apis()
            elif (not eh_pedido_ambiguo(msg, False)) and (intencao == "testar_modelos"):
                from core.api_manager import testar_todos_modelos
                return testar_todos_modelos()
        except Exception as exc:
            print(f"Erro no roteador natural: {exc}")
        return None

    @chat_bp.route('/chat/stream', methods=['POST'])

    def kael_chat_stream():
        _kael_iniciar_turno("streaming /chat/stream")
        body = request.get_json(silent=True) or {}
        msg = str(body.get("message") or body.get("prompt") or "").strip()
        low = msg.lower()

        def _gerar():
            try:
                # --- COMANDOS DE GERENCIAMENTO DE APIs ---
                if msg.startswith(("/apis", "/health")):
                    try:
                        from core.api_manager import testar_todas_as_apis
                        res = testar_todas_as_apis()
                    except Exception as exc:
                        res = f"⚠ health check falhou: {exc}"
                    yield _kael_sse({"type": "content", "text": res})
                    yield _kael_sse({"type": "done", "text": res})
                    _kael_finalizar_turno()
                    return
                if msg.startswith(("/lista_apis", "/listar_apis", "/config_apis")):
                    try:
                        from core.api_manager import listar_apis
                        res = listar_apis()
                    except Exception as exc:
                        res = f"⚠ listar falhou: {exc}"
                    yield _kael_sse({"type": "content", "text": res})
                    yield _kael_sse({"type": "done", "text": res})
                    _kael_finalizar_turno()
                    return
                if (not eh_pedido_ambiguo(msg, False)) and (msg.startswith(("/testar_modelos", "/test_models", "/modelos"))):
                    try:
                        from core.api_manager import testar_todos_modelos
                        res = testar_todos_modelos()
                    except Exception as exc:
                        res = f"⚠ teste falhou: {exc}"
                    yield _kael_sse({"type": "content", "text": res})
                    yield _kael_sse({"type": "done", "text": res})
                    _kael_finalizar_turno()
                    return
                if msg.startswith(("/add_api", "/setapi", "/salvar_api", "/api ")):
                    args = msg.split(maxsplit=1)[1] if len(msg.split(maxsplit=1)) > 1 else ""
                    try:
                        from core.api_manager import salvar_api
                        partes = args.strip().split(maxsplit=2)
                        if len(partes) < 2:
                            res = "Uso: `/add_api <provedor> <chave> [modelo]`"
                        else:
                            res = salvar_api(partes[0], partes[1], partes[2] if len(partes) > 2 else None)
                    except Exception as exc:
                        res = f"⚠ erro: {exc}"
                    yield _kael_sse({"type": "content", "text": res})
                    yield _kael_sse({"type": "done", "text": res})
                    _kael_finalizar_turno()
                    return
                if msg.startswith("/apis"):
                    res = _kael_testar_apis_rapido()
                    yield _kael_sse({"type": "content", "text": res})
                    yield _kael_sse({"type": "done", "text": res})
                    _kael_finalizar_turno()
                    return
                if msg.startswith("/add_api"):
                    args = msg[len("/add_api"):].strip()
                    res = _kael_add_api(args)
                    yield _kael_sse({"type": "content", "text": res})
                    yield _kael_sse({"type": "done", "text": res})
                    _kael_finalizar_turno()
                    return

                # --- INTERCEPTAÇÃO: salvar API (antes do router, funciona em qualquer motor) ---
                try:
                    _salvou_pre = _kael_tentar_salvar_api(msg)
                    if _salvou_pre is not None:
                        yield _kael_sse({"type": "content", "text": _salvou_pre})
                        yield _kael_sse({"type": "done", "text": _salvou_pre})
                        _kael_finalizar_turno()
                        return
                except Exception as _exc:
                    yield _kael_sse({"type": "content", "text": f"⚠ erro ao salvar API: {_exc}"})
                    yield _kael_sse({"type": "done", "text": "erro"})
                    _kael_finalizar_turno()
                    return

                try:
                    _ra_stream = _int_apps(msg)
                    if _ra_stream:
                        _append_chat_historico_json("user", msg)
                        _append_chat_historico_json("assistant", _ra_stream)
                        yield _kael_sse({"type": "content", "text": _ra_stream})
                        yield _kael_sse({"type": "done", "text": _ra_stream})
                        _kael_finalizar_turno()
                        return
                except Exception:
                    pass

                try:
                    _res_natural = _kael_roteador_natural(msg)
                    if _res_natural is not None:
                        yield _kael_sse({"type": "content", "text": _res_natural})
                        yield _kael_sse({"type": "done", "text": _res_natural})
                        _kael_finalizar_turno()
                        return
                except Exception:
                    pass

                yield _kael_sse({"type": "thinking", "text": f"Analisando pedido: {msg or '(vazio)'}\n"})
                _kael_set_etapa("pensando e inspecionando")

                if any(k in low for k in ("revisa a pasta", "revisar pasta", "revisar projeto", "revisa o projeto", "revisar arquivos", "inspecionar pasta")):
                    alvo = Path.home() / "Projetos" / "Ecos_de_Aethelgard" if ("ecos" in low or "aethelgard" in low or "roblox" in low) else (Path.home() / "Kael_ia")
                    yield _kael_sse({"type": "thinking", "text": f"Alvo definido: {alvo}\nVerificando arquivos Python e scripts Lua/Luau...\n"})
                    _kael_set_etapa("revisando arquivos da pasta")
                    res = _revisar_pasta_instantaneo(low) if "_revisar_pasta_instantaneo" in globals() else f"Pasta inspecionada: {alvo}"

                    # --- Se pedido inclui resumo/explicação, NÃO retorna: passa ao LLM ---
                    _quer_resumo = any(k in low for k in ("resum", "explic", "o que faz", "o que é", "o que e", "descrev", "visão geral", "visao geral", "panorama"))
                    if _quer_resumo:
                        # Só tenta resumo se cloud estiver configurado (phantom killer mata local em gerações longas)
                        _cloud_ok = False
                        try:
                            import json as _j
                            _cfg = _j.loads((Path.home() / "Kael_ia" / "config_apis.json").read_text(encoding="utf-8"))
                            _p = _cfg["providers"][_cfg.get("provider_padrao", "openai")]
                            _cloud_ok = _p.get("api_key") and "COLOQUE" not in _p["api_key"]
                        except Exception:
                            pass
                        if not _cloud_ok:
                            yield _kael_sse({"type": "thinking", "text": "Cloud não configurado — resumo indisponível (use apenas o diagnóstico abaixo).\n"})
                            yield _kael_sse({"type": "thinking", "text": "Compilando resposta final...\n"})
                            for linha in res.splitlines():
                                if _kael_foi_cancelado():
                                    yield _kael_sse({"type": "done", "text": "\n[Cancelado pelo usuário]"})
                                    return
                                yield _kael_sse({"type": "content", "text": linha + "\n"})
                                time.sleep(0.02)
                            _kael_salvar_resposta_historico_seguro(res)
                            _kael_finalizar_turno()
                            yield _kael_sse({"type": "done", "text": res})
                            return
                        yield _kael_sse({"type": "thinking", "text": "Diagnóstico pronto. Gerando resumo com o modelo...\n"})
                        _kael_set_etapa("gerando resumo do projeto")
                        msg_llm = (
                            f"Com base neste diagnóstico técnico:\n\n{res}\n\n"
                            f"Faça um resumo claro do projeto Kael: o que ele faz, quais módulos principais existem, "
                            f"o estado de saúde do código e pontos de atenção. Responda em português, direto, em 5-8 linhas."
                        )
                        try:
                            _pens_extra, resp_resumo = _kael_pensar_e_responder_com_ia(msg_llm)
                        except Exception as exc:
                            resp_resumo = f"[falha ao resumir: {exc}]"
                        res = res + "\n\n📋 **Resumo do projeto:**\n" + resp_resumo

                    yield _kael_sse({"type": "thinking", "text": "Compilando resposta final...\n"})
                    for linha in res.splitlines():
                        if _kael_foi_cancelado():
                            yield _kael_sse({"type": "done", "text": "\n[Cancelado pelo usuário]"})
                            return
                        yield _kael_sse({"type": "content", "text": linha + "\n"})
                        time.sleep(0.02)
                    _kael_salvar_resposta_historico_seguro(res)
                    _kael_finalizar_turno()
                    yield _kael_sse({"type": "done", "text": res})
                    return



                if any(k in low for k in ("listar pastas", "listar arquivos", "pastas em", "/storage", "/sdcard", "arquivos do celular")):
                    _p_dir, _r_dir = _kael_explorar_pastas_local(msg)
                    yield _kael_sse({"type": "thinking", "text": _p_dir + "\n"})
                    for _linha in _r_dir.splitlines():
                        if _kael_foi_cancelado():
                            yield _kael_sse({"type": "done", "text": "\n[Cancelado pelo usuário]"})
                            return
                        yield _kael_sse({"type": "content", "text": _linha + "\n"})
                        time.sleep(0.02)
                    _kael_salvar_resposta_historico_seguro(_r_dir)
                    _kael_finalizar_turno()
                    yield _kael_sse({"type": "done", "text": _r_dir})
                    return
                elif any(k in low for k in ("vírus", "virus", "malware", "escanear", "varredura")):
                    yield _kael_sse({"type": "thinking", "text": "Iniciando varredura local nas pastas permitidas...\n"})
                    _kael_set_etapa("varrendo pastas locais")
                    res = _varrer_arquivos_locais_seguro()
                    for linha in res.splitlines():
                        if _kael_foi_cancelado():
                            yield _kael_sse({"type": "done", "text": "\n[Cancelado pelo usuário]"})
                            return
                        yield _kael_sse({"type": "content", "text": linha + "\n"})
                        time.sleep(0.03)
                    _kael_salvar_resposta_historico_seguro(res)
                    _kael_finalizar_turno()
                    yield _kael_sse({"type": "done", "text": res})
                    return

                # === AGENTE UNIFICADO: tarefas de acao com progresso em tempo real ===
                if _roteador_intencao_kael(msg) == "acao":
                    import queue as _queue_ag
                    import threading as _th_ag
                    from agent.loop import executar_tarefa as _executar_agente
                    _eventos_ag = _queue_ag.Queue()
                    _resultado_ag = {}

                    def _rodar_agente():
                        try:
                            _resultado_ag.update(_executar_agente(
                                msg, on_event=_eventos_ag.put,
                                should_cancel=_kael_foi_cancelado))
                        except Exception as _e_ag:
                            _resultado_ag.update({"success": False, "erro": str(_e_ag)})
                        finally:
                            _eventos_ag.put(None)

                    _append_chat_historico_json("user", msg)
                    _kael_set_etapa("agente executando ferramentas")
                    _th_ag.Thread(target=_rodar_agente, daemon=True).start()
                    while True:
                        try:
                            _ev_ag = _eventos_ag.get(timeout=180)
                        except _queue_ag.Empty:
                            break
                        if _ev_ag is None:
                            break
                        if _ev_ag.get("type") in ("thinking", "tool_call", "tool_result", "error"):
                            yield _kael_sse({"type": "thinking", "text": str(_ev_ag.get("text", "")) + "\n"})
                    res = str(_resultado_ag.get("resultado") or _resultado_ag.get("erro") or "Tarefa encerrada sem resposta.")
                    if not _resultado_ag.get("success"):
                        res = "⚠️ " + res
                    for linha in res.splitlines():
                        yield _kael_sse({"type": "content", "text": linha + "\n"})
                    _kael_salvar_resposta_historico_seguro(res)
                    _kael_finalizar_turno()
                    yield _kael_sse({"type": "done", "text": res})
                    return

                yield _kael_sse({"type": "thinking", "text": "Acionando IA e contexto do projeto para raciocinar...\n"})
                _pens, res = _kael_pensar_e_responder_com_ia(msg)
                res = pos_processar_resposta(msg, res)
                yield _kael_sse({"type": "thinking", "text": _pens + "\n"})
                for linha in res.splitlines():
                    if _kael_foi_cancelado():
                        yield _kael_sse({"type": "done", "text": "\n[Cancelado pelo usuário]"})
                        return
                    yield _kael_sse({"type": "content", "text": linha + "\n"})
                    time.sleep(0.02)
                _kael_salvar_resposta_historico_seguro(res)
                _kael_finalizar_turno()
                yield _kael_sse({"type": "done", "text": res})
            except Exception as exc:
                aviso = _kael_montar_resposta_travamento(f"erro no stream: {exc}") if "_kael_montar_resposta_travamento" in globals() else f"Erro no stream: {exc}"
                _kael_finalizar_turno()
                yield _kael_sse({"type": "done", "text": aviso})

        return _FlaskResponse(_stream_with_context(_gerar()), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @chat_bp.route("/api/notificacao", methods=["GET"])
    def get_notificacao():
        import json
        from pathlib import Path
        from flask import jsonify
        
        notif_file = Path("data/notificacao_recente.json")
        if notif_file.exists():
            try:
                with open(notif_file, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                if not dados.get("lido", False):
                    dados["lido"] = True
                    with open(notif_file, "w", encoding="utf-8") as f:
                        json.dump(dados, f, ensure_ascii=False)
                    return jsonify({"sucesso": True, "notificacao": dados})
            except Exception:
                pass
        return jsonify({"sucesso": False, "mensagem": "Nenhuma notificação nova"})

    app.register_blueprint(chat_bp)
