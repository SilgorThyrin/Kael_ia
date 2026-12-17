"""#30 Registry de Agentes Nomeados: mapeia intenção → agente com roteamento explícito."""
import re
from typing import List, Dict, Optional
from datetime import datetime

# Registry de agentes (inspirado no ULTRON)
AGENTES = {
    "arquiteto": {
        "nome": "Arquiteto",
        "descricao": "Desenha sistemas, planeja tarefas e quebra objetivos",
        "intencoes": ["planejar", "arquitetura", "design", "estruturar", "organizar", "decompor"],
        "modulo": "planner_multistep",
        "icone": "🏗️"
    },
    "construtor": {
        "nome": "Construtor",
        "descricao": "Escreve, roda e testa código",
        "intencoes": ["criar", "cria", "gerar", "gera", "codificar", "implementar", "construir", "fazer", "programar"],
        "modulo": "gerador_dinamico",
        "icone": "🔨"
    },
    "pesquisador": {
        "nome": "Pesquisador",
        "descricao": "Acha informação, ferramentas e oportunidades",
        "intencoes": ["pesquisar", "pesquisa", "buscar", "procurar", "encontrar", "consultar", "investigar"],
        "modulo": "kael_search",
        "icone": "🔍"
    },
    "criador": {
        "nome": "Criador",
        "descricao": "Gera conteúdo criativo (ideias, histórias, conceitos)",
        "intencoes": ["criativo", "ideia", "inventar", "imaginar", "conceito", "história", "lore"],
        "modulo": "creativity_engine",
        "icone": "🎨"
    },
    "operador": {
        "nome": "Operador",
        "descricao": "Executa tarefas, automatiza fluxos e agenda",
        "intencoes": ["executar", "rodar", "automatizar", "agendar", "tarefa", "background"],
        "modulo": "task_scheduler",
        "icone": "⚙️"
    },
    "memoria": {
        "nome": "Memória",
        "descricao": "Lembra tarefas, resultados e o que funciona melhor",
        "intencoes": ["lembrar", "memória", "histórico", "aprendizado", "armazenar", "salvar"],
        "modulo": "memoria_vetorial",
        "icone": "🧠"
    },
    "critico": {
        "nome": "Crítico",
        "descricao": "Revisa entregas, acha erros e aponta o que melhorar",
        "intencoes": ["revisar", "auditar", "audita", "analisar", "verificar", "testar", "avaliar", "pentest"],
        "modulo": "revisor_multi",
        "icone": "🛡️"
    },
    "evoluter": {
        "nome": "Evoluter",
        "descricao": "Analisa desempenho e melhora o sistema com o tempo",
        "intencoes": ["melhorar", "otimizar", "refatorar", "evoluir", "consolidar", "decay"],
        "modulo": "refatorador",
        "icone": "📈"
    },
    "guardiao": {
        "nome": "Guardião",
        "descricao": "Cuida do risco e das permissões, mantém tudo seguro",
        "intencoes": ["segurança", "seguranca", "proteger", "bloquear", "permissão", "vulnerabilidades", "xss"],
        "modulo": "security_auditor",
        "icone": "🔒"
    },
    "cliente": {
        "nome": "Cliente Simulado",
        "descricao": "Avalia jogos do ponto de vista de diferentes personas",
        "intencoes": ["avaliar jogo", "cliente", "persona", "feedback", "nota", "jogador"],
        "modulo": "clientes_simulados",
        "icone": "🎮"
    }
}


def mapear_agente(texto: str, forcar_agente: str = None) -> Optional[Dict]:
    """
    Mapeia texto para o agente mais adequado via keywords + similaridade.
    Retorna agente ou None.
    """
    if forcar_agente:
        ag = AGENTES.get(forcar_agente.lower())
        if ag:
            return {**ag, "id": forcar_agente.lower()}
        return None
    
    texto_lower = texto.lower()
    melhor_agente = None
    melhor_score = 0
    
    for agente_id, agente in AGENTES.items():
        score = 0
        for intencao in agente["intencoes"]:
            # Match exato ou por raiz (ex: "pesquisa" matcha "pesquisar")
            if intencao in texto_lower:
                score += 2
            elif len(intencao) > 4 and intencao[:6] in texto_lower:
                score += 1
        
        if score > melhor_score:
            melhor_score = score
            melhor_agente = {**agente, "id": agente_id, "score": score}
    
    return melhor_agente if melhor_score > 0 else None


def listar_agentes() -> List[Dict]:
    """Lista todos os agentes registrados."""
    return [
        {
            "id": agente_id,
            "nome": agente["nome"],
            "descricao": agente["descricao"],
            "icone": agente["icone"],
            "intencoes": agente["intencoes"]
        }
        for agente_id, agente in AGENTES.items()
    ]


def estatisticas_agentes() -> Dict:
    """Retorna estatísticas do registry."""
    return {
        "total_agentes": len(AGENTES),
        "agentes": list(AGENTES.keys()),
        "timestamp": datetime.now().isoformat()
    }


def relatorio_agentes(resultado: List[Dict]) -> str:
    """Gera relatório legível dos agentes."""
    linhas = ["=== REGISTRY DE AGENTES ===", f"Total: {len(resultado)}", ""]
    
    for ag in resultado:
        linhas.append(f"{ag['icone']} {ag['nome']} ({ag['id']})")
        linhas.append(f"   {ag['descricao']}")
        linhas.append(f"   Intenções: {', '.join(ag['intencoes'][:5])}")
        linhas.append("")
    
    return "\n".join(linhas)
