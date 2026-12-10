import json
from pathlib import Path
from typing import Callable, Any

def avaliar_e_corrigir(
    executar_tarefa: Callable[[], Any],
    avaliar_resultado: Callable[[Any], float],
    max_tentativas: int = 2,
    nota_minima: float = 8.0
) -> dict:
    """
    Executa uma tarefa, avalia o resultado, e tenta corrigir se a nota for baixa.
    
    Args:
        executar_tarefa: Função que executa a tarefa e retorna o resultado
        avaliar_resultado: Função que recebe o resultado e retorna uma nota (0-10)
        max_tentativas: Máximo de tentativas de correção
        nota_minima: Nota mínima para considerar sucesso
    
    Returns:
        dict com: sucesso, resultado, nota, tentativas
    """
    tentativas = 0
    resultado = None
    nota = 0.0
    
    while tentativas < max_tentativas:
        tentativas += 1
        
        try:
            resultado = executar_tarefa()
            nota = avaliar_resultado(resultado)
            
            if nota >= nota_minima:
                return {
                    "sucesso": True,
                    "resultado": resultado,
                    "nota": nota,
                    "tentativas": tentativas
                }
            
            print(f"⚠️ Tentativa {tentativas}: nota {nota:.1f} < {nota_minima}. Tentando corrigir...")
            
        except Exception as e:
            print(f"❌ Erro na tentativa {tentativas}: {e}")
            resultado = str(e)
            nota = 0.0
    
    return {
        "sucesso": False,
        "resultado": resultado,
        "nota": nota,
        "tentativas": tentativas
    }
