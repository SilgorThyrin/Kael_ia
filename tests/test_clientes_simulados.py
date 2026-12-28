"""Testes do #31 Painel de Clientes Simulados."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import clientes_simulados as cs


class ClientesSimuladosTests(unittest.TestCase):
    def test_avaliar_jogo_casual_com_tutorial(self):
        descricao = "Jogo com tutorial claro e dificuldade progressiva, visual bonito"
        resultado = cs.avaliar_jogo_casual(descricao)
        self.assertEqual(resultado["persona"], "casual")
        self.assertGreater(resultado["nota_final"], 5)
        self.assertIn("Bom tutorial", resultado["feedback"])

    def test_avaliar_jogo_casual_sem_tutorial(self):
        descricao = "Jogo difícil sem explicação"
        resultado = cs.avaliar_jogo_casual(descricao)
        self.assertLess(resultado["notas"]["tutorial_claro"], 7)
        self.assertIn("Tutorial necessário", resultado["feedback"])

    def test_avaliar_jogo_hardcore_com_desafio(self):
        descricao = "Jogo com desafio intenso, mecânicas profundas e sistema de mastery"
        resultado = cs.avaliar_jogo_hardcore(descricao)
        self.assertEqual(resultado["persona"], "hardcore")
        self.assertGreater(resultado["nota_final"], 6)
        self.assertIn("Bom desafio", resultado["feedback"])

    def test_avaliar_jogo_hardcore_facil(self):
        descricao = "Jogo fácil e simples"
        resultado = cs.avaliar_jogo_hardcore(descricao)
        self.assertIn("Pode ser fácil demais", resultado["feedback"])

    def test_avaliar_jogo_speedrunner_com_rotas(self):
        descricao = "Jogo com rotas otimizáveis, skips possíveis e mecânicas rápidas"
        resultado = cs.avaliar_jogo_speedrunner(descricao)
        self.assertEqual(resultado["persona"], "speedrunner")
        self.assertGreater(resultado["nota_final"], 5)
        self.assertIn("Boas rotas", resultado["feedback"])

    def test_avaliar_jogo_explorador_com_lore(self):
        descricao = "Jogo com lore rico, mundo aberto para explorar e segredos ocultos"
        resultado = cs.avaliar_jogo_explorador(descricao)
        self.assertEqual(resultado["persona"], "explorador")
        self.assertGreater(resultado["nota_final"], 6)
        self.assertIn("Lore rico", resultado["feedback"])

    def test_avaliar_jogo_competitivo_balanceado(self):
        descricao = "Jogo bem balanceado, fairness e sistema ranked competitivo"
        resultado = cs.avaliar_jogo_competitivo(descricao)
        self.assertEqual(resultado["persona"], "competitivo")
        self.assertGreater(resultado["nota_final"], 6)
        self.assertIn("Bem balanceado", resultado["feedback"])

    def test_avaliar_jogo_completo_todas_personas(self):
        descricao = "Jogo completo com tutorial, desafio, rotas, lore e balanceamento"
        resultado = cs.avaliar_jogo_completo(descricao)
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["personas_avaliadas"], 5)
        self.assertGreater(resultado["nota_geral"], 5)
        self.assertIn("timestamp", resultado)

    def test_avaliar_jogo_completo_personas_especificas(self):
        descricao = "Jogo de ação"
        resultado = cs.avaliar_jogo_completo(descricao, personas=["casual", "hardcore"])
        self.assertEqual(resultado["personas_avaliadas"], 2)
        personas = [a["persona"] for a in resultado["avaliacoes"]]
        self.assertIn("casual", personas)
        self.assertIn("hardcore", personas)

    def test_avaliar_jogo_completo_persona_inexistente(self):
        descricao = "Jogo teste"
        resultado = cs.avaliar_jogo_completo(descricao, personas=["casual", "persona_fake"])
        self.assertEqual(resultado["personas_avaliadas"], 1)

    def test_avaliar_jogo_completo_descricao_vazia(self):
        resultado = cs.avaliar_jogo_completo("")
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["personas_avaliadas"], 5)

    def test_relatorio_clientes(self):
        resultado = {
            "descricao_jogo": "Jogo de plataforma 2D",
            "personas_avaliadas": 2,
            "nota_geral": 7.5,
            "avaliacoes": [
                {"persona": "casual", "nota_final": 8.0, "feedback": "Bom jogo"},
                {"persona": "hardcore", "nota_final": 7.0, "feedback": "Pode melhorar"}
            ]
        }
        relatorio = cs.relatorio_clientes(resultado)
        self.assertIn("7.5/10", relatorio)
        self.assertIn("CASUAL", relatorio)
        self.assertIn("HARDCORE", relatorio)
        self.assertIn("Bom jogo", relatorio)

    def test_personas_definidas(self):
        self.assertIn("casual", cs.PERSONAS)
        self.assertIn("hardcore", cs.PERSONAS)
        self.assertIn("speedrunner", cs.PERSONAS)
        self.assertIn("explorador", cs.PERSONAS)
        self.assertIn("competitivo", cs.PERSONAS)

    def test_avaliadores_mapeados(self):
        self.assertEqual(len(cs.AVALIADORES), 5)
        self.assertIn("casual", cs.AVALIADORES)
        self.assertTrue(callable(cs.AVALIADORES["casual"]))


if __name__ == '__main__':
    unittest.main()
