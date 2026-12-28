import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.context_compressor import comprimir_historico, estatisticas_compressao


class ContextCompressorTests(unittest.TestCase):
    def test_historico_curto_retorna_inalterado(self):
        hist = [{"role": "user", "content": "oi"}]
        out = comprimir_historico(hist, "qualquer coisa", max_mensagens=10)
        self.assertEqual(out, hist)

    def test_historico_vazio_retorna_vazio(self):
        self.assertEqual(comprimir_historico([], "query"), [])

    def test_mantem_ultimas_tres_sempre(self):
        hist = [{"role": "user", "content": f"msg {i}"} for i in range(10)]
        out = comprimir_historico(hist, "zzz_sem_match_zzz", max_mensagens=10)
        self.assertGreaterEqual(len(out), 3)
        self.assertIn(hist[-1], out)
        self.assertIn(hist[-2], out)
        self.assertIn(hist[-3], out)

    def test_preserva_mensagem_relevante(self):
        hist = [
            {"role": "user", "content": "como criar inimigo em godot com ia"},
            {"role": "assistant", "content": "use CharacterBody2D e uma maquina de estados"},
        ] + [{"role": "user", "content": f"ruido {i}"} for i in range(10)]
        out = comprimir_historico(hist, "godot inimigo ia", max_mensagens=10)
        self.assertIn(hist[0], out)

    def test_respeita_max_mensagens(self):
        hist = [{"role": "user", "content": f"msg {i}"} for i in range(20)]
        out = comprimir_historico(hist, "msg 5", max_mensagens=5)
        self.assertLessEqual(len(out), 5)

    def test_estatisticas_compressao_basicas(self):
        orig = [{"role": "user", "content": "a" * 100}]
        comp = []
        stats = estatisticas_compressao(orig, comp)
        self.assertEqual(stats["mensagens_originais"], 1)
        self.assertEqual(stats["mensagens_comprimidas"], 0)
        self.assertEqual(stats["mensagens_removidas"], 1)
        self.assertEqual(stats["reducao_percentual"], 100.0)

    def test_estatisticas_compressao_vazio(self):
        stats = estatisticas_compressao([], [])
        self.assertEqual(stats["reducao_percentual"], 0.0)
        self.assertEqual(stats["mensagens_removidas"], 0)


if __name__ == "__main__":
    unittest.main()
