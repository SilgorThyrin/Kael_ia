"""Testes do refatorador inteligente."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import refatorador as rf


CODIGO_RUIM = """def f(a,b,c,d,e,f,g,h):
    x = 1
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    if e > 0:
                        if f > 0:
                            if g > 0:
                                if h > 0:
                                    return a+b+c+d+e+f+g+h
    return x
"""

CODIGO_BOM = """def soma(a, b):
    return a + b
"""

CODIGO_DUPLICADO = """def processar():
    x = 1
    x = 1
    x = 1
    x = 1
    return x
"""


class RefatoradorTests(unittest.TestCase):
    def test_detectar_muitos_parametros(self):
        smells = rf.detectar_smells(CODIGO_RUIM)
        tipos = [s["tipo"] for s in smells]
        self.assertIn("muitos_parametros", tipos)

    def test_detectar_complexidade_alta(self):
        smells = rf.detectar_smells(CODIGO_RUIM)
        tipos = [s["tipo"] for s in smells]
        self.assertIn("complexidade_alta", tipos)

    def test_detectar_duplicacao(self):
        smells = rf.detectar_smells(CODIGO_DUPLICADO)
        tipos = [s["tipo"] for s in smells]
        self.assertIn("duplicacao", tipos)

    def test_codigo_sem_smells(self):
        smells = rf.detectar_smells(CODIGO_BOM)
        self.assertEqual(smells, [])

    def test_refatorar_sem_smells_retorna_original(self):
        r = rf.refatorar(CODIGO_BOM)
        self.assertTrue(r["sucesso"])
        self.assertEqual(r["codigo_refatorado"], CODIGO_BOM)

    def test_refatorar_com_llm_fake(self):
        fake_llm = lambda p: "def soma(a, b):\n    return a + b\n"
        r = rf.refatorar(CODIGO_RUIM, llm=fake_llm)
        self.assertTrue(r["sucesso"])
        self.assertIn("soma", r["codigo_refatorado"])

    def test_refatorar_syntax_error_retorna_original(self):
        fake_llm = lambda p: "def f(: invalid syntax"
        r = rf.refatorar(CODIGO_RUIM, llm=fake_llm)
        self.assertFalse(r["sucesso"])
        self.assertEqual(r["codigo_refatorado"], CODIGO_RUIM)


if __name__ == '__main__':
    unittest.main()
