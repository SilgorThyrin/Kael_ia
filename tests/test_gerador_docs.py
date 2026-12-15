"""Testes do gerador de documentação automática."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import gerador_docs as gd


CODIGO_FUNCAO = """def soma(a, b):
    return a + b
"""

CODIGO_CLASSE = """class Calculadora:
    def soma(self, a, b):
        return a + b
    
    def subtrai(self, a, b):
        return a - b
"""


class GeradorDocsTests(unittest.TestCase):
    def test_gerar_docstring_com_llm_fake(self):
        fake_llm = lambda p: "Soma dois números.\n\nArgs:\n    a (int): Primeiro\n    b (int): Segundo\n\nReturns:\n    int: Soma"
        resultado = gd.gerar_docstring_funcao(CODIGO_FUNCAO, llm=fake_llm)
        self.assertIn('"""', resultado)
        self.assertIn("Soma dois números", resultado)
    
    def test_gerar_diagrama_fluxo(self):
        diag = gd.gerar_diagrama_mermaid(CODIGO_FUNCAO, tipo='fluxo')
        self.assertIn("flowchart TD", diag)
        self.assertIn("soma", diag)
    
    def test_gerar_diagrama_classes(self):
        diag = gd.gerar_diagrama_mermaid(CODIGO_CLASSE, tipo='classes')
        self.assertIn("classDiagram", diag)
        self.assertIn("Calculadora", diag)
        self.assertIn("soma", diag)
    
    def test_gerar_readme_com_llm_fake(self):
        fake_llm = lambda p: "# Projeto Teste\n\nDescrição do projeto."
        # Criar diretório temporário com arquivo Python
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            Path(tmpdir, "main.py").write_text("def main(): pass", encoding='utf-8')
            readme = gd.gerar_readme(tmpdir, llm=fake_llm)
            self.assertIn("# Projeto Teste", readme)
    
    def test_gerar_docstring_falha_retorna_original(self):
        # Se o LLM falhar, deve retornar o código original intacto
        def fake_llm_falha(prompt):
            raise Exception("Falha na API")
        resultado = gd.gerar_docstring_funcao(CODIGO_FUNCAO, llm=fake_llm_falha)
        self.assertEqual(resultado, CODIGO_FUNCAO)


if __name__ == '__main__':
    unittest.main()
