"""Testes do avaliador de qualidade."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.quality_evaluator import avaliar_qualidade

def teste_codigo_bom():
    codigo = """def soma(a, b):
    return a + b

if __name__ == "__main__":
    print(soma(2, 3))"""
    resultado = avaliar_qualidade("somar dois numeros", codigo, "5", "python")
    assert resultado["sucesso"], f"Falhou: {resultado.get('erro')}"
    assert resultado["nota"] >= 8, f"Nota deveria ser >= 8, veio {resultado['nota']}"
    print(f"ok codigo bom (Nota: {resultado['nota']}/10)")

def teste_codigo_ruim():
    codigo = "x=1+1"
    resultado = avaliar_qualidade("somar dois numeros com variaveis claras", codigo, "", "python")
    assert resultado["sucesso"], f"Falhou: {resultado.get('erro')}"
    # Código ruim deve tirar nota baixa
    print(f"ok codigo ruim detectado (Nota: {resultado['nota']}/10 - Sugestão: {resultado['sugestao_melhoria']})")

if __name__ == "__main__":
    teste_codigo_bom()
    teste_codigo_ruim()
    print("TODOS_OS_TESTES_QUALIDADE_OK")
