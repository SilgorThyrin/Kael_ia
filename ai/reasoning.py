# -*- coding: utf-8 -*-
"""
Motor Cognitivo e de Raciocínio do Kael (ai/reasoning.py).
Integra:
1. Classificação de complexidade e orçamento adaptativo de tokens.
2. Injeção de regras de pensamento + lições passadas (Reflexion FTS5).
3. Auditoria estática real (Python compile + scripts/validar_luau.py) com auto-correção.
4. Bloqueio de alucinação de execução quando nenhuma ferramenta rodou no turno.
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


def analisar_tarefa(msg: str, motor_inicial: str, eh_codigo: bool, nivel_herdado: str = 'simples') -> dict:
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
    elif nivel_herdado in ("analitica", "arquitetura"):
        nivel = nivel_herdado
        max_tokens = 850 if nivel == "analitica" else 1100
        temperature = 0.25
    else:
        nivel = "simples"
        max_tokens = 320
        temperature = 0.25

    motor = motor_inicial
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

    try:
        from core.memoria_longo_prazo import buscar_contexto_conversacional
        licoes = buscar_contexto_conversacional(msg, limite=3)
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
            "2) RISCOS: possíveis falhas de sintaxe, APIs legadas (tick/wait/spawn), nulos ou permissões.\n"
            "3) PLANO: passos mínimos e diretos para resolver sem fingir execuções não realizadas."
        )

    return "\n\n".join(partes), etapas


def _validar_blocos_codigo(resposta: str) -> list[str]:
    """Valida blocos ```python e ```lua/luau usando compilação Python e scripts/validar_luau.py."""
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
            try:
                from scripts.validar_luau import validar_codigo_luau
                avisos_luau = validar_codigo_luau(codigo)
                # Filtra apenas alertas críticos de sintaxe ou APIs legadas (tick/wait/spawn)
                for av in avisos_luau:
                    if any(k in av for k in ("desbalanceamento", "tick()", "wait()", "spawn()", "delay()", "sem ser declarada")):
                        erros.append(f"Luau ({av})")
            except Exception:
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
    Executa auto-verificação de código na resposta. Se encontrar erro de sintaxe ou API legada,
    realiza 1 ciclo de auto-correção e registra a lição no FTS5.
    """
    etapas = []
    # Upgrade determinístico rápido de APIs legadas dentro de blocos Lua/Luau
    def _upgrade_luau_block(m):
        lang, body = m.group(1), m.group(2)
        body = re.sub(r"\btick\s*\(\s*\)", "os.clock()", body)
        body = re.sub(r"(?<!task\.)\bwait\s*\(", "task.wait(", body)
        return f"```{lang}\n{body}```"

    resposta = re.sub(r"```(lua|luau)\s*\n(.*?)```", _upgrade_luau_block, resposta or "", flags=re.DOTALL | re.IGNORECASE)
    erros = _validar_blocos_codigo(resposta)
    if not erros:
        return resposta, etapas

    diagnostico = "; ".join(erros)
    etapas.append(f"Auto-verificação detectou falha ({diagnostico}). Refinando resposta...")

    prompt_correcao = (
        f"Pedido original: {msg}\n\n"
        f"Sua resposta anterior continha o(s) seguinte(s) problema(s) técnico(s): {diagnostico}.\n"
        f"Resposta anterior:\n{resposta[:1800]}\n\n"
        "Corrija o código usando padrões modernos (ex.: task.wait, os.clock, task.spawn em Luau) "
        "mantendo a resposta direta e sem afirmar que salvou ou executou arquivos."
    )
    try:
        refinada = gerar_fn(prompt_correcao, sys_prompt, max_tokens)
        erros_pos = _validar_blocos_codigo(refinada)
        if refinada and not erros_pos:
            etapas.append("Auto-correção concluída com sucesso (código validado).")
            try:
                from core.reflexion_loop import registrar_licao
                registrar_licao(msg[:80], True, f"Auto-correção aplicada após: {diagnostico}")
            except Exception:
                pass
            return refinada, etapas
        else:
            try:
                from core.reflexion_loop import registrar_licao
                registrar_licao(msg[:80], False, f"Falha persistente: {diagnostico}")
            except Exception:
                pass
    except Exception as exc:
        etapas.append(f"Falha no refinamento automático: {exc}")

    return resposta, etapas


def sanitizar_teatro_execucao(resposta: str, executou_ferramenta: bool = False) -> str:
    """
    Impede o modelo de afirmar que salvou, editou ou executou testes/comandos
    quando nenhuma ferramenta foi acionada de fato no turno.
    """
    if executou_ferramenta or not isinstance(resposta, str) or not resposta.strip():
        return resposta

    substituicoes = [
        (r"(?i)\bj[aá]\s+estou\s+rodando\s+o\s+`?executar_testes\.py`?[^.\n]*\.?", "Para validar no sandbox, execute `python3 sandbox_testes/executar_testes.py`."),
        (r"(?i)\bvou\s+salvar\s+este\s+arquivo\s+em\s+(`[^`]+`|[~/A-Za-z0-9_./-]+)\s*:?", r"Sugestão de caminho para salvar este arquivo: \1:"),
        (r"(?i)\b(salvei|gravei|criei)\s+o\s+arquivo\s+em\s+(`[^`]+`|[~/A-Za-z0-9_./-]+)", r"Código pronto para salvar em \2"),
        (r"(?i)\bj[aá]\s+(executei|rodei|apliquei)\s+(os\s+testes|o\s+script|as\s+altera[cç][oõ]es)[^.\n]*\.?", "As alterações acima estão prontas para revisão e execução."),
    ]
    out = resposta
    for pat, rep in substituicoes:
        out = re.sub(pat, rep, out)
    return out
