"""Testes do #3.2 Auto-avaliação de Qualidade."""
import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import auto_avaliacao as aa


class AutoAvaliacaoTests(unittest.TestCase):
    def test_avaliar_codigo_bom_python(self):
        codigo = '''
def soma(a: int, b: int) -> int:
    """Soma dois números."""
    try:
        return a + b
    except Exception:
        return 0
'''
        resultado = aa.avaliar_qualidade_codigo(codigo, "python")
        self.assertTrue(resultado["sucesso"])
        self.assertGreaterEqual(resultado["nota_geral"], 8.0)
        self.assertTrue(resultado["meta_atingida"])

    def test_avaliar_codigo_ruim_python(self):
        codigo = "x = 1\ny = 2\nprint(x+y)\n" * 50  # Código longo, sem docs, sem type hints
        resultado = aa.avaliar_qualidade_codigo(codigo, "python")
        self.assertTrue(resultado["sucesso"])
        self.assertLess(resultado["nota_geral"], 8.0)
        self.assertFalse(resultado["meta_atingida"])
        self.assertGreater(len(resultado["feedback"]), 0)

    def test_avaliar_codigo_gdscript(self):
        codigo = "# Soma dois números\nfunc soma(a, b):\n    return a + b"
        resultado = aa.avaliar_qualidade_codigo(codigo, "gdscript")
        self.assertTrue(resultado["sucesso"])
        self.assertIn("documentacao", resultado["notas_detalhadas"])

    def test_avaliar_diretorio_valido(self):
        # Usa o próprio diretório do projeto como base
        resultado = aa.avaliar_diretorio_projeto(".")
        self.assertTrue(resultado["sucesso"])
        self.assertIn("nota_geral", resultado)
        self.assertIn("estatisticas", resultado)

    def test_avaliar_diretorio_invalido(self):
        resultado = aa.avaliar_diretorio_projeto("/caminho/inexistente/xyz")
        self.assertFalse(resultado["sucesso"])
        self.assertIn("erro", resultado)

    def test_gerar_plano_acao_sucesso(self):
        resultado = {"meta_atingida": True}
        plano = aa.gerar_plano_acao(resultado)
        self.assertIn("Meta de qualidade 8/10 atingida", plano)

    def test_gerar_plano_acao_falha(self):
        resultado = {
            "meta_atingida": False,
            "feedback": ["Adicione docstrings", "Melhore testes"]
        }
        plano = aa.gerar_plano_acao(resultado)
        self.assertIn("PLANO DE AÇÃO", plano)
        self.assertIn("Adicione docstrings", plano)


if __name__ == '__main__':
    unittest.main()
