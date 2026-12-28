"""Testes do #30 Registry de Agentes Nomeados."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import agent_registry as ar


class AgentRegistryTests(unittest.TestCase):
    def test_mapear_agente_construtor(self):
        agente = ar.mapear_agente("cria um jogo de plataforma em Godot")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "construtor")
        self.assertGreater(agente["score"], 0)

    def test_mapear_agente_pesquisador(self):
        agente = ar.mapear_agente("pesquisa sobre Godot 4 e Node3D")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "pesquisador")

    def test_mapear_agente_critico(self):
        agente = ar.mapear_agente("revisa meu código e audita vulnerabilidades")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "critico")

    def test_mapear_agente_guardiao(self):
        agente = ar.mapear_agente("verifica segurança e bloqueia XSS")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "guardiao")

    def test_mapear_agente_memoria(self):
        agente = ar.mapear_agente("salvar na memória e lembrar do aprendizado")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "memoria")

    def test_mapear_agente_cliente(self):
        agente = ar.mapear_agente("avaliar jogo com feedback de persona jogador")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "cliente")

    def test_mapear_agente_sem_match(self):
        agente = ar.mapear_agente("asdfgh qwerty zxcvbn")
        self.assertIsNone(agente)

    def test_mapear_agente_forcar(self):
        agente = ar.mapear_agente("qualquer texto", forcar_agente="arquiteto")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "arquiteto")

    def test_mapear_agente_forcar_inexistente(self):
        agente = ar.mapear_agente("texto", forcar_agente="agente_fake")
        self.assertIsNone(agente)

    def test_listar_agentes(self):
        agentes = ar.listar_agentes()
        self.assertEqual(len(agentes), 10)
        ids = [a["id"] for a in agentes]
        self.assertIn("arquiteto", ids)
        self.assertIn("construtor", ids)
        self.assertIn("critico", ids)
        self.assertIn("guardiao", ids)

    def test_estatisticas_agentes(self):
        stats = ar.estatisticas_agentes()
        self.assertEqual(stats["total_agentes"], 10)
        self.assertIn("timestamp", stats)
        self.assertIn("agentes", stats)

    def test_relatorio_agentes(self):
        agentes = ar.listar_agentes()[:2]
        relatorio = ar.relatorio_agentes(agentes)
        self.assertIn("REGISTRY DE AGENTES", relatorio)
        self.assertIn("Total: 2", relatorio)

    def test_todos_agentes_tem_intencoes(self):
        for agente_id, agente in ar.AGENTES.items():
            self.assertIn("intencoes", agente)
            self.assertGreater(len(agente["intencoes"]), 0)
            self.assertIn("nome", agente)
            self.assertIn("descricao", agente)
            self.assertIn("modulo", agente)
            self.assertIn("icone", agente)

    def test_agente_evoluter_keywords(self):
        agente = ar.mapear_agente("melhorar e otimizar o código refatorando")
        self.assertIsNotNone(agente)
        self.assertEqual(agente["id"], "evoluter")


if __name__ == '__main__':
    unittest.main()
