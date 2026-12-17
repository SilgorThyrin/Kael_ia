"""#31 Painel de Clientes Simulados: personas de jogadores avaliam o jogo gerado."""
import json
from typing import List, Dict
from datetime import datetime

# Personas de jogadores
PERSONAS = {
    "casual": {
        "nome": "Casual",
        "descricao": "Joga para relaxar, gosta de tutorial claro e dificuldade progressiva",
        "criterios": ["tutorial_claro", "dificuldade_progressiva", "feedback_visual", "acessibilidade"],
        "pesos": [0.3, 0.3, 0.2, 0.2]
    },
    "hardcore": {
        "nome": "Hardcore",
        "descricao": "Busca desafio, mecânicas profundas e mastery",
        "criterios": ["desafio", "profundidade_mecanicas", "replayability", "skill_ceiling"],
        "pesos": [0.3, 0.3, 0.2, 0.2]
    },
    "speedrunner": {
        "nome": "Speedrunner",
        "descricao": "Otimiza rotas, busca skips e mecânicas rápidas",
        "criterios": ["otimizacao_rotas", "skips_possiveis", "mecanicas_rapidas", "consistencia"],
        "pesos": [0.3, 0.3, 0.2, 0.2]
    },
    "explorador": {
        "nome": "Explorador",
        "descricao": "Gosta de lore, mundo aberto e segredos",
        "criterios": ["lore_rico", "mundo_aberto", "segredos", "imersao"],
        "pesos": [0.3, 0.3, 0.2, 0.2]
    },
    "competitivo": {
        "nome": "Competitivo",
        "descricao": "Foca em balanceamento, ranked e fairness",
        "criterios": ["balanceamento", "fairness", "ranked_sistema", "meta_diversidade"],
        "pesos": [0.3, 0.3, 0.2, 0.2]
    }
}


def avaliar_jogo_casual(descricao_jogo: str) -> Dict:
    """Avalia jogo do ponto de vista Casual."""
    # Heurísticas simples baseadas em keywords
    texto = descricao_jogo.lower()
    
    notas = {
        "tutorial_claro": 7 if "tutorial" in texto or "inicio" in texto else 5,
        "dificuldade_progressiva": 8 if "facil" in texto or "progressao" in texto else 6,
        "feedback_visual": 7 if "visual" in texto or "efeito" in texto else 5,
        "acessibilidade": 6 if "acessivel" in texto or "simples" in texto else 5
    }
    
    nota_final = sum(notas.values()) / len(notas)
    
    feedback = "Jogo parece acessível. " if notas["acessibilidade"] >= 6 else "Pode ser confuso para iniciantes. "
    feedback += "Tutorial necessário." if notas["tutorial_claro"] < 7 else "Bom tutorial."
    
    return {
        "persona": "casual",
        "notas": notas,
        "nota_final": round(nota_final, 1),
        "feedback": feedback
    }


def avaliar_jogo_hardcore(descricao_jogo: str) -> Dict:
    """Avalia jogo do ponto de vista Hardcore."""
    texto = descricao_jogo.lower()
    
    notas = {
        "desafio": 8 if "desafio" in texto or "dificil" in texto else 6,
        "profundidade_mecanicas": 7 if "mecanica" in texto or "sistema" in texto else 5,
        "replayability": 7 if "replay" in texto or "variedade" in texto else 5,
        "skill_ceiling": 8 if "mastery" in texto or "skill" in texto else 6
    }
    
    nota_final = sum(notas.values()) / len(notas)
    
    feedback = "Bom desafio. " if notas["desafio"] >= 7 else "Pode ser fácil demais. "
    feedback += "Mecânicas profundas." if notas["profundidade_mecanicas"] >= 7 else "Falta profundidade."
    
    return {
        "persona": "hardcore",
        "notas": notas,
        "nota_final": round(nota_final, 1),
        "feedback": feedback
    }


def avaliar_jogo_speedrunner(descricao_jogo: str) -> Dict:
    """Avalia jogo do ponto de vista Speedrunner."""
    texto = descricao_jogo.lower()
    
    notas = {
        "otimizacao_rotas": 7 if "rota" in texto or "otimizar" in texto else 5,
        "skips_possiveis": 6 if "skip" in texto or "atalho" in texto else 4,
        "mecanicas_rapidas": 8 if "rapido" in texto or "velocidade" in texto else 6,
        "consistencia": 7 if "consistente" in texto or "previsivel" in texto else 5
    }
    
    nota_final = sum(notas.values()) / len(notas)
    
    feedback = "Boas rotas de otimização. " if notas["otimizacao_rotas"] >= 7 else "Rotas limitadas. "
    feedback += "Skips interessantes." if notas["skips_possiveis"] >= 6 else "Falta skips."
    
    return {
        "persona": "speedrunner",
        "notas": notas,
        "nota_final": round(nota_final, 1),
        "feedback": feedback
    }


def avaliar_jogo_explorador(descricao_jogo: str) -> Dict:
    """Avalia jogo do ponto de vista Explorador."""
    texto = descricao_jogo.lower()
    
    notas = {
        "lore_rico": 8 if "lore" in texto or "historia" in texto else 5,
        "mundo_aberto": 7 if "aberto" in texto or "explorar" in texto else 4,
        "segredos": 7 if "segredo" in texto or "oculto" in texto else 5,
        "imersao": 8 if "imersao" in texto or "atmosfera" in texto else 6
    }
    
    nota_final = sum(notas.values()) / len(notas)
    
    feedback = "Lore rico. " if notas["lore_rico"] >= 7 else "Falta história. "
    feedback += "Mundo explorável." if notas["mundo_aberto"] >= 7 else "Mundo linear."
    
    return {
        "persona": "explorador",
        "notas": notas,
        "nota_final": round(nota_final, 1),
        "feedback": feedback
    }


def avaliar_jogo_competitivo(descricao_jogo: str) -> Dict:
    """Avalia jogo do ponto de vista Competitivo."""
    texto = descricao_jogo.lower()
    
    notas = {
        "balanceamento": 7 if "balance" in texto or "justo" in texto else 5,
        "fairness": 8 if "fair" in texto or "igual" in texto else 6,
        "ranked_sistema": 6 if "ranked" in texto or "competitivo" in texto else 4,
        "meta_diversidade": 7 if "diversidade" in texto or "varias" in texto else 5
    }
    
    nota_final = sum(notas.values()) / len(notas)
    
    feedback = "Bem balanceado. " if notas["balanceamento"] >= 7 else "Pode ter desbalanceamento. "
    feedback += "Sistema ranked presente." if notas["ranked_sistema"] >= 6 else "Falta competitivo."
    
    return {
        "persona": "competitivo",
        "notas": notas,
        "nota_final": round(nota_final, 1),
        "feedback": feedback
    }


# Mapa de funções
AVALIADORES = {
    "casual": avaliar_jogo_casual,
    "hardcore": avaliar_jogo_hardcore,
    "speedrunner": avaliar_jogo_speedrunner,
    "explorador": avaliar_jogo_explorador,
    "competitivo": avaliar_jogo_competitivo
}


def avaliar_jogo_completo(
    descricao_jogo: str,
    personas: List[str] = None
) -> Dict:
    """
    Avalia jogo com múltiplas personas.
    Retorna relatório consolidado.
    """
    if personas is None:
        personas = list(AVALIADORES.keys())
    
    avaliacoes = []
    for persona in personas:
        if persona in AVALIADORES:
            avaliacao = AVALIADORES[persona](descricao_jogo)
            avaliacoes.append(avaliacao)
    
    # Calcula média geral
    if avaliacoes:
        nota_geral = sum(a["nota_final"] for a in avaliacoes) / len(avaliacoes)
    else:
        nota_geral = 0.0
    
    return {
        "sucesso": True,
        "descricao_jogo": descricao_jogo[:100],
        "personas_avaliadas": len(avaliacoes),
        "nota_geral": round(nota_geral, 1),
        "avaliacoes": avaliacoes,
        "timestamp": datetime.now().isoformat()
    }


def relatorio_clientes(resultado: Dict) -> str:
    """Gera relatório legível das avaliações."""
    linhas = [
        "=== RELATÓRIO DE CLIENTES SIMULADOS ===",
        f"Jogo: {resultado['descricao_jogo'][:50]}...",
        f"Personas: {resultado['personas_avaliadas']}",
        f"Nota Geral: {resultado['nota_geral']}/10",
        ""
    ]
    
    for av in resultado["avaliacoes"]:
        linhas.append(f"--- {av['persona'].upper()} ---")
        linhas.append(f"Nota: {av['nota_final']}/10")
        linhas.append(f"Feedback: {av['feedback']}")
        linhas.append("")
    
    return "\n".join(linhas)
