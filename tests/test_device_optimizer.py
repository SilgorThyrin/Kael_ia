"""Testes do otimizador de dispositivo."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import device_optimizer as do


class DeviceOptimizerTests(unittest.TestCase):
    @patch('core.device_optimizer.subprocess.run')
    def test_obter_metricas_sistema_sucesso(self, mock_run):
        # Mock para df
        mock_run.side_effect = [
            MagicMock(stdout="Filesystem      Size  Used Avail Use% Mounted on\n/dev/root        50G   20G   30G  40% /\n", returncode=0), # df
            MagicMock(stdout="1234\n5678\n", returncode=0) # pgrep
        ]
        
        metricas = do.obter_metricas_sistema()
        self.assertTrue(metricas["sucesso"])
        self.assertIn("storage", metricas)
        self.assertIn("processos_kael", metricas)

    def test_gerar_plano_otimizacao_vazio(self):
        metricas = {"processos_kael": ["123"], "caches_encontrados": []}
        plano = do.gerar_plano_otimizacao(metricas)
        self.assertEqual(len(plano), 1)
        self.assertEqual(plano[0]["acao"], "nenhuma")

    def test_gerar_plano_otimizacao_com_acoes(self):
        metricas = {"processos_kael": ["123", "456", "789"], "caches_encontrados": ["/tmp/cache"]}
        plano = do.gerar_plano_otimizacao(metricas)
        self.assertGreaterEqual(len(plano), 1)
        self.assertIn("matar_processos_orfaos", [p["acao"] for p in plano])

    @patch('core.device_optimizer.subprocess.run')
    @patch('core.device_optimizer.shutil.rmtree')
    def test_executar_otimizacao(self, mock_rmtree, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        
        resultado = do.executar_otimizacao(["matar_processos_orfaos", "limpar_caches"])
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(len(resultado["resultados"]), 2)
        self.assertTrue(resultado["resultados"][0]["sucesso"])
        self.assertTrue(resultado["resultados"][1]["sucesso"])


if __name__ == '__main__':
    unittest.main()
