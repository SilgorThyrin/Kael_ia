"""
reflexion_loop.py - Ciclo de Auto-Aprendizado do Kael
Arquitetura: Consultar → Planejar → Executar → Avaliar → Aprender → Iterar
Otimizado para 4GB RAM (usa FTS5 + cloud para raciocínio)
"""

import os
import json
import time
import logging
from datetime import datetime
from typing import Optional, Dict, List, Any

logger = logging.getLogger("reflexion_loop")

# Configurações do loop
MAX_TENTATIVAS = 3          # Máximo de iterações antes de desistir
SCORE_META = 80             # Meta de score (0-100) para considerar sucesso
DELAY_ENTRE_TENTATIVAS = 2  # Segundos entre iterações

def consultar_licoes_similares(descricao_tarefa: str) -> List[Dict[str, Any]]:
    """Busca no FTS5 lições aprendidas similares à tarefa atual."""
    try:
        from core import memoria_longo_prazo
        
        # Extrai palavras-chave da descrição (top 3 mais relevantes)
        palavras = descricao_tarefa.lower().split()
        palavras_chave = [p for p in palavras if len(p) > 3][:3]
        
        if not palavras_chave:
            return []
        
        # Busca usando OR para máxima cobertura
        termo_busca = " OR ".join(palavras_chave)
        resultados = memoria_longo_prazo.buscar_lembrancas(termo_busca, limite=3)
        
        logger.info(f"[REFLEXION] Consultadas {len(resultados)} lições similares para: {descricao_tarefa[:50]}")
        return resultados
    except Exception as e:
        logger.warning(f"[REFLEXION] Erro ao consultar lições: {e}")
        return []

def registrar_licao(tarefa: str, sucesso: bool, detalhes: str):
    """Registra uma lição aprendida (sucesso ou fracasso) no FTS5."""
    try:
        from core import memoria_longo_prazo
        
        tipo = "SUCESSO" if sucesso else "FRACASSO"
        contexto = f"Tarefa: {tarefa} | Resultado: {tipo}"
        
        memoria_longo_prazo.salvar_lembranca(
            conteudo=detalhes,
            contexto=contexto
        )
        logger.info(f"[REFLEXION] {tipo} registrado: {detalhes[:80]}")
        return True
    except Exception as e:
        logger.warning(f"[REFLEXION] Erro ao registrar lição: {e}")
        return False

def enriquecer_prompt_com_licoes(prompt_base: str, licoes: List[Dict]) -> str:
    """Injeta lições aprendidas no prompt de planejamento."""
    if not licoes:
        return prompt_base
    
    bloco_licoes = "\n\n⚠️ LIÇÕES APRENDIDAS ANTERIORES (EVITE REPETIR ESTES ERROS):\n"
    for i, licao in enumerate(licoes, 1):
        bloco_licoes += f"{i}. [{licao.get('data', 'data desconhecida')}] {licao.get('conteudo', '')[:150]}\n"
    
    bloco_licoes += "\nIMPORTANTE: Planeje uma abordagem que EVITE explicitamente os problemas listados acima.\n"
    
    return prompt_base + bloco_licoes

def executar_loop_completo(
    descricao_tarefa: str,
    funcao_planejar,
    funcao_executar,
    funcao_avaliar,
    ctx=None
) -> Dict[str, Any]:
    """
    Executa o ciclo Reflexion completo.
    
    Args:
        descricao_tarefa: O que o Kael deve fazer
        funcao_planejar: Callable(prompt) -> plano
        funcao_executar: Callable(plano) -> resultado_execucao
        funcao_avaliar: Callable(resultado) -> score (0-100)
        ctx: Contexto opcional do Kael
    
    Returns:
        Dict com status final, score, tentativas e lições aprendidas
    """
    log_loop = {
        "tarefa": descricao_tarefa,
        "tentativas": [],
        "score_final": 0,
        "status": "iniciando",
        "licoes_aprendidas": []
    }
    
    # FASE 1: Consultar memória de longo prazo
    logger.info(f"[REFLEXION] === INÍCIO DO LOOP: {descricao_tarefa[:60]} ===")
    licoes_anteriores = consultar_licoes_similares(descricao_tarefa)
    
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        logger.info(f"[REFLEXION] Tentativa {tentativa}/{MAX_TENTATIVAS}")
        
        # FASE 2: Planejar (com lições anteriores)
        prompt_base = f"Tarefa: {descricao_tarefa}"
        if tentativa > 1 and log_loop["tentativas"]:
            # Adiciona feedback da tentativa anterior
            ultimo_erro = log_loop["tentativas"][-1].get("erro", "")
            prompt_base += f"\n\nTENTATIVA ANTERIOR FALHOU: {ultimo_erro}\nTente uma abordagem DIFERENTE."
        
        prompt_enriquecido = enriquecer_prompt_com_licoes(prompt_base, licoes_anteriores)
        
        try:
            plano = funcao_planejar(prompt_enriquecido)
        except Exception as e:
            logger.error(f"[REFLEXION] Erro no planejamento: {e}")
            log_loop["tentativas"].append({
                "tentativa": tentativa,
                "erro": f"Falha no planejamento: {e}",
                "score": 0
            })
            continue
        
        # FASE 3: Executar
        try:
            resultado = funcao_executar(plano)
        except Exception as e:
            logger.error(f"[REFLEXION] Erro na execução: {e}")
            log_loop["tentativas"].append({
                "tentativa": tentativa,
                "plano": str(plano)[:200],
                "erro": f"Falha na execução: {e}",
                "score": 0
            })
            continue
        
        # FASE 4: Avaliar (Game Critic)
        try:
            score = funcao_avaliar(resultado)
        except Exception as e:
            logger.error(f"[REFLEXION] Erro na avaliação: {e}")
            score = 0
        
        # FASE 5: Registrar tentativa
        tentativa_log = {
            "tentativa": tentativa,
            "plano": str(plano)[:200],
            "score": score,
            "resultado": str(resultado)[:200] if resultado else None
        }
        
        # FASE 6: Aprender
        if score >= SCORE_META:
            # SUCESSO: registrar lição positiva
            registrar_licao(
                tarefa=descricao_tarefa,
                sucesso=True,
                detalhes=f"Solução eficaz (score {score}/100): {str(resultado)[:150]}"
            )
            log_loop["status"] = "sucesso"
            log_loop["score_final"] = score
            log_loop["tentativas"].append(tentativa_log)
            logger.info(f"[REFLEXION] ✅ SUCESSO na tentativa {tentativa} (score: {score})")
            break
        else:
            # FRACASSO: registrar lição negativa
            erro_desc = f"Score baixo ({score}/100). Resultado: {str(resultado)[:100]}"
            tentativa_log["erro"] = erro_desc
            registrar_licao(
                tarefa=descricao_tarefa,
                sucesso=False,
                detalhes=erro_desc
            )
            log_loop["tentativas"].append(tentativa_log)
            logger.info(f"[REFLEXION] ⚠️ Score {score} < {SCORE_META}. Tentando novamente...")
            
            if tentativa < MAX_TENTATIVAS:
                time.sleep(DELAY_ENTRE_TENTATIVAS)
    
    # FASE 7: Status final
    if log_loop["status"] != "sucesso":
        log_loop["status"] = "falha_apos_max_tentativas"
        if log_loop["tentativas"]:
            log_loop["score_final"] = log_loop["tentativas"][-1]["score"]
        logger.warning(f"[REFLEXION] ❌ Falha após {MAX_TENTATIVAS} tentativas")
    
    logger.info(f"[REFLEXION] === FIM DO LOOP: status={log_loop['status']}, score={log_loop['score_final']} ===")
    return log_loop
