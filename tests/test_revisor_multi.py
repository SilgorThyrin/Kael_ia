"""Testes do revisor multi-especialista."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import revisor_multi as rm


CODIGO_BOM = """def soma(a, b):
    \"\"\"Soma dois números.\"\"\"
    return a + b
"""

CODIGO_RUIM = """def f(x):
    exec(x)
    return eval(x)
"""


class RevisorMultiTests(unittest.TestCase):
    def test_revisar_codigo_com_llm_fake(self):
        def fake_llm(prompt):
            return '{"nota": 8, "problemas": [], "sugestoes": []}'
        
        resultado = rm.revisar_codigo(CODIGO_BOM, llm=fake_llm)
        self.assertTrue(resultado["sucesso"])
        self.assertIn("nota_final", resultado)
        self.assertIn("revisoes", resultado)
        self.assertIn("plano_acao", resultado)
    
    def test_nota_final_ponderada(self):
        def fake_llm(prompt):
            p = prompt.lower()
            if "seguran" in p or "vulnerabilidade" in p:
                return '{"nota": 10, "problemas": [], "sugestoes": []}'
            elif "performance" in p:
                return '{"nota": 6, "problemas": ["loop lento"], "sugestoes": ["otimizar"]}'
            else:
                return '{"nota": 8, "problemas": [], "sugestoes": []}'
        
        resultado = rm.revisar_codigo(CODIGO_BOM, llm=fake_llm)
        self.assertAlmostEqual(resultado["nota_final"], 8.2, places=1)
    
    def test_plano_acao_prioriza_seguranca(self):
        def fake_llm(prompt):
            p = prompt.lower()
            if "seguran" in p or "vulnerabilidade" in p or "exec" in p:
                return '{"nota": 3, "problemas": ["exec() inseguro"], "sugestoes": ["remover exec"]}'
            else:
                return '{"nota": 8, "problemas": [], "sugestoes": []}'
        
        resultado = rm.revisar_codigo(CODIGO_RUIM, llm=fake_llm)
        self.assertTrue(resultado["sucesso"])
        self.assertGreater(len(resultado["plano_acao"]), 0)
        self.assertEqual(resultado["plano_acao"][0]["prioridade"], "alta")
    
    def test_revisar_com_refatoracao_nota_alta(self):
        def fake_llm(prompt):
            return '{"nota": 9, "problemas": [], "sugestoes": []}'
        
        resultado = rm.revisar_com_refatoracao(CODIGO_BOM, llm=fake_llm)
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["nota_original"], resultado["nota_refatorada"])


if __name__ == '__main__':
    unittest.main()
