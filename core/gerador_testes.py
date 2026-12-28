"""Gerador de testes unitários automáticos para código Python."""
import re
import ast
import tempfile
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


def extrair_funcoes(codigo: str) -> List[str]:
    """Extrai nomes de funções/classes do código."""
    try:
        tree = ast.parse(codigo)
        nomes = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nomes.append(node.name)
            elif isinstance(node, ast.ClassDef):
                nomes.append(node.name)
        return nomes
    except SyntaxError:
        return []


def gerar_testes(codigo: str, funcoes: List[str] = None, llm=None) -> str:
    """
    Gera código de testes unitários para as funções do código.
    
    Args:
        codigo: código Python a ser testado
        funcoes: lista de nomes de funções (auto-detecta se None)
        llm: função de geração (default: fallback_manager)
    
    Returns:
        String com código de testes
    """
    if funcoes is None:
        funcoes = extrair_funcoes(codigo)
    
    if not funcoes:
        return "# Nenhum teste gerado: código sem funções/classes"
    
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    prompt = f"""Gere testes unitários Python (unittest) para as seguintes funções:

Código a ser testado:
```python
{codigo}
```

Funções para testar: {', '.join(funcoes)}

Requisitos:
- Use unittest.TestCase
- Teste casos normais e de borda
- Inclua pelo menos 2 testes por função
- Importe as funções do módulo 'codigo' (assume que estão em codigo.py)
- Não use mocks complexos
- Responda APENAS com o código de teste, sem explicações

Exemplo de formato:
```python
import unittest
from codigo import soma

class TestSoma(unittest.TestCase):
    def test_soma_positivos(self):
        self.assertEqual(soma(2, 3), 5)
    
    def test_soma_negativos(self):
        self.assertEqual(soma(-1, -1), -2)

if __name__ == '__main__':
    unittest.main()
```
"""
    
    try:
        resposta = llm(prompt)
        # Limpar markdown se vier
        resposta = re.sub(r'^```python\s*', '', resposta.strip())
        resposta = re.sub(r'\s*```$', '', resposta.strip())
        return resposta
    except Exception as e:
        return f"# Erro ao gerar testes: {e}"


def executar_testes(codigo_teste: str, codigo_original: str, timeout: int = 10) -> Dict:
    """
    Executa os testes gerados contra o código original.
    
    Returns:
        {"sucesso": bool, "passou": int, "falhou": int, "erros": list}
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        
        # Escrever código original como módulo importável
        (tmpdir / "codigo.py").write_text(codigo_original, encoding="utf-8")
        (tmpdir / "test_codigo.py").write_text(codigo_teste, encoding="utf-8")
        
        try:
            resultado = subprocess.run(
                [sys.executable, "-m", "unittest", "test_codigo", "-v"],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            output = resultado.stdout + resultado.stderr
            passou = output.count(" ... ok")
            falhou = output.count(" ... FAIL") + output.count(" ... ERROR")
            
            return {
                "sucesso": resultado.returncode == 0,
                "passou": passou,
                "falhou": falhou,
                "output": output[-500:] if len(output) > 500 else output
            }
        except subprocess.TimeoutExpired:
            return {"sucesso": False, "passou": 0, "falhou": 0, "output": "Timeout"}
        except Exception as e:
            return {"sucesso": False, "passou": 0, "falhou": 0, "output": str(e)}


def gerar_e_validar(codigo: str, llm=None, max_tentativas: int = 2) -> Dict:
    """
    Gera testes e executa. Se falhar, tenta regerar até max_tentativas.
    
    Returns:
        {"sucesso": bool, "testes": str, "resultado": Dict}
    """
    for tentativa in range(max_tentativas):
        testes = gerar_testes(codigo, llm=llm)
        resultado = executar_testes(testes, codigo)
        
        if resultado["sucesso"]:
            return {
                "sucesso": True,
                "testes": testes,
                "resultado": resultado,
                "tentativas": tentativa + 1
            }
    
    return {
        "sucesso": False,
        "testes": testes,
        "resultado": resultado,
        "tentativas": max_tentativas
    }
