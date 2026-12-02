# -*- coding: utf-8 -*-
"""
Memória de Trabalho Conversacional (Working Memory) do Kael.
Mantém continuidade entre turnos naturais (elipses, pronomes, continuações)
e extrai preferências/decisões do usuário automaticamente.
"""
import json
import re
import threading
from datetime import datetime
from pathlib import Path

STATE_PATH = Path.home() / "Kael_ia" / "data" / "estado_conversa.json"
_LOCK = threading.Lock()

_DEFAULT_STATE = {
    "projeto_ativo": "",
    "ultimo_topico": "",
    "ultima_linguagem": "",
    "ultimo_eh_codigo": False,
    "ultimo_nivel": "simples",
    "resumo_ultimo_turno": "",
    "atualizado_em": "",
}

_GATILHOS_CONTINUACAO = (
    "isso", "disso", "nisso", "aquilo", "lá", "la", "nele", "nela",
    "continua", "continue", "prossegue", "segue", "vai nessa", "manda ver",
    "faz isso", "faça isso", "aplica", "muda", "altere", "troca", "ajusta",
    "aumenta", "diminui", "melhora", "otimiza", "simplifica", "explica melhor",
    "e agora", "e se", "e no ", "e na ", "e o ", "e a ", "por que", "porque",
    "como assim", "não entendi", "nao entendi", "mais detalhes", "detalha",
)


def carregar_estado_conversa() -> dict:
    with _LOCK:
        try:
            if STATE_PATH.is_file():
                data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    merged = dict(_DEFAULT_STATE)
                    merged.update(data)
                    return merged
        except Exception:
            pass
        return dict(_DEFAULT_STATE)


def salvar_estado_conversa(estado: dict):
    with _LOCK:
        try:
            STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
            estado["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
            STATE_PATH.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass


def detectar_projeto_na_mensagem(msg: str) -> str:
    low = (msg or "").lower()
    if any(k in low for k in ("aethelgard", "ecos", "roblox", "luau", "mount", "fasttravel", "teleporte")):
        return str(Path.home() / "Projetos" / "Ecos_de_Aethelgard")
    if any(k in low for k in ("kael_ia", "kael ia", "api_server", "llama-server", "termux", "blueprint", "reasoning")):
        return str(Path.home() / "Kael_ia")
    m_path = re.search(r"(/[A-Za-z0-9_./-]+|~/[A-Za-z0-9_./-]+)", msg or "")
    if m_path:
        return str(Path(m_path.group(1)).expanduser())
    return ""


def eh_continuacao_natural(msg: str) -> bool:
    low = (msg or "").lower().strip()
    palavras = low.split()
    if len(palavras) <= 6:
        return True
    return any(g in low for g in _GATILHOS_CONTINUACAO)


def resolver_contexto_turno(msg: str, eh_codigo_atual: bool) -> dict:
    """
    Resolve projeto ativo, continuidade de código/arquitetura e monta o resumo
    de foco vivo para o LLM entender referências implícitas.
    """
    estado = carregar_estado_conversa()
    projeto_msg = detectar_projeto_na_mensagem(msg)
    continuacao = eh_continuacao_natural(msg)

    projeto_efetivo = projeto_msg or (estado.get("projeto_ativo") if continuacao else "")
    eh_codigo_efetivo = eh_codigo_atual or (bool(estado.get("ultimo_eh_codigo")) and continuacao)
    nivel_anterior = estado.get("ultimo_nivel", "simples")
    if nivel_anterior == "clarificacao" and continuacao:
        nivel_herdado = "analitica"
    else:
        nivel_herdado = nivel_anterior if continuacao else "simples"

    linhas_foco = []
    if projeto_efetivo:
        linhas_foco.append(f"- Projeto em foco: {projeto_efetivo}")
    if estado.get("ultimo_topico") and continuacao:
        linhas_foco.append(f"- Assunto em andamento: {estado['ultimo_topico']}")
    if estado.get("resumo_ultimo_turno") and continuacao:
        linhas_foco.append(f"- Última resposta do Kael (contexto para pronomes como 'isso'/'lá'): {estado['resumo_ultimo_turno']}")

    bloco_foco = ""
    if linhas_foco:
        bloco_foco = (
            "ESTADO VIVO DA CONVERSA (use para entender referências implícitas sem pedir repetição):\n"
            + "\n".join(linhas_foco)
        )

    return {
        "projeto_efetivo": projeto_efetivo,
        "eh_codigo_efetivo": eh_codigo_efetivo,
        "continuacao": continuacao,
        "nivel_herdado": nivel_herdado,
        "bloco_foco": bloco_foco,
    }


def _extrair_e_salvar_fatos_naturais(user_msg: str):
    """Detecta preferências ou decisões explícitas na conversa e persiste no FTS5."""
    txt = (user_msg or "").strip()
    if len(txt) < 12 or len(txt) > 300:
        return
    low = txt.lower()
    marcadores = (
        "prefiro ", "eu prefiro ", "quero que você ", "quero que voce ",
        "sempre use ", "nunca use ", "vamos usar ", "decidi usar ",
        "meu objetivo é ", "meu objetivo e ", "no meu projeto ",
    )
    if any(m in low for m in marcadores):
        try:
            from core.memoria_longo_prazo import resumir_e_salvar_se_novo
            resumir_e_salvar_se_novo("Preferência/Decisão do usuário", txt)
        except Exception:
            pass



def _arquivar_topico_anterior_se_trocou(nova_msg: str) -> str:
    """Se a nova mensagem inicia um assunto diferente, sintetiza o tópico anterior e salva no FTS5."""
    try:
        ctx = resolver_contexto_turno(nova_msg)
        if ctx.get("continuacao"):
            return ""
        arq_estado = globals().get("ESTADO_PATH") or (Path(__file__).resolve().parent.parent / "data" / "estado_conversa.json")
        if not Path(arq_estado).is_file():
            return ""
        ant = json.loads(Path(arq_estado).read_text(encoding="utf-8"))
        assunto = str(
            ant.get("assunto_atual")
            or ant.get("topico_atual")
            or ant.get("ultimo_assunto")
            or ant.get("ultima_pergunta")
            or ""
        ).strip()
        if len(assunto) < 6:
            return ""

        partes = []
        proj = str(ant.get("projeto_atual") or ant.get("projeto_efetivo") or "").strip()
        if proj:
            partes.append(f"Projeto: {proj}")
        partes.append(f"Assunto: {assunto[:100]}")

        arq = str(ant.get("arquivo_foco") or "").strip()
        if arq:
            partes.append(f"Arquivo: {arq}")

        dec = str(ant.get("ultima_decisao") or ant.get("ultimo_resumo") or "").strip()
        if dec:
            partes.append(f"Decisão: {dec[:140]}")

        resumo = "[Tópico] " + " | ".join(partes)
        from core.memoria_longo_prazo import registrar_resumo_topico
        if registrar_resumo_topico(resumo):
            return resumo
    except Exception:
        pass
    return ""


def registrar_turno_completo(
    user_msg: str,
    assistant_reply: str,
    projeto_efetivo: str = "",
    eh_codigo: bool = False,
    nivel: str = "simples",
):
    _arquivar_topico_anterior_se_trocou(user_msg)
    """Salva a resposta do assistente na sessão e atualiza o estado vivo da conversa."""
    try:
        from core.memoria_sessao import adicionar_troca
        if assistant_reply and not assistant_reply.startswith("[local] erro"):
            adicionar_troca("assistant", assistant_reply[:1200])
    except Exception:
        pass

    _extrair_e_salvar_fatos_naturais(user_msg)

    estado = carregar_estado_conversa()
    if projeto_efetivo:
        estado["projeto_ativo"] = projeto_efetivo

    topico_limpo = re.sub(r"\s+", " ", (user_msg or "").strip())[:110]
    if topico_limpo and not eh_continuacao_natural(user_msg):
        estado["ultimo_topico"] = topico_limpo
    elif not estado.get("ultimo_topico"):
        estado["ultimo_topico"] = topico_limpo

    estado["ultimo_eh_codigo"] = bool(eh_codigo)
    estado["ultimo_nivel"] = nivel
    if "```lua" in (assistant_reply or "").lower():
        estado["ultima_linguagem"] = "luau"
    elif "```python" in (assistant_reply or "").lower():
        estado["ultima_linguagem"] = "python"

    resumo_resp = re.sub(r"```.*?```", "[bloco de código]", assistant_reply or "", flags=re.DOTALL)
    resumo_resp = re.sub(r"\s+", " ", resumo_resp).strip()[:240]
    if resumo_resp:
        estado["resumo_ultimo_turno"] = resumo_resp

    salvar_estado_conversa(estado)
