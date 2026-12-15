"""Testes do gerador de testes automáticos."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import gerador_testes as gt


CODIGO_SOMA = """def soma(a, b):
    return a + b

def subtrai(a, b):
    return a - b
"""

CODIGO_VAZIO = "# apenas um comentário"


class GeradorTestesTests(unittest.TestCase):
    def test_extrair_funcoes(self):
        funcs = gt.extrair_funcoes(CODIGO_SOMA)
        self.assertEqual(sorted(funcs), ["soma", "subtrai"])
    
    def test_extrair_funcoes_vazio(self):
        self.assertEqual(gt.extrair_funcoes(CODIGO_VAZIO), [])
    
    def test_gerar_testes_com_llm_fake(self):
        fake_llm = lambda p: """import unittest
from codigo import soma

class TestSoma(unittest.TestCase):
    def test_soma(self):
        self.assertEqual(soma(2, 3), 5)

if __name__ == '__main__':
    unittest.main()"""
        
        testes = gt.gerar_testes(CODIGO_SOMA, llm=fake_llm)
        self.assertIn("import unittest", testes)
        self.assertIn("TestSoma", testes)
    
    def test_executar_testes_passando(self):
        codigo = "def soma(a, b): return a + b"
        testes = """import unittest
from codigo import soma

class TestSoma(unittest.TestCase):
    def test_soma(self):
        self.assertEqual(soma(2, 3), 5)

if __name__ == '__main__':
    unittest.main()"""
        
        resultado = gt.executar_testes(testes, codigo)
        self.assertTrue(resultado["sucesso"])
        self.assertGreater(resultado["passou"], 0)
    
    def test_executar_testes_falhando(self):
        codigo = "def soma(a, b): return a + b"
        testes = """import unittest
from codigo import soma

class TestSoma(unittest.TestCase):
    def test_soma_errado(self):
        self.assertEqual(soma(2, 3), 99)

if __name__ == '__main__':
    unittest.main()"""
        
        resultado = gt.executar_testes(testes, codigo)
        self.assertFalse(resultado["sucesso"])
        self.assertGreater(resultado["falhou"], 0)
    
    def test_gerar_e_validar_sucesso(self):
        fake_llm = lambda p: """import unittest
from codigo import soma

class TestSoma(unittest.TestCase):
    def test_soma(self):
        self.assertEqual(soma(1, 1), 2)

if __name__ == '__main__':
    unittest.main()"""
        
        resultado = gt.gerar_e_validar(CODIGO_SOMA, llm=fake_llm)
        self.assertTrue(resultado["sucesso"])
        self.assertIn("testes", resultado)


if __name__ == '__main__':
    unittest.main()
