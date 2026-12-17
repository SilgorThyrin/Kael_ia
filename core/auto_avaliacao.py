"""#3.2 Auto-avaliação de Qualidade: avalia código/projeto e sugere melhorias para atingir nota 8/10."""
import os
import ast
import re
from pathlib import Path
from typing import Dict, List, Tuple

def avaliar_qualidade_codigo(codigo: str, linguagem: str = "python") -> Dict:
    """
    Avalia a qualidade de um trecho de código.
    Critérios: documentação, complexidade, tratamento de erros, testes.
    """
    notas = {}
    feedback = []
    
    if linguagem.lower() == "python":
        # 1. Documentação (docstrings)
        tem_docstring = '"""' in codigo or "'''" in codigo
        notas["documentacao"] = 10 if tem_docstring else 4
        if not tem_docstring:
            feedback.append("Adicione docstrings nas funções e classes.")
            
        # 2. Tratamento de erros (try/except)
        tem_tratamento = "try:" in codigo and "except" in codigo
        notas["tratamento_erros"] = 10 if tem_tratamento else 5
        if not tem_tratamento:
            feedback.append("Considere adicionar blocos try/except para robustez.")
            
        # 3. Complexidade (número de linhas e aninhamento)
        linhas = len(codigo.split('\n'))
        notas["complexidade"] = 10 if linhas < 200 else max(5, 10 - (linhas // 100))
        if linhas > 200:
            feedback.append(f"Código longo ({linhas} linhas). Considere refatorar em funções menores.")
            
        # 4. Type hints
        tem_type_hints = bool(re.search(r':\s*(str|int|bool|float|List|Dict|Optional)', codigo))
        notas["type_hints"] = 10 if tem_type_hints else 5
        if not tem_type_hints:
            feedback.append("Adicione type hints para melhor legibilidade e manutenção.")
            
    elif linguagem.lower() in ["gdscript", "lua"]:
        # Avaliação simplificada para GDScript/Lua
        tem_comentario = "#" in codigo or "--" in codigo
        notas["documentacao"] = 10 if tem_comentario else 4
        notas["tratamento_erros"] = 7 # Assumido básico
        notas["complexidade"] = 8 if len(codigo.split('\n')) < 300 else 5
        notas["type_hints"] = 5 # GDScript tem, mas é opcional
        
    # Nota geral (média ponderada)
    pesos = {"documentacao": 0.2, "tratamento_erros": 0.3, "complexidade": 0.3, "type_hints": 0.2}
    nota_geral = sum(notas.get(k, 5) * v for k, v in pesos.items())
    
    return {
        "sucesso": True,
        "nota_geral": round(nota_geral, 1),
        "notas_detalhadas": notas,
        "feedback": feedback,
        "meta_atingida": nota_geral >= 8.0
    }


def avaliar_diretorio_projeto(caminho: str) -> Dict:
    """
    Avalia a qualidade geral de um diretório de projeto.
    """
    p = Path(caminho)
    if not p.exists() or not p.is_dir():
        return {"sucesso": False, "erro": "Diretório não encontrado"}
    
    arquivos_py = list(p.rglob("*.py"))
    arquivos_teste = list(p.rglob("test_*.py")) + list(p.rglob("*_test.py"))
    arquivos_doc = list(p.rglob("*.md")) + list(p.rglob("*.rst"))
    
    notas = {}
    feedback = []
    
    # 1. Cobertura de testes
    if len(arquivos_py) > 0:
        ratio_testes = len(arquivos_teste) / len(arquivos_py)
        notas["cobertura_testes"] = min(10, round(ratio_testes * 20, 1))
        if ratio_testes < 0.2:
            feedback.append("Baixa cobertura de testes. Adicione mais arquivos de teste.")
    else:
        notas["cobertura_testes"] = 0
        
    # 2. Documentação do projeto
    tem_readme = (p / "README.md").exists()
    notas["documentacao_projeto"] = 10 if tem_readme else 2
    if not tem_readme:
        feedback.append("Crie um README.md para documentar o projeto.")
        
    # 3. Estrutura de diretórios (presença de core/, tests/, docs/)
    tem_core = (p / "core").is_dir()
    tem_tests = (p / "tests").is_dir()
    notas["estrutura"] = 10 if (tem_core and tem_tests) else 5
    if not tem_core or not tem_tests:
        feedback.append("Padronize a estrutura com diretórios 'core/' e 'tests/'.")
        
    # Nota geral
    pesos = {"cobertura_testes": 0.4, "documentacao_projeto": 0.3, "estrutura": 0.3}
    nota_geral = sum(notas.get(k, 5) * v for k, v in pesos.items())
    
    return {
        "sucesso": True,
        "diretorio": str(caminho),
        "nota_geral": round(nota_geral, 1),
        "notas_detalhadas": notas,
        "feedback": feedback,
        "meta_atingida": nota_geral >= 8.0,
        "estatisticas": {
            "total_arquivos_py": len(arquivos_py),
            "total_arquivos_teste": len(arquivos_teste),
            "total_docs": len(arquivos_doc)
        }
    }


def gerar_plano_acao(resultado: Dict) -> str:
    """Gera um plano de ação formatado para atingir a nota 8/10."""
    if resultado.get("meta_atingida"):
        return "✅ Meta de qualidade 8/10 atingida! Nenhuma ação necessária."
    
    linhas = ["📋 PLANO DE AÇÃO PARA ATINGIR 8/10:"]
    for i, item in enumerate(resultado.get("feedback", []), 1):
        linhas.append(f"  {i}. {item}")
    
    if not resultado.get("feedback"):
        linhas.append("  - Analise os critérios de avaliação e refine o código.")
        
    return "\n".join(linhas)
