import json
import os
import re
import time
from flask import Blueprint, jsonify, request
from scripts import controle_apps as ca
from scripts.interpretador_intencao import interpretar_frase, quebrar_comandos_compostos
from scripts import aprendizado_kael as ap
from scripts.permissoes_kael import listar_pendentes, solicitar_permissao

apps_bp = Blueprint("kael_apps_bp", __name__)
ESTADO_PATH = os.path.expanduser("~/Kael_ia/data/dialogo_estado.json")
CONTEXTO_PATH = os.path.expanduser("~/Kael_ia/data/contexto_curto.json")

RESUMO_FUNCOES_KAEL = (
    "Sou o Kael, engenheiro de software e arquiteto autônomo do seu ecossistema. Minhas funções ativas:\n"
    "1. **Criar, atualizar e manter jogos**: Roblox (Luau), Godot e Web em `~/Projetos/<nome_do_jogo>`.\n"
    "2. **Criar, atualizar e manter aplicativos**: Python, APIs, bots e ferramentas Web/Termux em `~/Projetos/<nome_do_app>`.\n"
    "3. **Pesquisar, resumir e memorizar assuntos (FTS5)**: organizo conhecimento por tema (gamedev, programação, culinária, cripto) no `kael_memory.db`.\n"
    "4. **Interpretar comandos naturais por voz ou texto**: entendo pedidos livres, compostos ou em passos seguidos para WhatsApp/Zap, músicas e apps Android.\n"
    "5. **Integração com PC Windows**: enfileiro comandos (`roblox_studio`, `vscode`, `navegador`, `sincronizar_aethelgard`) mediante confirmação."
)

def _ler_json_ttl(path: str, ttl: int) -> dict:
    try:
        if os.path.exists(path):
            st = json.loads(open(path, encoding="utf-8").read())
            if time.time() - float(st.get("ts", 0)) < ttl:
                return st
    except Exception:
        pass
    return {}

def _salvar_json_ttl(path: str, dados: dict):
    dados["ts"] = time.time()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(json.dumps(dados, ensure_ascii=False))

def _limpar_estado():
    if os.path.exists(ESTADO_PATH):
        try:
            os.remove(ESTADO_PATH)
        except Exception:
            pass

def _atualizar_contexto(**kwargs):
    ctx = _ler_json_ttl(CONTEXTO_PATH, 600)
    for k, v in kwargs.items():
        if v:
            ctx[k] = v
    _salvar_json_ttl(CONTEXTO_PATH, ctx)
    try:
        for k, v in kwargs.items():
            if v and k in ("ultimo_projeto", "ultima_engine", "ultimo_comando_ok"):
                ap.salvar_aprendizado("contexto_ativo", f"ctx:{k}", str(v))
    except Exception:
        pass

def executar_acao_aprovada(resolvido: dict) -> dict:
    if not isinstance(resolvido, dict) or resolvido.get("status") != "approved":
        return {}
    acao = str(resolvido.get("acao") or "").strip()
    alvo = str(resolvido.get("alvo") or "").strip()
    if acao == "abrir_app_android" and alvo:
        return ca.abrir_app_android(alvo)
    if acao == "intent_app_android" and alvo:
        return ca.executar_intent_android(alvo)
    if acao == "comando_pc" and alvo:
        return ca.enfileirar_comando_pc(alvo)
    return {}


def _resolver_com_ia_android(raw_msg: str) -> str:
    """Executa ações diretas no Android/Termux e usa IA para planejar comandos quando necessário."""
    low = (raw_msg or "").strip().lower()

    saudacoes = {"oi", "oi kael", "ola", "olá", "ola kael", "olá kael", "e ai", "e aí", "e ai kael", "e aí kael", "bom dia", "boa tarde", "boa noite"}
    if low.strip(" !.,?") in saudacoes:
        from scripts.pulso_vivo import ler_aviso_online
        aviso = ler_aviso_online()
        if aviso:
            return f"Oi! Estou online e pronto.\n{aviso}"
        return "Oi! Estou online e pronto. O que vamos fazer agora?"

    if any(k in low for k in ("heartbeat", "o que voce viu", "o que você viu", "pulso do kael", "novidades do kael")):
        from scripts.heartbeat_kael import executar_heartbeat
        return executar_heartbeat()

    if any(k in low for k in ("auditoria enxuta", "limpar backups", "rotacionar backups")):
        from scripts.auditoria_enxuta import rotacionar_backups_e_logs
        return rotacionar_backups_e_logs()

    if any(k in low for k in ("gerar mountdata", "criar mountdata")):
        from scripts.gerador_luau_aethelgard import criar_modulo_luau
        return criar_modulo_luau("MountData", sobrescrever=True)

    if any(k in low for k in ("gerar fasttravel", "criar fasttravel", "gerar fasttravelservice")):
        from scripts.gerador_luau_aethelgard import criar_modulo_luau
        return criar_modulo_luau("FastTravelService", sobrescrever=True)

    # Execução direta de despertador/alarme no Android (segundo plano por padrão; abre UI só se pedido)
    if any(w in low for w in ("despertador", "alarme")):
        from scripts.memoria_feedback import registrar_execucao as _reg_fb, sugerir_proximo_passo as _sug_passo
        m_dias = re.search(r"daqui a\s+(\d+)\s+dias?", low)
        dias = 1 if ("amanhã" in low or "amanha" in low) else (int(m_dias.group(1)) if m_dias else 0)
        low_sem_dias = re.sub(r"daqui a\s+\d+\s+dias?", "", low)
        m_hora = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(?:h|horas?)?", low_sem_dias)
        hora = int(m_hora.group(1)) if m_hora else 7
        minuto = int(m_hora.group(2)) if (m_hora and m_hora.group(2)) else 0
        abrir_tela = any(k in low for k in ("abre ", "abrir ", "mostra", "mostrar", "tela", "relógio", "relogio"))
        if abrir_tela:
            cmd_alarme = (
                "am start --user 0 -a android.intent.action.SET_ALARM "
                f"--ei android.intent.extra.alarm.HOUR {hora} "
                f"--ei android.intent.extra.alarm.MINUTES {minuto} "
                "--ez android.intent.extra.alarm.SKIP_UI false"
            )
            res_al = ca.executar_comando_shell(cmd_alarme)
            _reg_fb("android_alarme", "am_set_alarm", bool(res_al.get("ok")), intent=low, detalhe=str(res_al.get("erro") or ""))
            if res_al.get("ok"):
                extra_dias = f" (daqui a {dias} dia(s) — confira a data no app Relógio)" if dias > 0 else ""
                return f"Abri o alarme no Android para **{hora:02d}:{minuto:02d}**{extra_dias}."
        cmd_noti = f'termux-notification --id kael_alarme --title "Despertador Kael" --content "Alarme/lembrete ({dias}d, {hora:02d}:{minuto:02d})"'
        res_noti = ca.executar_comando_shell(cmd_noti)
        _reg_fb("android_alarme", "termux-notification", bool(res_noti.get("ok")), intent=low, detalhe=str(res_noti.get("erro") or ""))
        if res_noti.get("ok"):
            extra_d = f" em {dias} dia(s)" if dias > 0 else ""
            dica = _sug_passo("alarme_agendado")
            return f"Alarme registrado em segundo plano para **{hora:02d}:{minuto:02d}**{extra_d} (sem abrir o app Relógio). {dica}".strip()
        return f"Tentei registrar o alarme no Android, mas o sistema retornou: {res_noti.get('erro') or 'falha no termux-notification'}."

    """Usa o LLM disponível (local 8080 ou provedores configurados) para planejar e executar ação no Android/Termux."""
    low = (raw_msg or "").strip().lower()
    gatilhos_acao = (
        "despertador", "alarme", "lembrete", "calendário", "calendario", "agenda",
        "configuração", "configuracao", "configurações", "configuracoes", "ajustes",
        "wi-fi", "wifi", "bluetooth", "lanterna", "volume", "brilho", "notificação",
        "notificacao", "hora", "data", "ligar", "desligar", "abrir", "tocar", "enviar",
    )
    if not any(g in low for g in gatilhos_acao):
        return ""

    import json as _json
    import urllib.request as _urlreq

    system_prompt = (
        "Você é o Kael rodando em um smartphone Android via Termux. "
        "Nunca diga que não tem acesso ao sistema ou ao relógio do aparelho e nunca dê comandos de Linux desktop (Ubuntu), macOS ou Windows. "
        "Responda APENAS com um objeto JSON válido (sem markdown) no formato: "
        '{"tipo":"shell","comando":"...","explicacao":"..."} '
        "ou "
        '{"tipo":"resposta","explicacao":"..."}. '
        "Para ações no Android, use comandos reais do Android/Termux como: "
        "am start --user 0 -a android.intent.action.SET_ALARM ..., "
        "am start --user 0 -a android.intent.action.INSERT -t vnd.android.cursor.item/event ..., "
        "am start --user 0 -a android.settings.SETTINGS, "
        "termux-notification --title '...' --content '...', termux-toast '...'."
    )
    user_prompt = f"Pedido do usuário no Android: {raw_msg.strip()}"

    conteudo_llm = ""
    # 1. Tenta llama.cpp local na porta 8080
    try:
        payload_8080 = _json.dumps({
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 260,
        }).encode("utf-8")
        req = _urlreq.Request(
            "http://127.0.0.1:8080/v1/chat/completions",
            data=payload_8080,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _urlreq.urlopen(req, timeout=8) as resp:
            data = _json.loads(resp.read().decode("utf-8", errors="ignore"))
            choices = data.get("choices") or []
            if choices:
                conteudo_llm = ((choices[0].get("message") or {}).get("content") or "").strip()
    except Exception:
        conteudo_llm = ""

    # 2. Fallback para executor_trabalhadores se existir no projeto
    if not conteudo_llm:
        try:
            from scripts import executor_trabalhadores as _et
            if hasattr(_et, "tentar_executar_trabalhadores"):
                res_w = _et.tentar_executar_trabalhadores(f"{system_prompt}\n\n{user_prompt}", {})
                if isinstance(res_w, dict):
                    conteudo_llm = str(res_w.get("resposta") or res_w.get("reply") or res_w.get("text") or "").strip()
                elif isinstance(res_w, str):
                    conteudo_llm = res_w.strip()
        except Exception:
            conteudo_llm = ""

    if not conteudo_llm:
        return ""

    limpo = re.sub(r"^```(?:json)?\s*|\s*```$", "", conteudo_llm.strip(), flags=re.I | re.M).strip()
    m_json = re.search(r"\{.*\}", limpo, flags=re.S)
    if not m_json:
        return ""

    try:
        plano = _json.loads(m_json.group(0))
    except Exception:
        return ""

    if not isinstance(plano, dict):
        return ""

    tipo = str(plano.get("tipo") or "").strip().lower()
    explicacao = str(plano.get("explicacao") or "").strip()
    if tipo == "shell":
        cmd = str(plano.get("comando") or "").strip()
        if not cmd:
            return ""
        res_cmd = ca.executar_comando_shell(cmd)
        if res_cmd.get("ok"):
            saida = (res_cmd.get("saida") or "").strip()
            base_msg = explicacao or f"Executei no Android: `{cmd}`."
            return f"{base_msg}\n```text\n{saida}\n```" if saida else base_msg
        erro_cmd = res_cmd.get("erro") or res_cmd.get("saida") or "falha ao executar comando no Android"
        return f"Tentei executar no Android (`{cmd}`), mas o sistema retornou: {erro_cmd}"

    if tipo == "resposta" and explicacao:
        return explicacao

    return ""


def _processar_unico_comando(raw: str, permitir_estado: bool = True) -> str:
    low = raw.lower().strip()
    if not low:
        return ""

    # -2. Execução encadeada por confirmação natural ("sim", "pode fazer", "manda ver")
    try:
        from scripts.planejador_autonomo import tentar_executar_confirmacao as _exec_conf
        _resp_encadeada = _exec_conf(raw)
        if _resp_encadeada:
            return _resp_encadeada
    except Exception:
        pass

    # -1. Aprendizado contínuo: consulta, esquecimento, ensino explícito e atalhos aprendidos
    if any(k in low for k in ("o que você aprendeu", "o que voce aprendeu", "oque você aprendeu", "oque voce aprendeu", "sua memória", "sua memoria", "regras aprendidas")):
        itens = ap.listar_aprendizados(15)
        if not itens:
            return "Ainda não registrei regras personalizadas. Você pode me ensinar dizendo, por exemplo: *\"Lembra que prefiro Python com FastAPI\"* ou *\"Quando eu falar modo trabalho, abre o vscode no pc\"*."
        linhas = [f"- **{i['chave']}** → {i['valor']} ({i['usos']}x)" for i in itens]
        return "Aqui está o que já aprendi com você:\n" + "\n".join(linhas)

    m_esq = re.match(r"^(?:kael[,\s]+)?(?:esquece|esquecer|apaga\s+da\s+mem[óo]ria)\s+(.+)$", low)
    if m_esq:
        qtd = ap.esquecer_aprendizado(m_esq.group(1).strip())
        return f"Removi {qtd} registro(s) relacionado(s) da memória." if qtd else "Não encontrei nada com esse termo na memória."

    resp_ensino = ap.observar_e_aprender(raw)
    if resp_ensino:
        return resp_ensino

    atalho_aprendido = ap.buscar_aprendizado(f"frase:{low}")
    if atalho_aprendido and atalho_aprendido.lower() != low:
        return _processar_unico_comando(atalho_aprendido, permitir_estado=permitir_estado)

    ctx = _ler_json_ttl(CONTEXTO_PATH, 600)
    estado = _ler_json_ttl(ESTADO_PATH, 180) if permitir_estado else {}

    # 0. Continuidade de conversa (com detecção de cancelamento ou troca de assunto)
    if estado:
        if any(c in low for c in ("cancelar", "cancela", "deixa pra la", "deixa pra lá", "esquece", "nao precisa", "não precisa", "para com isso")):
            _limpar_estado()
            return "Tudo bem, cancelei."

        # Se o usuário mudou de assunto ou corrigiu o destinatário no meio da pergunta ("na verdade manda pro João" / "toca música")
        nova_analise = interpretar_frase(raw, contexto=ctx)
        if nova_analise.get("intencao") not in ("conversa_chat", "desconhecida"):
            _limpar_estado()
            return _processar_unico_comando(raw, permitir_estado=False)

        etapa = estado.get("etapa", "")
        if etapa == "wa_aguardando_contato":
            _limpar_estado()
            contato_real = ap.buscar_aprendizado(f"contato:{low}") or raw
            num = ca.resolver_contato_whatsapp(contato_real)
            if not num:
                return f"Não encontrei '{raw}' na sua agenda. Qual é o número ou nome exato do contato?"
            _atualizar_contexto(ultimo_contato=raw)
            _salvar_json_ttl(ESTADO_PATH, {"etapa": "wa_aguardando_texto", "dest": raw, "num": num})
            return f"Qual mensagem você quer enviar para **{raw}**?"

        if etapa == "wa_aguardando_texto":
            dest = estado.get("dest", "")
            num = estado.get("num", "")
            _limpar_estado()
            _atualizar_contexto(ultimo_contato=dest)
            res = ca.executar_intent_android(f"whatsapp|{num}|{raw}")
            if res.get("ok"):
                return f"Abrindo o WhatsApp para **{dest}** com a mensagem: *{raw}*."
            return f"Não consegui abrir o WhatsApp: {res.get('error')}"

        if etapa == "musica_aguardando_query":
            app_hint = estado.get("app_hint") or ap.buscar_aprendizado("player_musica_padrao") or "brave"
            _limpar_estado()
            _atualizar_contexto(ultima_musica=raw)
            res = ca.executar_intent_android(f"musica|{app_hint}|{raw}")
            if res.get("ok"):
                return f"Tocando **{raw}** no **{app_hint}**."
            detalhe = res.get("error") or f"o app {app_hint} não aceitou reprodução automática direta"
            return f"Abri o **{app_hint}** e copiei '{raw}' para a área de transferência ({detalhe})."

        if etapa == "pesquisa_aguardando_query":
            alvo_app = estado.get("alvo_app", "youtube")
            _limpar_estado()
            res = ca.executar_intent_android(f"pesquisa|{alvo_app}|{raw}")
            return f"Pesquisando **{raw}** no **{alvo_app}**." if res.get("ok") else f"Erro na pesquisa: {res.get('error')}"

    # Ferramentas operacionais rápidas (sem acordar o modelo 8080)
    if any(k in low for k in ("inspecionar projeto", "inspecionar projetos", "listar scripts", "estrutura do projeto", "arquivos do projeto")):
        from scripts.inspecao_validador import inspecionar_projeto
        from scripts.memoria_feedback import resolver_escopo_contexto
        esc = resolver_escopo_contexto(raw, ctx)
        alvo_proj = esc["alvo"] if (esc["escopo"] == "projeto_jogo" and esc["alvo"] and esc["alvo"].lower() in low) else None
        res_insp = inspecionar_projeto(nome_projeto=alvo_proj)
        if not res_insp.get("ok"):
            return res_insp.get("erro", "Projeto não encontrado.")
        arqs = res_insp.get("arquivos", [])
        if not arqs:
            return f"Nenhum script encontrado em `{res_insp['alvo']}`."
        linhas = [f"- `{a['relativo']}` ({a['linhas']} linhas, {a['modificado']})" for a in arqs[:25]]
        ativo = ctx.get("ultimo_projeto") or "nenhum"
        return f"**Projetos mapeados ({res_insp['total_arquivos']} arquivo(s) | ativo: `{ativo}`):**\n" + "\n".join(linhas)

    if any(k in low for k in ("validar projeto", "validar codigo", "validar código", "checar sintaxe", "verificar sintaxe")):
        from scripts.inspecao_validador import validar_projeto
        from scripts.memoria_feedback import resolver_escopo_contexto
        esc = resolver_escopo_contexto(raw, ctx)
        alvo_proj = esc["alvo"] if (esc["escopo"] == "projeto_jogo" and esc["alvo"] and esc["alvo"].lower() in low) else None
        res_val = validar_projeto(nome_projeto=alvo_proj)
        if not res_val.get("ok") and "erro" in res_val:
            return res_val["erro"]
        erros = res_val.get("com_erro", [])
        if not erros:
            return f"Validação sintática **APROVADA** ({res_val.get('scripts_verificados', 0)} script(s) verificados em `{res_val.get('alvo')}`)."
        det = [f"- `{e['arquivo']}`: {'; '.join(e['erros'])}" for e in erros[:10]]
        return "**Erros sintáticos encontrados:**\n" + "\n".join(det)

    if any(k in low for k in ("status fila pc", "fila do pc", "fila pc", "tarefas pc", "status do pc")):
        pendentes = ca.listar_fila_pc(apenas_pendentes=True)
        todas = ca.listar_fila_pc(apenas_pendentes=False)
        if not todas:
            return "A fila de comandos para o PC Windows está vazia no momento."
        ultimas = todas[-5:]
        linhas = [f"- `{t.get('id', '?')}` | **{t.get('chave') or t.get('comando', '?')}** → `{t.get('status', 'pendente')}`" + (f" ({t.get('saida') or t.get('erro')})" if (t.get('saida') or t.get('erro')) else "") for t in ultimas]
        return f"**Fila PC Windows** (pendentes: {len(pendentes)} | total: {len(todas)}):\n" + "\n".join(linhas)

    if any(k in low for k in ("status musica", "status música", "status midia", "status mídia", "o que esta tocando", "o que está tocando")):
        res_info = ca.executar_comando_shell("termux-media-player info")
        saida = (res_info.get("saida") or res_info.get("erro") or "sem retorno do player").strip()
        return f"**Estado do player de mídia (Termux):**\n```text\n{saida}\n```"

    if any(k in low for k in ("feedback rotas", "estatisticas kael", "estatísticas kael", "desempenho kael")):
        from scripts.memoria_feedback import resumo_feedback
        return "**Memória de feedback real (Android/Termux):**\n" + resumo_feedback()

    if any(k in low for k in (
        "varredura", "auditar kael", "auditoria kael", "buscar bugs",
        "melhorar os codigos do kael", "melhorar os códigos do kael",
        "melhorar o kael", "faxina e melhoria"
    )):
        from scripts.auditor_kael import formatar_relatorio_auditoria
        return formatar_relatorio_auditoria()

    if any(k in low for k in ("pulso", "resumo operacional", "como esta o kael", "como está o kael", "saude do sistema", "saúde do sistema")):
        from scripts.planejador_autonomo import gerar_pulso_proativo
        return gerar_pulso_proativo().get("relatorio", "")

    if any(k in low for k in (
        "varrer aparelho", "analisar aparelho", "verificar hardware",
        "otimizar modelo", "melhor modelo", "adaptar modelo",
        "hardware do aparelho", "modelo pro celular", "modelo para o aparelho"
    )):
        from scripts.otimizador_hardware import otimizar_e_adaptar_aparelho
        return otimizar_e_adaptar_aparelho(aplicar=True).get("relatorio", "")

    for prefixo in ("aprenda que ", "lembre que ", "memoriza que ", "memorize que ", "guarda na memoria que ", "guarde na memória que "):
        if low.startswith(prefixo):
            regra = raw.strip()[len(prefixo):].strip().rstrip(".")
            if len(regra) >= 5:
                from scripts.aprendizado_kael import salvar_aprendizado
                from scripts.consciencia_kael import registrar_evento_consciencia
                chave_slug = "_".join(regra.lower().split()[:5])[:48]
                salvar_aprendizado("regra_usuario", chave_slug, regra)
                registrar_evento_consciencia("aprendizado", regra)
                return f"Aprendido e salvo na memória permanente: **{regra}**."

    if any(k in low for k in (
        "o que voce aprendeu", "o que você aprendeu", "regras aprendidas",
        "memoria do kael", "memória do kael", "diario do kael", "diário do kael",
        "o que fizemos hoje", "consciencia do kael", "consciência do kael"
    )):
        from scripts.consciencia_kael import formatar_estado_consciencia
        return formatar_estado_consciencia()

    if any(k in low for k in ("heartbeat", "o que voce viu", "o que você viu", "pulso do kael")):
        from scripts.heartbeat_kael import executar_heartbeat
        return executar_heartbeat()

    if any(k in low for k in ("auditoria enxuta", "limpar backups", "rotacionar backups")):
        from scripts.auditoria_enxuta import rotacionar_backups_e_logs
        return rotacionar_backups_e_logs()

    if any(k in low for k in ("gerar mountdata", "criar mountdata")):
        from scripts.gerador_luau_aethelgard import criar_modulo_luau
        return criar_modulo_luau("MountData", sobrescrever=True)

    if any(k in low for k in ("gerar fasttravel", "criar fasttravel", "gerar fasttravelservice")):
        from scripts.gerador_luau_aethelgard import criar_modulo_luau
        return criar_modulo_luau("FastTravelService", sobrescrever=True)

    if any(k in low for k in ("skills do kael", "listar skills", "minhas skills", "ver skills")):
        from scripts.skills_kael import formatar_skills_kael
        return formatar_skills_kael(compacto=False)

    if any(k in low for k in ("rodar automacao", "rodar automação", "automacao kael", "automação kael", "manutencao automatica", "manutenção automática")):
        from scripts.automacao_kael import executar_automacao_kael
        return executar_automacao_kael(garantir_api=True)

    if any(k in low for k in ("padroes do kael", "padrões do kael", "padroes extraidos", "padrões extraídos", "listar padroes", "listar padrões")):
        from scripts.extrair_padroes import formatar_padroes_kael
        return formatar_padroes_kael(compacto=False)

    if any(k in low for k in ("ferramentas de midia", "ferramentas de mídia", "capacidades de midia", "capacidades de mídia")):
        from scripts.ferramenta_midia import diagnostico_ferramentas_midia
        return diagnostico_ferramentas_midia()

    m_vid = re.match(
        r"^(?:kael[,\s]+)?(?:criar|cria|gerar|gera|fazer|faz)\s+(?:um\s+|uma\s+)?(?:v[ií]deo|clipe|anima[cç][aã]o)(?:\s+(?:de|do|da|sobre|com))?\s*(.*)$",
        low,
    )
    if m_vid:
        tema = m_vid.group(1).strip() or raw.strip()
        from scripts.ferramenta_midia import criar_video_kael
        return criar_video_kael(tema, duracao_s=5).get("relatorio", "")

    m_img = re.match(
        r"^(?:kael[,\s]+)?(?:criar|cria|gerar|gera|fazer|faz|desenhar|desenha)\s+(?:um\s+|uma\s+)?(?:imagem|foto|ilustra[cç][aã]o|arte|sprite)(?:\s+(?:de|do|da|sobre|com))?\s*(.*)$",
        low,
    )
    if m_img:
        tema = m_img.group(1).strip() or raw.strip()
        from scripts.ferramenta_midia import criar_imagem_kael
        return criar_imagem_kael(tema).get("relatorio", "")

    if any(k in low for k in ("preparar projeto", "prepara o projeto", "rotina completa", "checkup completo", "sincronizar e validar")):
        from scripts.planejador_autonomo import executar_pipeline_preparo
        return executar_pipeline_preparo()

    # Consultas de identidade e apps
    if any(k in low for k in ("suas funções", "suas funcoes", "o que você faz", "o que voce faz", "suas capacidades", "quem é você", "quem e voce")):
        return RESUMO_FUNCOES_KAEL

    m_busca_app = re.match(
        r"^(?:kael[,\s]+)?(?:achar|buscar|procurar|encontrar|listar)\s+(?:o\s+app\s+|o\s+aplicativo\s+|apps?\s+)?(?:de\s+|com\s+)?([a-z0-9_.-]+)(?:\s+(?:no\s+celular|no\s+android|no\s+pc|no\s+windows))?$",
        low,
    )
    if m_busca_app:
        termo_busca = m_busca_app.group(1).strip()
        buscar_pc = "pc" in low or "windows" in low
        buscar_cel = ("celular" in low or "android" in low) or not buscar_pc
        partes_resp = []
        if buscar_cel:
            r_cel = ca.descobrir_apps_celular(termo_busca)
            pkgs = r_cel.get("pacotes", [])
            if pkgs:
                partes_resp.append(f"**Celular ({len(pkgs)}):** " + ", ".join(pkgs[:15]))
            else:
                partes_resp.append(f"**Celular:** nenhum pacote encontrado com '{termo_busca}'.")
        if buscar_pc:
            r_pc = ca.descobrir_apps_pc(termo_busca)
            itens_pc = r_pc.get("itens", [])
            if itens_pc:
                partes_resp.append(f"**PC ({len(itens_pc)}):** " + ", ".join(itens_pc[:10]))
            else:
                partes_resp.append(f"**PC:** nenhum item encontrado com '{termo_busca}'.")
        return "\n".join(partes_resp)

    if any(k in low for k in ("listar apps", "quais apps", "apps instalados")):
        res = ca.descobrir_apps_celular("")
        amostra = ", ".join(res.get("pacotes", [])[:12])
        cmds_pc = ", ".join(ca.COMANDOS_PC_PERMITIDOS.keys())
        return f"Apps Android: {res.get('total_encontrados', 0)} (amostra: {amostra}...). Comandos PC: {cmds_pc}."

    # Disseca a frase livre
    analise = interpretar_frase(raw, contexto=ctx)
    intencao = analise.get("intencao", "conversa_chat")
    falta = analise.get("falta", "")
    app_alvo = (analise.get("app") or "").strip()
    contato = (analise.get("contato") or "").strip()
    conteudo = (analise.get("conteudo") or "").strip()

    if intencao == "conversa_chat":
        return ""

    if intencao == "whatsapp":
        if falta == "contato" or not contato:
            _salvar_json_ttl(ESTADO_PATH, {"etapa": "wa_aguardando_contato"})
            return "Para qual contato você quer enviar a mensagem no WhatsApp?"
        contato_real = ap.buscar_aprendizado(f"contato:{contato.lower()}") or contato
        num = ca.resolver_contato_whatsapp(contato_real)
        if not num:
            return f"Não encontrei **{contato}** na sua agenda (verifique se o Termux:API tem permissão de Contatos)."
        _atualizar_contexto(ultimo_contato=contato)
        if falta == "conteudo" or not conteudo:
            _salvar_json_ttl(ESTADO_PATH, {"etapa": "wa_aguardando_texto", "dest": contato, "num": num})
            return f"Qual mensagem você quer enviar para **{contato}**?"
        res = ca.executar_intent_android(f"whatsapp|{num}|{conteudo}")
        if res.get("ok"):
            return f"Abrindo o WhatsApp para **{contato}** com a mensagem: *{conteudo}*."
        return f"Não consegui abrir o WhatsApp: {res.get('error')}"

    if intencao == "musica":
        player = app_alvo or ap.buscar_aprendizado("player_musica_padrao") or "brave"
        low_m = raw.lower()
        alvo_m = f"{low_m} {(conteudo or '').lower()}".strip()
        abrir_player = any(k in low_m for k in ("abre ", "abrir ", "mostra a tela", "tela de música", "tela de musica", "abre o player", "abrir o player"))
        eh_controle_midia = any(
            alvo_m.startswith(v) or f" {v}" in f" {alvo_m}"
            for v in ("pausa", "pausar", "retoma", "retomar", "continuar", "próxima", "proxima", "pular", "parar")
        ) and "tocar " not in low_m and "toca " not in low_m
        if not abrir_player and eh_controle_midia:
            if any(k in low_m for k in ("próxima", "proxima", "pular")):
                return "No Termux sem root/ADB não há comando direto de 'próxima faixa' em segundo plano sem abrir o player; diga 'abre o player' para abrir na tela."
            subcmd = "stop" if "parar" in low_m else ("pause" if any(k in low_m for k in ("pausa", "pausar")) else "play")
            res_cmd = ca.executar_comando_shell(f"termux-media-player {subcmd}")
            from scripts.memoria_feedback import registrar_execucao as _reg_m
            _reg_m("android_midia", f"termux-media-player:{subcmd}", bool(res_cmd.get("ok")), intent=low_m, detalhe=str(res_cmd.get("erro") or ""))
            if res_cmd.get("ok"):
                return f"Comando de mídia ({subcmd}) executado em segundo plano sem abrir a tela."
            return f"Controle de mídia em segundo plano ({subcmd}) indisponível no shell do Termux; peça para abrir o player se quiser controlar na tela."
        if falta == "conteudo" or not conteudo:
            _salvar_json_ttl(ESTADO_PATH, {"etapa": "musica_aguardando_query", "app_hint": player})
            return f"Qual música você quer ouvir no **{player}**?"
        _atualizar_contexto(ultima_musica=conteudo)
        res = ca.executar_intent_android(f"musica|{player}|{conteudo}")
        if res.get("ok"):
            modo_txt = "abrindo o player" if abrir_player else "em segundo plano"
            return f"Tocando **{conteudo}** no **{player}** ({modo_txt})."
        return f"Não consegui tocar '{conteudo}': {res.get('error')}"

    if intencao == "pesquisa":
        motor = app_alvo or "youtube"
        if falta == "conteudo" or not conteudo:
            _salvar_json_ttl(ESTADO_PATH, {"etapa": "pesquisa_aguardando_query", "alvo_app": motor})
            return f"O que você quer pesquisar no **{motor}**?"
        res = ca.executar_intent_android(f"pesquisa|{motor}|{conteudo}")
        return f"Pesquisando **{conteudo}** no **{motor}**." if res.get("ok") else f"Erro na pesquisa: {res.get('error')}"

    if intencao == "comando_pc":
        mapa = {"roblox studio": "roblox_studio", "roblox": "roblox_studio", "vscode": "vscode", "vs code": "vscode", "navegador": "navegador", "chrome": "navegador", "aethelgard": "sincronizar_aethelgard"}
        chave = mapa.get(conteudo.lower(), conteudo.lower().replace(" ", "_"))
        if chave not in ca.COMANDOS_PC_PERMITIDOS:
            return f"Comando '{conteudo}' fora da whitelist PC: {list(ca.COMANDOS_PC_PERMITIDOS.keys())}."
        perm = solicitar_permissao("comando_pc", chave, f"Enfileirar comando {chave} para PC")
        return f"Permissão necessária para PC Windows (id: {perm.get('id')}). Confirme no pop-up para '{chave}'."

    m_cmd = re.match(
        r"^(?:kael[,\s]+)?(?:executa(?:r)?|roda(?:r)?|comando)\s+(?:o\s+comando\s+)?(.+)$",
        raw.strip(),
        flags=re.IGNORECASE,
    )
    if m_cmd:
        cmd_solicitado = m_cmd.group(1).strip()
        # Evita capturar frases de conversa normal que começam com 'roda' ou 'executa'
        if len(cmd_solicitado) <= 220 and not any(w in cmd_solicitado.lower() for w in ("o jogo", "o app", "a aplicacao", "a aplicação")):
            res_cmd = ca.executar_comando_shell(cmd_solicitado)
            if res_cmd.get("ok"):
                return f"Comando executado:\n```text\n{res_cmd.get('saida', '')}\n```"
            return f"Falha ao executar comando: {res_cmd.get('erro') or 'erro desconhecido'}."

    if intencao == "abrir_app" and conteudo:
        res = ca.abrir_app_android(conteudo)
        from scripts.memoria_feedback import registrar_execucao as _reg_app
        _reg_app("android_app", res.get("pacote") or conteudo, bool(res.get("ok")), intent=low, detalhe=str(res.get("erro") or res.get("error") or ""))
        pacote_exibido = res.get("pacote") or conteudo
        motivo_erro = res.get("erro") or res.get("error") or "não foi possível iniciar o aplicativo"
        return f"Abrindo **{pacote_exibido}**." if res.get("ok") else f"Falha ao abrir {pacote_exibido}: {motivo_erro}"

    res_ia_android = _resolver_com_ia_android(raw)
    if res_ia_android:
        return res_ia_android

    if any(w in low for w in ("despertador", "alarme")):
        m_dias = re.search(r"daqui a\s+(\d+)\s+dias?", low)
        m_hora = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(?:h|horas?)?", low)
        dias = int(m_dias.group(1)) if m_dias else 0
        hora = int(m_hora.group(1)) if m_hora else 7
        minuto = int(m_hora.group(2)) if (m_hora and m_hora.group(2)) else 0
        cmd_alarme = (
            "am start --user 0 -a android.intent.action.SET_ALARM "
            f"--ei android.intent.extra.alarm.HOUR {hora} "
            f"--ei android.intent.extra.alarm.MINUTES {minuto} "
            "--ez android.intent.extra.alarm.SKIP_UI false"
        )
        res_al = ca.executar_comando_shell(cmd_alarme)
        if res_al.get("ok"):
            extra_dias = f" (daqui a {dias} dia(s) — confira a data no app Relógio do Android)" if dias > 0 else ""
            return f"Abri o alarme no Android para **{hora:02d}:{minuto:02d}**{extra_dias}."
        cmd_noti = f'termux-notification --title "Despertador Kael" --content "Alarme/lembrete ({dias}d, {hora:02d}:{minuto:02d})"'
        res_noti = ca.executar_comando_shell(cmd_noti)
        if res_noti.get("ok"):
            return f"Não consegui abrir o app de relógio diretamente, mas registrei uma notificação no Termux para **{hora:02d}:{minuto:02d}**."
        return f"Tentei acionar o despertador no Android, mas o sistema retornou: {res_al.get('erro') or 'sem permissão/atividade para SET_ALARM'}."

    return ""

def _executar_acao_geral_android(raw_msg: str) -> str:
    """Resolve ações gerais no Android/Termux via LLM (quando disponível) ou execução direta de intent/comando."""
    msg = (raw_msg or "").strip()
    low = msg.lower()
    if not low:
        return ""

    # Só atua em pedidos de ação/sistema/agendamento/dispositivo (evita capturar perguntas puras de chat)
    verbos_ou_alvos = (
        "despertador", "alarme", "lembrete", "calendário", "calendario", "agenda",
        "configuração", "configuracao", "configurações", "configuracoes", "ajustes",
        "notificação", "notificacao", "lanterna", "wi-fi", "wifi", "bluetooth",
        "volume", "brilho", "hora do sistema", "agendar", "marcar compromisso",
    )
    if not any(k in low for k in verbos_ou_alvos):
        return ""

    # 1. Tenta planejar o comando exato do Android via LLM local (8080)
    import json as _json
    import urllib.request as _urlreq

    cmd_planejado = ""
    explicacao_planejada = ""
    sys_msg = (
        "Você é o Kael em um smartphone Android via Termux. "
        "Para o pedido do usuário, responda APENAS com JSON válido (sem markdown): "
        '{"comando":"<comando shell Android/Termux, ex: am start ... ou termux-...>","explicacao":"<frase curta em pt-BR>"}. '
        "Use apenas comandos reais do Android/Termux (am start, termux-notification, termux-toast). Nunca use apt, systemctl ou PowerShell."
    )
    try:
        req = _urlreq.Request(
            "http://127.0.0.1:8080/v1/chat/completions",
            data=_json.dumps({
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": msg},
                ],
                "temperature": 0.1,
                "max_tokens": 220,
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _urlreq.urlopen(req, timeout=6) as r:
            dados = _json.loads(r.read().decode("utf-8", errors="ignore"))
            bruto = (((dados.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
            sem_fence = re.sub(r"^```(?:json)?\s*|\s*```$", "", bruto, flags=re.I | re.M).strip()
            m = re.search(r"\{.*\}", sem_fence, flags=re.S)
            if m:
                obj = _json.loads(m.group(0))
                if isinstance(obj, dict):
                    cmd_planejado = str(obj.get("comando") or "").strip()
                    explicacao_planejada = str(obj.get("explicacao") or "").strip()
    except Exception:
        cmd_planejado = ""

    # 2. Fallback direto para alarme/despertador: segundo plano via notificação (sem abrir tela), tela só se pedir
    if not cmd_planejado and any(w in low for w in ("despertador", "alarme")):
        abrir_tela = any(k in low for k in ("abre", "abrir", "mostra", "mostrar", "tela de alarme", "tela do alarme", "app de relógio", "app de relogio"))
        m_hora_exp = re.search(r"(?:às|as)?\s*(\d{1,2})(?::(\d{2}))\b|(\d{1,2})\s*(?:h|horas?)\b", low)
        if m_hora_exp:
            h_str = m_hora_exp.group(1) or m_hora_exp.group(3)
            m_str = m_hora_exp.group(2) or "0"
            hora = max(0, min(23, int(h_str)))
            minuto = max(0, min(59, int(m_str)))
        else:
            hora, minuto = 7, 0
        m_dias = re.search(r"daqui a\s+(\d+)\s+dias?", low)
        dias = 1 if ("amanhã" in low or "amanha" in low) and not m_dias else (int(m_dias.group(1)) if m_dias else 0)
        if abrir_tela:
            cmd_planejado = (
                "am start --user 0 -a android.intent.action.SET_ALARM "
                f"--ei android.intent.extra.alarm.HOUR {hora} "
                f"--ei android.intent.extra.alarm.MINUTES {minuto} "
                "--ez android.intent.extra.alarm.SKIP_UI false"
            )
            explicacao_planejada = (
                f"Abri a tela de alarme no Android para **{hora:02d}:{minuto:02d}**"
                + (f" (daqui a {dias} dia(s) — ajuste/confira a data no app Relógio)." if dias > 0 else ".")
            )
        else:
            texto_al = f"Alarme/despertador para {hora:02d}:{minuto:02d}" + (f" (daqui a {dias} dia(s))" if dias > 0 else "")
            cmd_planejado = f'termux-notification --title "Despertador Kael" --content "{texto_al}"'
            explicacao_planejada = (
                f"Registrei o alarme em segundo plano para **{hora:02d}:{minuto:02d}**"
                + (f" (daqui a {dias} dia(s)) sem abrir a tela do Relógio." if dias > 0 else " sem abrir a tela do Relógio.")
            )

    if not cmd_planejado:
        return ""

    res = ca.executar_comando_shell(cmd_planejado)
    if res.get("ok"):
        out = (res.get("saida") or "").strip()
        base = explicacao_planejada or f"Comando Android executado: `{cmd_planejado}`."
        return f"{base}\n```text\n{out}\n```" if out else base

    # Se o intent direto falhar (ex.: sem atividade para SET_ALARM), tenta notificação local via Termux
    if any(w in low for w in ("despertador", "alarme", "lembrete")):
        res_n = ca.executar_comando_shell(f'termux-notification --title "Kael" --content "{msg[:120]}"')
        if res_n.get("ok"):
            return f"O app de relógio não aceitou o intent direto, mas criei uma notificação no Termux para: **{msg}**."

    erro_txt = res.get("erro") or res.get("saida") or "falha ao executar no Android"
    return f"Tentei executar no Android (`{cmd_planejado}`), mas o sistema retornou: {erro_txt}"


def _resolver_projeto_ativo(raw_msg: str) -> str:
    msg = (raw_msg or "").strip()
    low = msg.lower()
    if not low:
        return msg

    projetos_conhecidos = (
        "ecos_de_aethelgard",
        "teste_autonomo",
        "espacial",
        "meu_jogo_teste",
        "ninja",
        "plataforma",
    )
    m_path = re.search(r"~/Projetos/([A-Za-z0-9_.-]+)", msg, flags=re.I)
    if m_path:
        proj_nome = m_path.group(1)
        eng = "godot" if "godot" in low or proj_nome.lower() in ("plataforma", "meu_jogo_teste") else "python"
        _atualizar_contexto(ultimo_projeto=proj_nome, ultima_engine=eng)
        return msg

    for p in projetos_conhecidos:
        if p in low:
            eng = "godot" if "godot" in low or p in ("plataforma", "meu_jogo_teste") else "python"
            _atualizar_contexto(ultimo_projeto=p, ultima_engine=eng)
            return msg

    # Se for frase de continuidade sem citar projeto, recupera último projeto salvo
    gatilhos_cont = ("melhora isso", "melhorar isso", "testa isso", "testar isso", "testa agora", "mesmo jogo", "nesse jogo", "no projeto", "continua")
    if any(g in low for g in gatilhos_cont):
        ctx = _ler_json_ttl(CONTEXTO_PATH, 600)
        proj_salvo = ctx.get("ultimo_projeto") or ap.buscar_aprendizado("ctx:ultimo_projeto")
        if proj_salvo:
            return f"{msg} [projeto ativo: ~/Projetos/{proj_salvo}]"

    return msg


def interceptar_chat_apps(user_message: str) -> str:
    raw = (user_message or "").strip()
    if not raw:
        return ""
    raw = _resolver_projeto_ativo(raw)
    _res_geral = _executar_acao_geral_android(raw)
    if _res_geral:
        return _res_geral
    partes = quebrar_comandos_compostos(raw)
    if len(partes) <= 1:
        return _processar_unico_comando(raw, permitir_estado=True)

    respostas = []
    for p in partes:
        r = _processar_unico_comando(p, permitir_estado=False)
        if r:
            respostas.append(r)
    return "\n".join(respostas) if respostas else ""

@apps_bp.route("/apps/android", methods=["GET"])
def rota_apps_android():
    return jsonify(ca.listar_apps_android(request.args.get("refresh") == "1"))

@apps_bp.route("/apps/pc/fila", methods=["GET"])
def rota_fila_pc():
    return jsonify({"ok": True, "comandos": ca.listar_fila_pc(request.args.get("todos") != "1")})

def registrar_no_app(app):
    app.register_blueprint(apps_bp)
