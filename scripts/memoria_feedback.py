import os
import json
from datetime import datetime

ARQ_APRENDIZADO = os.path.expanduser("~/Kael_ia/data/aprendizado_kael.json")


def _carregar():
    if not os.path.exists(ARQ_APRENDIZADO):
        return {"regras": [], "feedback_rotas": {}, "historico_recente": []}
    try:
        with open(ARQ_APRENDIZADO, "r", encoding="utf-8") as fp:
            dados = json.load(fp)
        if not isinstance(dados, dict):
            dados = {"regras": []}
    except Exception:
        dados = {"regras": []}

    dados.setdefault("feedback_rotas", {})
    dados.setdefault("historico_recente", [])
    return dados


def _salvar(dados):
    os.makedirs(os.path.dirname(ARQ_APRENDIZADO), exist_ok=True)
    tmp = ARQ_APRENDIZADO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fp:
        json.dump(dados, fp, ensure_ascii=False, indent=2)
    os.replace(tmp, ARQ_APRENDIZADO)


def registrar_execucao(categoria, rota, sucesso, intent="", detalhe=""):
    """Registra resultado real no Android para ajustar prioridades sem editar código."""
    dados = _carregar()
    chave = f"{categoria}:{rota}"
    stats = dados["feedback_rotas"].setdefault(chave, {
        "categoria": categoria,
        "rota": rota,
        "sucessos": 0,
        "falhas": 0,
        "ultimo_erro": "",
        "atualizado_em": ""
    })

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if sucesso:
        stats["sucessos"] += 1
    else:
        stats["falhas"] += 1
        if detalhe:
            stats["ultimo_erro"] = detalhe[:180]
    stats["atualizado_em"] = agora

    dados["historico_recente"].append({
        "ts": agora,
        "categoria": categoria,
        "rota": rota,
        "intent": intent[:80],
        "ok": bool(sucesso),
        "detalhe": detalhe[:140]
    })
    dados["historico_recente"] = dados["historico_recente"][-40:]
    _salvar(dados)
    return stats


def ranquear_rotas(categoria, candidatos):
    """Ordena rotas candidatas pela taxa histórica de sucesso (priorizando leveza)."""
    dados = _carregar()
    fb = dados.get("feedback_rotas", {})

    def score(rota):
        st = fb.get(f"{categoria}:{rota}")
        if not st:
            return 0.75  # neutro positivo para rotas ainda não testadas
        total = st["sucessos"] + st["falhas"]
        return (st["sucessos"] + 3) / (total + 4)

    return sorted(candidatos, key=score, reverse=True)


def sugerir_proximo_passo(categoria, contexto=None):
    """Gera sugestão encadeada leve sem acionar o modelo 8080."""
    ctx = contexto or {}
    proj = ctx.get("ultimo_projeto") or "projeto ativo"
    if categoria == "codigo_salvo":
        return f"Quer que eu liste os scripts de '{proj}' ou rode uma checagem completa antes de sincronizar?"
    if categoria == "alarme_agendado":
        return "Notificação registrada em segundo plano (motor 8080 em repouso). Precisa ajustar o horário ou criar outro lembrete?"
    if categoria == "midia_controle":
        return "Comando de mídia executado em segundo plano. Quer abrir o player ou ajustar o volume?"
    return ""


def resumo_feedback(limite=10):
    """Retorna estatísticas consolidadas de sucessos e falhas reais no Android."""
    dados = _carregar()
    fb = dados.get("feedback_rotas", {})
    if not fb:
        return "Ainda não há registros de execução em feedback_rotas."
    linhas = []
    for chave, st in list(fb.items())[:limite]:
        tot = st["sucessos"] + st["falhas"]
        taxa = int(round((st["sucessos"] / tot) * 100)) if tot else 0
        extra = f" | último erro: {st['ultimo_erro']}" if st.get("ultimo_erro") else ""
        linhas.append(f"- **{chave}**: {st['sucessos']}/{tot} ok ({taxa}%){extra}")
    return "\n".join(linhas)


def resolver_escopo_contexto(texto, contexto=None):
    """Diferencia edição no projeto de jogo ativo, arquivos de ~/Kael_ia ou ação Android."""
    low = (texto or "").lower()
    ctx = contexto or {}
    projetos_conhecidos = ("ecos_de_aethelgard", "aethelgard", "plataforma", "ninja", "espacial", "meu_jogo_teste")
    arquivos_kael = ("kael_ia", "api_server", "chat_routes", "kael_apps_router", "controle_apps", "kael_chat.html", "kael_app")

    if any(k in low for k in arquivos_kael) or "~/kael_ia" in low:
        return {"escopo": "sistema_kael", "alvo": "~/Kael_ia"}
    for p in projetos_conhecidos:
        if p in low:
            nome = "Ecos_de_Aethelgard" if "aethelgard" in p else p
            return {"escopo": "projeto_jogo", "alvo": nome}
    if any(ext in low for ext in (".gd", ".luau", ".lua", "cena", "jogador", "inimigo", "fase", "jogo")):
        return {"escopo": "projeto_jogo", "alvo": ctx.get("ultimo_projeto") or "Ecos_de_Aethelgard"}
    return {"escopo": "geral", "alvo": ctx.get("ultimo_projeto") or ""}
