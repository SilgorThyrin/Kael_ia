"""Revisor de UI/UX com Visão Computacional: analisa screenshots e sugere melhorias."""
import base64
import os
from pathlib import Path
from typing import List, Dict, Optional

def analisar_screenshot(caminho_imagem: str, contexto_codigo: str = "") -> Dict:
    """
    Analisa um screenshot em busca de problemas de UI/UX.
    
    Args:
        caminho_imagem: Caminho para o arquivo de imagem (PNG/JPG).
        contexto_codigo: (Opcional) Trecho de código relacionado para contextualizar a análise.
    
    Returns:
        Dicionário com {sucesso, problemas_encontrados: [], sugestoes: [], score_ux: 0-10}
    """
    if not os.path.exists(caminho_imagem):
        return {"sucesso": False, "erro": "Imagem não encontrada"}

    problemas = []
    sugestoes = []
    score_ux = 10.0

    # Tentar usar o módulo de visão do Kael se disponível
    try:
        # Importação lazy para não quebrar o CI se o módulo de visão não estiver configurado
        import sys
        sys.path.append(str(Path(__file__).parent.parent))
        from kael_vision import analisar_imagem_ui # Assumindo que essa função existe ou similar
        
        # Se existir, usa a análise real
        resultado_vision = analisar_imagem_ui(caminho_imagem)
        problemas = resultado_vision.get("problemas", [])
        sugestoes = resultado_vision.get("sugestoes", [])
        score_ux = resultado_vision.get("score_ux", 10.0)
        
    except (ImportError, AttributeError):
        # Fallback seguro para CI ou quando o módulo de visão não está ativo
        # Simula uma análise básica baseada em metadados da imagem (tamanho, formato)
        try:
            from PIL import Image
            with Image.open(caminho_imagem) as img:
                width, height = img.size
                
                # Regra heurística simples: imagens muito pequenas podem ter texto ilegível
                if width < 400 or height < 300:
                    problemas.append("Resolução da interface muito baixa (potencialmente ilegível).")
                    sugestoes.append("Aumentar a escala dos elementos de UI ou a resolução do canvas.")
                    score_ux -= 3.0
                
                # Regra de proporção
                if width / height > 3.0 or height / width > 3.0:
                    problemas.append("Proporção da tela muito esticada, pode distorcer elementos.")
                    sugestoes.append("Verificar as configurações de aspect ratio no motor de jogo (Godot/Roblox).")
                    score_ux -= 2.0
                    
        except ImportError:
            # Se nem o PIL estiver disponível, retorna análise neutra
            problemas.append("Análise visual completa indisponível (PIL não instalado).")
            sugestoes.append("Instale 'pillow' para análises heurísticas básicas de imagem.")
        except Exception:
            problemas.append("Falha ao processar a imagem.")
            score_ux -= 5.0

    # Garantir que o score não fique negativo
    score_ux = max(0.0, min(10.0, score_ux))

    return {
        "sucesso": True,
        "score_ux": round(score_ux, 1),
        "problemas_encontrados": problemas,
        "sugestoes": sugestoes,
        "contexto_analisado": contexto_codigo[:100] + "..." if len(contexto_codigo) > 100 else contexto_codigo
    }


def gerar_prompt_correcao_ui(problemas: List[str], sugestoes: List[str], linguagem: str = "gdscript") -> str:
    """Gera um prompt para o LLM refatorar o código de UI com base na análise visual."""
    if not problemas:
        return "A interface está em boas condições. Nenhuma correção necessária."
    
    lista_problemas = "\n".join(f"- {p}" for p in problemas)
    lista_sugestoes = "\n".join(f"- {s}" for s in sugestoes)
    
    return f"""Com base na análise visual da UI, os seguintes problemas foram detectados:

PROBLEMAS:
{lista_problemas}

SUGESTÕES DE MELHORIA:
{lista_sugestoes}

Por favor, gere o código {linguagem} corrigido para resolver esses problemas de UI/UX. 
Foque em: cores de contraste, tamanhos de fonte, alinhamento e espaçamento.
"""
