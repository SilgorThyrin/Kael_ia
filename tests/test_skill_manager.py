import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.skill_manager import SkillManager


class SkillManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state_path = Path(self.temp.name) / "skills.json"
        self.manager = SkillManager(state_path=self.state_path)

    def tearDown(self):
        self.temp.cleanup()

    def test_adicionar_e_listar(self):
        r = self.manager.adicionar("it-support", "windows, wifi, rede", "Pergunte antes de mexer.")
        self.assertTrue(r["sucesso"])
        lista = self.manager.listar()
        self.assertEqual(len(lista), 1)
        self.assertEqual(lista[0]["nome"], "it-support")
        self.assertIn("windows", lista[0]["keywords"])
        self.assertIn("wifi", lista[0]["keywords"])

    def test_adicionar_substitui_mesmo_nome(self):
        self.manager.adicionar("it-support", "windows", "v1")
        self.manager.adicionar("IT-SUPPORT", "rede", "v2")
        lista = self.manager.listar()
        self.assertEqual(len(lista), 1)
        self.assertIn("rede", lista[0]["keywords"])

    def test_buscar_relevantes_por_keyword(self):
        self.manager.adicionar("it-support", "windows, wifi", "Pergunte antes.")
        self.manager.adicionar("cozinha", "receita, bolo", "Modo cozinha.")
        achou = self.manager.buscar_relevantes("meu windows nao conecta no wifi")
        self.assertEqual(len(achou), 1)
        self.assertEqual(achou[0]["nome"], "it-support")
        self.assertEqual(self.manager.buscar_relevantes("qual a previsao do tempo"), [])

    def test_remover(self):
        self.manager.adicionar("it-support", "windows", "v1")
        r = self.manager.remover("it-support")
        self.assertTrue(r["sucesso"])
        self.assertEqual(self.manager.listar(), [])
        r2 = self.manager.remover("it-support")
        self.assertFalse(r2["sucesso"])

    def test_persistencia_entre_instancias(self):
        self.manager.adicionar("it-support", "windows", "Pergunte antes.")
        novo = SkillManager(state_path=self.state_path)
        self.assertEqual(len(novo.listar()), 1)
        self.assertEqual(novo.listar()[0]["nome"], "it-support")

    def test_arquivo_corrompido_carrega_vazio(self):
        self.state_path.write_text("{nao é json valido", encoding="utf-8")
        mgr = SkillManager(state_path=self.state_path)
        self.assertEqual(mgr.listar(), [])


if __name__ == "__main__":
    unittest.main()
