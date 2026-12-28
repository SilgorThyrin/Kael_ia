import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import planner_multistep as pm


class PlannerTests(unittest.TestCase):
    def test_decompoe_com_llm_fake(self):
        fake = lambda p: '["criar funcao soma", "validar entrada"]'
        self.assertEqual(pm.decompor_objetivo("x", llm=fake),
                         ["criar funcao soma", "validar entrada"])

    def test_fallback_tarefa_unica(self):
        fake = lambda p: "texto sem json"
        self.assertEqual(pm.decompor_objetivo("objetivo complexo", llm=fake),
                         ["objetivo complexo"])

    def test_montar_codigo_final(self):
        out = pm.montar_codigo_final(["def a(): pass", "def b(): pass"])
        self.assertIn("# --- passo 1 ---", out)
        self.assertIn("# --- passo 2 ---", out)

    def test_executar_plano_sucesso(self):
        fake_llm = lambda p: '["passo um", "passo dois"]'
        fake_gen = lambda sub, lang: {"sucesso": True, "codigo": f"# {sub}",
                                      "avaliacao_qualidade": {"nota": 9}}
        r = pm.executar_plano("obj", llm=fake_llm, gerador=fake_gen)
        self.assertTrue(r["sucesso"])
        self.assertEqual(len(r["passos"]), 2)
        self.assertIn("codigo_final", r)

    def test_executar_plano_falha_interrompe(self):
        fake_llm = lambda p: '["a", "b"]'
        def fake_gen(sub, lang):
            return {"sucesso": True, "codigo": "ok"} if sub == "a" else {"sucesso": False, "erro": "boom"}
        r = pm.executar_plano("obj", llm=fake_llm, gerador=fake_gen)
        self.assertFalse(r["sucesso"])
        self.assertEqual(len(r["passos"]), 2)
        self.assertNotIn("codigo_final", r)


if __name__ == "__main__":
    unittest.main()
