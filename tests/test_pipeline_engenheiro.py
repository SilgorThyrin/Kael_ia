"""Testes do Pipeline Engenheiro Sênior (#26)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import pipeline_engenheiro as pe


CODIGO_BOM = """def soma(a, b):
    return a + b
"""

CODIGO_RUIM = """import os
import sys
def f(x):
    y = 10
    return eval(x)
"""


class PipelineEngenheiroTests(unittest.TestCase):

    @patch('core.security_auditor.auditar_arquivo_python_regex')
    @patch('core.security_auditor.auditar_arquivo_python')
    @patch('core.refatorador.detectar_minimalismo')
    @patch('core.refatorador.refatorar')
    @patch('core.revisor_multi.revisar_codigo')
    @patch('core.gerador_testes.gerar_testes')
    def test_pipeline_codigo_bom(self, mock_test, mock_rev, mock_ref, mock_min, mock_aud_ast, mock_aud_reg):
        mock_aud_ast.return_value = []
        mock_aud_reg.return_value = []
        mock_min.return_value = []
        mock_ref.return_value = {"sucesso": True, "codigo_refatorado": CODIGO_BOM}
        mock_test.return_value = []
        mock_rev.return_value = {"nota_final": 9.0, "plano_acao": []}

        resultado = pe.pipeline_engenheiro(CODIGO_BOM, llm=lambda p: CODIGO_BOM)

        self.assertTrue(resultado["sucesso"])
        self.assertAlmostEqual(resultado["nota_final"], 9.7, places=1)
        self.assertIn("seguranca", resultado["etapas"])
        self.assertIn("minimalismo", resultado["etapas"])
        self.assertIn("refatoracao", resultado["etapas"])
        self.assertIn("revisao", resultado["etapas"])
        self.assertIn("testes", resultado["etapas"])

    @patch('core.security_auditor.auditar_arquivo_python_regex')
    @patch('core.security_auditor.auditar_arquivo_python')
    @patch('core.refatorador.detectar_minimalismo')
    @patch('core.refatorador.refatorar')
    @patch('core.revisor_multi.revisar_codigo')
    @patch('core.gerador_testes.gerar_testes')
    def test_pipeline_codigo_ruim_refatora(self, mock_test, mock_rev, mock_ref, mock_min, mock_aud_ast, mock_aud_reg):
        mock_aud_ast.return_value = []
        mock_aud_reg.return_value = [{"tipo": "exec_eval", "severidade": "critico", "linha": 4}]
        mock_min.return_value = [{"tipo": "import_nao_usado", "linha": 1}]
        mock_ref.return_value = {"sucesso": True, "codigo_refatorado": CODIGO_BOM}
        mock_test.return_value = ["test_soma"]
        mock_rev.return_value = {"nota_final": 7.0, "plano_acao": []}

        resultado = pe.pipeline_engenheiro(CODIGO_RUIM, llm=lambda p: CODIGO_BOM)

        self.assertTrue(resultado["sucesso"])
        self.assertTrue(resultado["etapas"]["refatoracao"].get("aplicada"))
        self.assertLess(resultado["nota_final"], 10.0)

    @patch('core.security_auditor.auditar_arquivo_python_regex')
    @patch('core.security_auditor.auditar_arquivo_python')
    @patch('core.refatorador.detectar_minimalismo')
    @patch('core.refatorador.refatorar')
    @patch('core.revisor_multi.revisar_codigo')
    @patch('core.gerador_testes.gerar_testes')
    def test_pipeline_refatoracao_falha(self, mock_test, mock_rev, mock_ref, mock_min, mock_aud_ast, mock_aud_reg):
        mock_aud_ast.return_value = []
        mock_aud_reg.return_value = [{"tipo": "exec_eval", "severidade": "critico"}]
        mock_min.return_value = []
        mock_ref.return_value = {"sucesso": False, "erro": "LLM falhou"}
        mock_test.return_value = []
        mock_rev.return_value = {"nota_final": 5.0, "plano_acao": []}

        resultado = pe.pipeline_engenheiro(CODIGO_RUIM, llm=lambda p: CODIGO_RUIM)

        self.assertTrue(resultado["sucesso"])
        self.assertFalse(resultado["etapas"]["refatoracao"].get("aplicada"))

    def test_pipeline_retorno_tem_codigo_final(self):
        resultado = pe.pipeline_engenheiro(CODIGO_BOM)
        self.assertIn("codigo_final", resultado)
        self.assertIn("nota_final", resultado)
        self.assertIn("etapas", resultado)


if __name__ == '__main__':
    unittest.main()
