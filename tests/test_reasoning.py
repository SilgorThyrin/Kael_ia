import unittest
from ai.reasoning import (
    analisar_tarefa,
    construir_prompt_cognitivo,
    verificar_e_refinar,
    sanitizar_teatro_execucao,
)


class ReasoningTests(unittest.TestCase):
    def test_analisar_tarefa_adapta_orcamento_tokens(self):
        simples = analisar_tarefa("oi kael", "local", False)
        self.assertEqual(simples["nivel"], "simples")
        self.assertEqual(simples["max_tokens"], 320)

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

    def test_verificar_e_refinar_atualiza_api_luau_legada_sem_gastar_llm(self):
        chamadas = []

        def fake_gerar(p_user, p_sys, max_tok):
            chamadas.append(p_user)
            return p_user

        resp_legada = "```lua\nlocal t = tick()\nwait(1)\n```"
        final, _ = verificar_e_refinar("crie script luau", resp_legada, "sys", fake_gerar, 512)
        self.assertEqual(len(chamadas), 0)
        self.assertIn("os.clock()", final)
        self.assertIn("task.wait(1)", final)

    def test_verificar_e_refinar_corrige_tabela_luau_nao_declarada(self):
        chamadas = []

        def fake_gerar(p_user, p_sys, max_tok):
            chamadas.append(p_user)
            return "```lua\nlocal Teleport = {}\nfunction Teleport.go()\nend\n```"

        resp_sem_tabela = "```lua\nfunction Teleport:go()\nend\n```"
        final, etapas = verificar_e_refinar("crie teleporte", resp_sem_tabela, "sys", fake_gerar, 512)
        self.assertEqual(len(chamadas), 1)
        self.assertIn("local Teleport = {}", final)
        self.assertTrue(any("sucesso" in e for e in etapas))

    def test_sanitizar_teatro_execucao_neutraliza_acao_falsa(self):
        falsa = "Vou salvar este arquivo em `~/Kael_ia/teste.lua`:\nJá estou rodando o `executar_testes.py` no sandbox."
        limpa = sanitizar_teatro_execucao(falsa, executou_ferramenta=False)
        self.assertNotIn("Vou salvar este arquivo", limpa)
        self.assertNotIn("Já estou rodando", limpa)


if __name__ == "__main__":
    unittest.main()
