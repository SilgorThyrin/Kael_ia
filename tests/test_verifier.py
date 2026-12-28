import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.verifier import verificar_codigo_sandbox


class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_arquivo_inexistente_falha(self):
        v = verificar_codigo_sandbox(str(self.dir / "nao_existe.py"))
        self.assertFalse(v["verified"])
        self.assertIn("não existe", v["motivo"])

    def test_python_valido_passa(self):
        f = self.dir / "ok.py"
        f.write_text("def hello():\n    return 'mundo'\n", encoding="utf-8")
        v = verificar_codigo_sandbox(str(f))
        self.assertTrue(v["verified"], f"motivo={v.get('motivo')}")

    def test_python_invalido_falha(self):
        f = self.dir / "quebrado.py"
        f.write_text("def hello(\n  return\n", encoding="utf-8")
        v = verificar_codigo_sandbox(str(f))
        self.assertFalse(v["verified"])
        self.assertIn("python", v["motivo"].lower())

    def test_conteudo_vazio_falha(self):
        f = self.dir / "vazio.py"
        f.write_text("   \n", encoding="utf-8")
        v = verificar_codigo_sandbox(str(f))
        self.assertFalse(v["verified"])

    def test_gdscript_valido_passa(self):
        f = self.dir / "ok.gd"
        f.write_text("extends CharacterBody2D\nfunc _ready():\n    pass\n", encoding="utf-8")
        v = verificar_codigo_sandbox(str(f))
        self.assertTrue(v["verified"], f"motivo={v.get('motivo')}")

    def test_gdscript_com_api_obsoleta_falha(self):
        f = self.dir / "jogo.gd"
        f.write_text("extends CharacterBody2D\nfunc _ready():\n    var x = KinematicBody2D.new()\n", encoding="utf-8")
        v = verificar_codigo_sandbox(str(f))
        self.assertFalse(v["verified"])


if __name__ == "__main__":
    unittest.main()
