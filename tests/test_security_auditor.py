"""Testes do auditor de segurança (#19 + #25 PRO)."""
import sys
import unittest
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import security_auditor as sa


class SecurityAuditorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    # --- #19 testes originais ---
    def test_auditar_python_exec_eval(self):
        caminho = Path(self.temp_dir) / "teste.py"
        caminho.write_text("def ruim(x):\n    return eval(x)\n", encoding="utf-8")
        vulns = sa.auditar_arquivo_python(str(caminho))
        self.assertEqual(len(vulns), 1)
        self.assertEqual(vulns[0]["tipo"], "exec_eval")

    def test_auditar_python_hardcode_secret(self):
        caminho = Path(self.temp_dir) / "config.py"
        caminho.write_text("api_key = '12345supersecreto'\n", encoding="utf-8")
        vulns = sa.auditar_arquivo_python(str(caminho))
        self.assertEqual(len(vulns), 1)
        self.assertEqual(vulns[0]["tipo"], "hardcode_secret")

    def test_auditar_lua_loadstring(self):
        caminho = Path(self.temp_dir) / "script.lua"
        caminho.write_text("local f = loadstring('print(1)')\n", encoding="utf-8")
        vulns = sa.auditar_arquivo_regex(str(caminho), "lua")
        self.assertEqual(len(vulns), 1)
        self.assertEqual(vulns[0]["tipo"], "exec_load")

    def test_auditar_diretorio_completo(self):
        (Path(self.temp_dir) / "bom.py").write_text("def soma(a,b): return a+b\n", encoding="utf-8")
        (Path(self.temp_dir) / "ruim.gd").write_text("var password = '123'\n", encoding="utf-8")
        resultado = sa.auditar_diretorio(self.temp_dir)
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["arquivos_varridos"], 2)
        self.assertGreaterEqual(len(resultado["vulnerabilidades"]), 1)

    # --- #25 testes PRO ---
    def test_auditar_subprocess_shell_true(self):
        caminho = Path(self.temp_dir) / "shell.py"
        caminho.write_text("import subprocess\nsubprocess.run('ls', shell=True)\n", encoding="utf-8")
        vulns = sa.auditar_arquivo_python_regex(str(caminho))
        self.assertTrue(any(v["tipo"] == "subprocess_shell" for v in vulns))

    def test_auditar_pickle_loads(self):
        caminho = Path(self.temp_dir) / "pickle.py"
        caminho.write_text("import pickle\ndata = pickle.loads(raw)\n", encoding="utf-8")
        vulns = sa.auditar_arquivo_python_regex(str(caminho))
        self.assertTrue(any(v["tipo"] == "pickle_loads" for v in vulns))

    def test_auditar_yaml_inseguro(self):
        caminho = Path(self.temp_dir) / "yaml.py"
        caminho.write_text("import yaml\nconfig = yaml.load(text)\n", encoding="utf-8")
        vulns = sa.auditar_arquivo_python_regex(str(caminho))
        self.assertTrue(any(v["tipo"] == "yaml_unsafe" for v in vulns))

    def test_auditar_sql_injection(self):
        caminho = Path(self.temp_dir) / "sql.py"
        caminho.write_text('cursor.execute(f"SELECT * FROM users WHERE id={user_id}")\n', encoding="utf-8")
        vulns = sa.auditar_arquivo_python_regex(str(caminho))
        self.assertTrue(any(v["tipo"] == "sql_injection" for v in vulns))

    def test_auditar_dependencias_vulneraveis(self):
        req = Path(self.temp_dir) / "requirements.txt"
        req.write_text("flask==2.0.0\nrequests==2.25.0\nnumpy==1.24.0\n", encoding="utf-8")
        vulns = sa.auditar_dependencias(str(self.temp_dir))
        self.assertEqual(len(vulns), 2)
        self.assertTrue(all(v["tipo"] == "dep_vulneravel" for v in vulns))

    def test_auditar_diretorio_com_regras_pro(self):
        caminho = Path(self.temp_dir) / "vuln.py"
        caminho.write_text("import subprocess\nsubprocess.run('rm -rf /', shell=True)\n", encoding="utf-8")
        resultado = sa.auditar_diretorio(str(self.temp_dir))
        self.assertTrue(resultado["sucesso"])
        self.assertGreater(len(resultado["vulnerabilidades"]), 0)


if __name__ == '__main__':
    unittest.main()
