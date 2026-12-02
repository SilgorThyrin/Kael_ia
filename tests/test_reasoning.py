import unittest
from ai.reasoning import analisar_tarefa, construir_prompt_cognitivo, verificar_e_refinar


class ReasoningTests(unittest.TestCase):
    def test_analisar_tarefa_adapta_orcamento_tokens(self):
        simples = analisar_tarefa("oi kael", "local", False)
        self.assertEqual(simples["nivel"], "simples")
        self.assertEqual(simples["max_tokens"], 280)

        codigo = analisar_tarefa("corrija o bug no parser", "local", True)
        self.assertEqual(codigo["nivel"], "analitica")
        self.assertEqual(codigo["max_tokens"], 850)

        arq = analisar_tarefa("planeje a arquitetura do sistema de montaria", "cloud", False)
        self.assertEqual(arq["nivel"], "arquitetura")
        self.assertEqual(arq["max_tokens"], 1100)

    def test_construir_prompt_cognitivo_injeta_regras_e_protocolo(self):
        prompt, _ = construir_prompt_cognitivo("Base", "revise o código", "analitica", think=True)
        self.assertIn("REGRAS OPERACIONAIS OBRIGATÓRIAS", prompt)
        self.assertIn("PROTOCOLO DE RACIOCÍNIO", prompt)

    def test_verificar_e_refinar_corrige_erro_sintaxe_python(self):
        chamadas = []

        def fake_gerar(p_user, p_sys, max_tok):
            chamadas.append(p_user)
            return "```python\ndef ok():\n    return 42\n```"

        resp_ruim = "```python\ndef quebrada(:\n    return 1\n```"
        final, etapas = verificar_e_refinar("crie funcao", resp_ruim, "sys", fake_gerar, 512)
        self.assertEqual(len(chamadas), 1)
        self.assertIn("def ok():", final)
        self.assertTrue(any("sucesso" in e for e in etapas))


if __name__ == "__main__":
    unittest.main()
