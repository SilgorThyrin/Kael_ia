"""Testes do #5 Reflexion Medido + Handoff."""
import sys
import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import reflexion_medido as rm


class ReflexionMedidoTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.tracking_path = self.temp_dir / "licoes_tracking.json"
        rm.TRACKING_PATH = self.tracking_path

    def test_hash_licao_deterministico(self):
        h1 = rm._hash_licao("teste", "detalhes")
        h2 = rm._hash_licao("teste", "detalhes")
        h3 = rm._hash_licao("outro", "detalhes")
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)

    @patch('core.reflexion_loop.registrar_licao')
    def test_registrar_licao_medida_primeira_vez(self, mock_loop):
        mock_loop.registrar_licao.return_value = True
        licao_id = rm.registrar_licao_medida("teste", True, "detalhes")
        
        self.assertIsNotNone(licao_id)
        tracking = rm._carregar_tracking()
        self.assertIn(licao_id, tracking)
        self.assertEqual(tracking[licao_id]["vezes_sucesso"], 1)
        self.assertEqual(tracking[licao_id]["eficacia"], 1.0)

    @patch('core.reflexion_loop.registrar_licao')
    def test_registrar_licao_medida_eficacia(self, mock_loop):
        mock_loop.registrar_licao.return_value = True
        licao_id = "test_id"
        
        # 3 sucessos, 1 falha
        for sucesso in [True, True, False, True]:
            rm.registrar_licao_medida("teste", sucesso, "detalhes", licao_id)
        
        tracking = rm._carregar_tracking()
        self.assertEqual(tracking[licao_id]["vezes_sucesso"], 3)
        self.assertEqual(tracking[licao_id]["vezes_falha"], 1)
        self.assertAlmostEqual(tracking[licao_id]["eficacia"], 0.75)

    @patch('core.reflexion_loop.registrar_licao')
    def test_podar_licoes_ineficazes(self, mock_loop):
        mock_loop.registrar_licao.return_value = True
        licao_id = "podar_id"
        
        # 6 falhas (eficácia 0)
        for _ in range(6):
            rm.registrar_licao_medida("teste", False, "detalhes", licao_id)
        
        podadas = rm.podar_licoes_ineficazes(threshold_eficacia=0.3, min_usos=5)
        self.assertEqual(podadas, 1)
        
        tracking = rm._carregar_tracking()
        self.assertNotIn(licao_id, tracking)

    def test_podar_licoes_vazio(self):
        self.tracking_path.write_text("{}", encoding="utf-8")
        podadas = rm.podar_licoes_ineficazes()
        self.assertEqual(podadas, 0)

    def test_estatisticas_licoes_vazio(self):
        self.tracking_path.write_text("{}", encoding="utf-8")
        stats = rm.estatisticas_licoes()
        self.assertEqual(stats["total"], 0)

    def test_estatisticas_licoes_com_dados(self):
        dados = {
            "id1": {"eficacia": 0.9, "vezes_aplicada": 10},
            "id2": {"eficacia": 0.5, "vezes_aplicada": 5},
            "id3": {"eficacia": 0.2, "vezes_aplicada": 8}
        }
        self.tracking_path.write_text(json.dumps(dados), encoding="utf-8")
        stats = rm.estatisticas_licoes()
        self.assertEqual(stats["total"], 3)
        self.assertAlmostEqual(stats["eficacia_media"], 0.53, places=1)
        self.assertEqual(stats["podaveis"], 1)  # id3 (eficácia < 0.3, usos >= 5)

    def test_verificar_handoff_abaixo_threshold(self):
        resultado = rm.verificar_handoff(5000, 12000)
        self.assertFalse(resultado["precisa_handoff"])
        self.assertLess(resultado["percentual_uso"], 0.8)

    def test_verificar_handoff_acima_threshold(self):
        resultado = rm.verificar_handoff(10000, 12000)
        self.assertTrue(resultado["precisa_handoff"])
        self.assertGreater(resultado["percentual_uso"], 0.8)
        self.assertEqual(resultado["acao_recomendada"], "sumarizar_historico")

    def test_sumarizar_historico_sem_llm(self):
        historico = [
            {"role": "user", "content": "olá"},
            {"role": "assistant", "content": "oi, como posso ajudar?"}
        ]
        resumo = rm.sumarizar_historico(historico, llm=None)
        self.assertIn("2 mensagens", resumo)

    def test_sumarizar_historico_com_llm(self):
        historico = [
            {"role": "user", "content": "crie um jogo"},
            {"role": "assistant", "content": "ok, vou criar"}
        ]
        fake_llm = lambda p: "Usuário pediu jogo, assistente aceitou."
        resumo = rm.sumarizar_historico(historico, llm=fake_llm)
        self.assertIn("jogo", resumo)

    def test_executar_handoff(self):
        historico = [
            {"role": "user", "content": "a" * 1000},
            {"role": "assistant", "content": "b" * 1000},
            {"role": "user", "content": "última mensagem"}
        ]
        fake_llm = lambda p: "resumo curto"
        resultado = rm.executar_handoff(historico, llm=fake_llm)
        
        self.assertIn("resumo", resultado)
        self.assertIn("historico_reiniciado", resultado)
        self.assertEqual(len(resultado["historico_reiniciado"]), 1)
        self.assertGreater(resultado["chars_economizados"], 0)
        self.assertGreater(resultado["percentual_reducao"], 0)


if __name__ == '__main__':
    unittest.main()
