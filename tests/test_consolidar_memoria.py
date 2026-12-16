"""Testes do #3.1 Consolidação de Memória."""
import sys
import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import consolidar_memoria as cm


class ConsolidarMemoriaTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.aprendizado_path = self.temp_dir / "aprendizado_kael.json"
        # Patch do path para usar temp
        cm.APRENDIZADO_PATH = self.aprendizado_path

    def test_hash_texto_deterministico(self):
        h1 = cm._hash_texto("teste")
        h2 = cm._hash_texto("teste")
        h3 = cm._hash_texto("diferente")
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)

    def test_fator_decay_recem_criada(self):
        # Memória de hoje deve ter decay próximo de 1
        decay = cm._fator_decay(0, meia_vida=30)
        self.assertAlmostEqual(decay, 1.0, places=1)

    def test_fator_decay_antiga(self):
        # Memória de 30 dias (1 meia-vida) deve ter decay ~0.5
        decay = cm._fator_decay(30, meia_vida=30)
        self.assertAlmostEqual(decay, 0.5, places=1)

    def test_remover_duplicatas(self):
        memorias = [
            {"texto": "abc", "nota": 5},
            {"texto": "abc", "nota": 7},
            {"texto": "xyz", "nota": 3}
        ]
        unicas = cm.remover_duplicatas(memorias)
        self.assertEqual(len(unicas), 2)

    def test_aplicar_decay_ordena_por_importancia(self):
        hoje = datetime.now().isoformat()
        antiga = (datetime.now() - timedelta(days=60)).isoformat()
        memorias = [
            {"texto": "nova", "nota": 5, "timestamp": hoje},
            {"texto": "velha", "nota": 10, "timestamp": antiga}
        ]
        resultado = cm.aplicar_decay(memorias, meia_vida=30)
        # Nova (5 * ~1.0 = 5) deve vir antes de velha (10 * ~0.25 = 2.5)
        self.assertEqual(resultado[0]["texto"], "nova")

    def test_filtrar_baixa_eficacia(self):
        memorias = [
            {"texto": "boa", "nota": 8, "uso": 0},
            {"texto": "ruim", "nota": 2, "uso": 0},
            {"texto": "usada", "nota": 2, "uso": 5}
        ]
        filtradas = cm.filtrar_baixa_eficacia(memorias, threshold_uso=1, threshold_nota=5.0)
        textos = [m["texto"] for m in filtradas]
        self.assertIn("boa", textos)
        self.assertIn("usada", textos)
        self.assertNotIn("ruim", textos)

    def test_agrupar_memorias_similares(self):
        memorias = [
            {"texto": "como criar um jogo de plataforma", "nota": 8},
            {"texto": "como criar jogo plataforma godot", "nota": 7},
            {"texto": "receita de bolo de chocolate", "nota": 5}
        ]
        grupos = cm.agrupar_memorias_similares(memorias, threshold=0.5)
        self.assertEqual(len(grupos), 2)  # 1 grupo de plataforma + 1 de bolo

    def test_sumarizar_grupo_sem_llm(self):
        grupo = [
            {"texto": "memoria 1", "nota": 5},
            {"texto": "memoria 2", "nota": 6}
        ]
        resultado = cm.sumarizar_grupo(grupo, llm=None)
        self.assertIn("2 memórias similares", resultado)

    def test_sumarizar_grupo_com_llm(self):
        grupo = [
            {"texto": "memoria 1", "nota": 5},
            {"texto": "memoria 2", "nota": 6}
        ]
        fake_llm = lambda p: "Sumário: duas memórias sobre testes."
        resultado = cm.sumarizar_grupo(grupo, llm=fake_llm)
        self.assertIn("duas memórias", resultado)

    def test_consolidar_memorias_aprendizado_vazio(self):
        self.aprendizado_path.write_text("[]", encoding="utf-8")
        resultado = cm.consolidar_memorias_aprendizado()
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["memorias_processadas"], 0)

    def test_consolidar_memorias_aprendizado_com_dados(self):
        hoje = datetime.now().isoformat()
        dados = [
            {"objetivo": "teste1", "codigo": "x=1", "nota": 9, "uso": 2, "timestamp": hoje, "codigo_hash": "h1"},
            {"objetivo": "teste1 duplicado", "codigo": "x=1", "nota": 9, "uso": 0, "timestamp": hoje, "codigo_hash": "h1"},
            {"objetivo": "teste ruim", "codigo": "y=2", "nota": 2, "uso": 0, "timestamp": hoje, "codigo_hash": "h2"}
        ]
        self.aprendizado_path.write_text(json.dumps(dados), encoding="utf-8")
        
        resultado = cm.consolidar_memorias_aprendizado()
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["duplicatas_removidas"], 1)
        self.assertEqual(resultado["baixa_eficacia_removidas"], 1)
        self.assertEqual(resultado["memorias_finais"], 1)

    @patch('core.memoria_vetorial.get_memoria')
    def test_consolidar_memoria_vetorial_vazia(self, mock_get):
        mock_memoria = MagicMock()
        mock_memoria.listar.return_value = []
        mock_get.return_value = mock_memoria
        
        resultado = cm.consolidar_memoria_vetorial()
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["memorias_processadas"], 0)

    def test_consolidar_tudo(self):
        self.aprendizado_path.write_text("[]", encoding="utf-8")
        
        with patch('core.memoria_vetorial.get_memoria') as mock_get:
            mock_memoria = MagicMock()
            mock_memoria.listar.return_value = []
            mock_get.return_value = mock_memoria
            
            resultado = cm.consolidar_tudo()
            self.assertTrue(resultado["sucesso"])
            self.assertIn("memoria_vetorial", resultado)
            self.assertIn("memorias_aprendizado", resultado)


if __name__ == '__main__':
    unittest.main()
