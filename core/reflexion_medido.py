"""#5 Reflexion Medido + Handoff: tracking de eficácia das lições + handoff de contexto."""
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

TRACKING_PATH = Path("data/licoes_tracking.json")
HANDOFF_THRESHOLD = 0.8  # 80% do contexto


def _hash_licao(tarefa: str, detalhes: str) -> str:
    """Gera ID único para uma lição."""
    texto = f"{tarefa}:{detalhes[:100]}"
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def _carregar_tracking() -> Dict:
    """Carrega tracking de lições."""
    if TRACKING_PATH.exists():
        try:
            with open(TRACKING_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _salvar_tracking(tracking: Dict):
    """Salva tracking de lições."""
    TRACKING_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TRACKING_PATH, 'w', encoding='utf-8') as f:
        json.dump(tracking, f, ensure_ascii=False, indent=2)


def registrar_licao_medida(tarefa: str, sucesso: bool, detalhes: str, licao_id: str = None) -> str:
    """
    Registra lição com tracking de eficácia.
    Retorna licao_id para uso posterior.
    """
    # Chama o registrador original (aditivo)
    from core import reflexion_loop
    reflexion_loop.registrar_licao(tarefa, sucesso, detalhes)
    
    # Tracking
    if licao_id is None:
        licao_id = _hash_licao(tarefa, detalhes)
    
    tracking = _carregar_tracking()
    
    if licao_id not in tracking:
        tracking[licao_id] = {
            "tarefa": tarefa,
            "detalhes": detalhes[:200],
            "criado_em": datetime.now().isoformat(),
            "vezes_aplicada": 0,
            "vezes_sucesso": 0,
            "vezes_falha": 0,
            "eficacia": 0.0
        }
    
    tracking[licao_id]["vezes_aplicada"] += 1
    if sucesso:
        tracking[licao_id]["vezes_sucesso"] += 1
    else:
        tracking[licao_id]["vezes_falha"] += 1
    
    # Calcula eficácia
    total = tracking[licao_id]["vezes_sucesso"] + tracking[licao_id]["vezes_falha"]
    if total > 0:
        tracking[licao_id]["eficacia"] = tracking[licao_id]["vezes_sucesso"] / total
    
    _salvar_tracking(tracking)
    return licao_id


def podar_licoes_ineficazes(threshold_eficacia: float = 0.3, min_usos: int = 5) -> int:
    """
    Remove lições com eficácia < threshold após min_usos aplicações.
    Retorna número de lições podadas.
    """
    tracking = _carregar_tracking()
    podadas = 0
    
    for licao_id, dados in list(tracking.items()):
        if dados["vezes_aplicada"] >= min_usos and dados["eficacia"] < threshold_eficacia:
            del tracking[licao_id]
            podadas += 1
    
    if podadas > 0:
        _salvar_tracking(tracking)
    
    return podadas


def estatisticas_licoes() -> Dict:
    """Retorna estatísticas das lições rastreadas."""
    tracking = _carregar_tracking()
    
    if not tracking:
        return {"total": 0, "eficacia_media": 0.0}
    
    total = len(tracking)
    eficacia_media = sum(d["eficacia"] for d in tracking.values()) / total
    podaveis = sum(1 for d in tracking.values() if d["vezes_aplicada"] >= 5 and d["eficacia"] < 0.3)
    
    return {
        "total": total,
        "eficacia_media": round(eficacia_media, 2),
        "podaveis": podaveis,
        "mais_eficazes": sorted(
            [{"id": k, "eficacia": v["eficacia"], "usos": v["vezes_aplicada"]} for k, v in tracking.items()],
            key=lambda x: x["eficacia"],
            reverse=True
        )[:5]
    }


def verificar_handoff(contexto_chars: int, max_chars: int) -> Dict:
    """
    Verifica se o contexto ultrapassou 80% do limite.
    Retorna {precisa_handoff, percentual_uso, acao_recomendada}.
    """
    percentual = contexto_chars / max_chars if max_chars > 0 else 0
    
    if percentual >= HANDOFF_THRESHOLD:
        return {
            "precisa_handoff": True,
            "percentual_uso": round(percentual, 2),
            "acao_recomendada": "sumarizar_historico",
            "chars_usados": contexto_chars,
            "chars_limite": max_chars
        }
    
    return {
        "precisa_handoff": False,
        "percentual_uso": round(percentual, 2),
        "acao_recomendada": "continuar"
    }


def sumarizar_historico(historico: List[Dict], llm=None) -> str:
    """
    Sumariza o histórico via LLM para handoff.
    Retorna resumo conciso.
    """
    if not historico:
        return ""
    
    # Monta texto para sumarização
    mensagens = []
    for msg in historico[-20:]:  # Últimas 20 mensagens
        role = msg.get("role", "user")
        content = msg.get("content", "")[:200]  # Trunca cada mensagem
        mensagens.append(f"{role}: {content}")
    
    texto = "\n".join(mensagens)
    
    if llm is None:
        # Fallback: resumo simples
        return f"[Resumo de {len(historico)} mensagens] {mensagens[0] if mensagens else ''}"
    
    try:
        prompt = f"""Sumarize este histórico de conversa em um parágrafo conciso (máx 150 palavras):

{texto}

Responda APENAS com o resumo."""
        
        return llm(prompt).strip()
    except Exception:
        return f"[Resumo de {len(historico)} mensagens]"


def executar_handoff(historico: List[Dict], compressor=None, llm=None) -> Dict:
    """
    Executa handoff completo: sumariza histórico e reinicia contexto.
    Retorna {resumo, historico_reiniciado, chars_economizados}.
    """
    # Sumariza
    resumo = sumarizar_historico(historico, llm)
    
    # Reinicia histórico (mantém só última mensagem)
    historico_reiniciado = [historico[-1]] if historico else []
    
    # Calcula economia
    chars_original = sum(len(m.get("content", "")) for m in historico)
    chars_novo = len(resumo) + sum(len(m.get("content", "")) for m in historico_reiniciado)
    chars_economizados = chars_original - chars_novo
    
    return {
        "resumo": resumo,
        "historico_reiniciado": historico_reiniciado,
        "chars_economizados": chars_economizados,
        "percentual_reducao": round((chars_economizados / chars_original * 100) if chars_original > 0 else 0, 1)
    }
