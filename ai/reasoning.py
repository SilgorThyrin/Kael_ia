# -*- coding: utf-8 -*-
"""
Motor Cognitivo e de Raciocínio do Kael (ai/reasoning.py).
Integra:
1. Classificação de complexidade e orçamento adaptativo de tokens.
2. Injeção de regras de pensamento + lições passadas (Reflexion FTS5).
3. Verificação automática de sintaxe (Python/Luau) com auto-correção (Self-Refine).
"""
import re
from pathlib import Path
from typing import Callable, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
REGRAS_PATH = BASE_DIR / "kael_knowledge" / "regras_pensamento.md"

_REGRAS_CACHE = {"mtime": 0.0, "texto": ""}


def carregar_regras_pensamento() -> str:
    try:
        if REGRAS_PATH.is_file():
            mtime = REGRAS_PATH.stat().st_mtime
            if mtime != _REGRAS_CACHE["mtime"]:
                _REGRAS_CACHE["texto"] = REGRAS_PATH.read_text(encoding="utf-8").strip()
                _REGRAS_CACHE["mtime"] = mtime
            return _REGRAS_CACHE["texto"]
    except Exception:
        pass
    return (
        "1. Valide fatos reais antes de afirmar.\n"
        "2. Revise entradas, caminhos e sintaxe antes de gerar código.\n"
        "3. Nunca apague arquivos sem diagnóstico e confirmação."
    )


def analisar_tarefa(msg: str, motor_inicial: str, eh_codigo: bool) -> dict:
    """Define complexidade, motor ideal e orçamento de tokens/temperatura."""
    low = (msg or "").lower().strip()
    palavras = len(low.split())

    gatilhos_arquiteto = (
        "arquitetura", "refator", "planej", "roadmap", "gdd",
        "sistema completo", "multi-arquivo", "ecos de aethelgard",
        "estruture", "estrutura", "pipeline", "otimiz",
    )
    if any(g in low for g in gatilhos_arquiteto) or palavras > 35:
        nivel = "arquitetura"
        max_tokens = 1100
        temperature = 0.3
    elif eh_codigo or any(k in low for k in ("analise", "explique", "como funciona", "corrija", "implemente", "crie")):
        nivel = "analitica"
        max_tokens = 850
        temperature = 0.2
    else:
        nivel = "simples"
        max_tokens = 280
        temperature = 0.25

    motor = motor_inicial
    # Se for tarefa complexa e não sensível, prioriza cloud para raciocínio profundo
    if nivel == "arquitetura" and motor_inicial == "cloud":
        motor = "cloud"

    return {
        "nivel": nivel,
        "motor": motor,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }


def construir_prompt_cognitivo(
    base_prompt: str,
    msg: str,
    nivel: str,
    think: bool = True,
) -> Tuple[str, list[str]]:
    """Enriquece o system prompt com regras de pensamento, lições FTS5 e protocolo CoT."""
    etapas = []
    partes = [base_prompt]

    regras = carregar_regras_pensamento()
    if regras:
        partes.append(f"REGRAS OPERACIONAIS OBRIGATÓRIAS:\n{regras}")

    # Consulta lições aprendidas similares via Reflexion Loop (FTS5)
    try:
        from core.reflexion_loop import consultar_licoes_similares
        licoes = consultar_licoes_similares(msg)
        if licoes:
            etapas.append(f"Memória episódica: {len(licoes)} lição(ões) similar(es) consultada(s).")
            linhas_licoes = ["LIÇÕES APRENDIDAS ANTERIORMENTE (EVITE REPETIR ERROS):"]
            for idx, l in enumerate(licoes[:3], 1):
                conteudo = str(l.get("conteudo", "")).strip()[:160]
                if conteudo:
                    linhas_licoes.append(f"- {idx}. {conteudo}")
            partes.append("\n".join(linhas_licoes))
    except Exception:
        pass

    if think and nivel in ("analitica", "arquitetura"):
        partes.append(
            "PROTOCOLO DE RACIOCÍNIO (seja objetivo):\n"
            "Antes da resposta final, estruture mentalmente em <think>:\n"
            "1) FATOS: apenas caminhos, arquivos e erros comprovados no contexto.\n"
            "2) RISCOS: possíveis falhas de sintaxe, nulos ou permissões.\n"
            "3) PLANO: passos mínimos e diretos para resolver."
        )

    return "\n\n".join(partes), etapas


def _validar_blocos_codigo(resposta: str) -> list[str]:
    """Valida sintaxe de blocos ```python e ```lua/luau na resposta gerada."""
    erros = []
    blocos = re.findall(r"```(python|py|lua|luau)\s*\n(.*?)```", resposta or "", re.DOTALL | re.IGNORECASE)
    for lang, codigo in blocos:
        lang_low = lang.lower()
        if lang_low in ("python", "py"):
            try:
                compile(codigo, "<kael_generated>", "exec")
            except SyntaxError as exc:
                erros.append(f"Python SyntaxError linha {exc.lineno}: {exc.msg}")
        elif lang_low in ("lua", "luau"):
            # Verificação estrutural rápida de blocos Luau (function/if/for/while vs end)
            aberturas = len(re.findall(r"\b(function|if|for|while)\b", codigo))
            fechamentos = len(re.findall(r"\bend\b", codigo))
            if aberturas != fechamentos:
                erros.append(f"Luau desbalanceado: {aberturas} abertura(s) vs {fechamentos} 'end'")
    return erros


def verificar_e_refinar(
    msg: str,
    resposta: str,
    sys_prompt: str,
    gerar_fn: Callable[[str, str, int], str],
    max_tokens: int,
) -> Tuple[str, list[str]]:
    """
    Executa auto-verificação de código na resposta. Se encontrar erro de sintaxe,
    realiza 1 ciclo de auto-correção e registra a lição no FTS5.
    """
    etapas = []
    erros = _validar_blocos_codigo(resposta)
    if not erros:
        return resposta, etapas

    diagnostico = "; ".join(erros)
    etapas.append(f"Auto-verificação detectou falha ({diagnostico}). Refinando resposta...")

    prompt_correcao = (
        f"Pedido original: {msg}\n\n"
        f"Sua resposta anterior continha o(s) seguinte(s) erro(s) técnico(s): {diagnostico}.\n"
        f"Resposta anterior:\n{resposta[:1800]}\n\n"
        "Corrija o código mantendo a resposta direta e completa."
    )
    try:
        refinada = gerar_fn(prompt_correcao, sys_prompt, max_tokens)
        erros_pos = _validar_blocos_codigo(refinada)
        if refinada and not erros_pos:
            etapas.append("Auto-correção concluída com sucesso (sintaxe validada).")
            try:
                from core.reflexion_loop import registrar_licao
                registrar_licao(msg[:80], True, f"Auto-correção aplicada após: {diagnostico}")
            except Exception:
                pass
            return refinada, etapas
        else:
            try:
                from core.reflexion_loop import registrar_licao
                registrar_licao(msg[:80], False, f"Falha persistente de sintaxe: {diagnostico}")
            except Exception:
                pass
    except Exception as exc:
        etapas.append(f"Falha no refinamento automático: {exc}")

    return resposta, etapas
