"""Hook: Analisa a complexidade do prompt e roteia para o modelo mais eficiente."""
from __future__ import annotations
import re
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
API_FUNCIONAL = BASE_DIR / "data" / "api_funcional.json"
CONFIG_APIS = BASE_DIR / "config_apis.json"

PALAVRAS_ALTA_COMPLEXIDADE = ["datastore", "inventário", "sistema de", "arquitetura", "otimizar", "refatorar", "meta-engenheiro", "27b", "complexo"]
PALAVRAS_MEDIA_COMPLEXIDADE = ["script", "função", "corrigir", "bug", "luau", "python", "gerar"]

def classificar_complexidade(prompt: str) -> str:
    """Classifica o prompt em 'baixa', 'media' ou 'alta' complexidade."""
    prompt_lower = prompt.lower()
    
    # Regras heurísticas simples e rápidas
    if len(prompt.split()) < 10 or any(x in prompt_lower for x in ["oi", "olá", "status", "ajuda", "quem é você"]):
        return "baixa"
    
    if any(x in prompt_lower for x in PALAVRAS_ALTA_COMPLEXIDADE):
        return "alta"
    
    if any(x in prompt_lower for x in PALAVRAS_MEDIA_COMPLEXIDADE):
        return "media"
    
    return "media" # Default

def sugerir_provedor(complexidade: str) -> dict:
    """Sugere o melhor provedor baseado na complexidade e disponibilidade."""
    if not API_FUNCIONAL.exists():
        return {"provedor": "fallback", "motivo": "Sem config de API"}
    
    try:
        with open(API_FUNCIONAL, 'r', encoding='utf-8') as f:
            apis = json.load(f).get('todas_funcionais', [])
        
        provedores_disponiveis = [api['provedor'] for api in apis]
        
        if complexidade == "alta":
            # Prioriza OpenSet local (se existir) ou Groq
            if "openset_local_pc" in provedores_disponiveis:
                return {"provedor": "openset_local_pc", "motivo": "Tarefa complexa, usando cérebro 27B local"}
            elif "groq" in provedores_disponiveis:
                return {"provedor": "groq", "motivo": "Tarefa complexa, usando Groq (mais inteligente)"}
        
        if complexidade == "media":
            if "groq" in provedores_disponiveis:
                return {"provedor": "groq", "motivo": "Tarefa média, Groq é rápido e capaz"}
            elif "gemini" in provedores_disponiveis:
                return {"provedor": "gemini", "motivo": "Fallback para tarefa média"}
                
        # Baixa complexidade: idealmente usaria modelo local 0.5B, mas se não estiver na lista de APIs funcionais, usa o mais barato
        return {"provedor": provedores_disponiveis[0] if provedores_disponiveis else "nenhum", "motivo": "Tarefa simples, usando provedor padrão"}
        
    except Exception as e:
        return {"provedor": "erro", "motivo": str(e)}

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: python3 hooks/hook_router_inteligente.py 'seu prompt aqui'")
        sys.exit(1)
    
    prompt = sys.argv[1]
    complexidade = classificar_complexidade(prompt)
    recomendacao = sugerir_provedor(complexidade)
    
    print(f"📊 Análise do Router Inteligente:")
    print(f"   Complexidade detectada: {complexidade.upper()}")
    print(f"   Provedor recomendado:   {recomendacao['provedor'].upper()}")
    print(f"   Motivo:                 {recomendacao['motivo']}")
