"""Testes do auditor de segurança."""
import sys
import unittest
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import security_auditor as sa


class SecurityAuditorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def test_auditar_python_exec_eval(self):
        caminho = Path(self.temp_dir) / "teste.py"
        caminho.write_text("def ruim(x):\n    return eval(x)\n", encoding="utf-8")
        
        vulns = sa.auditar_arquivo_python(str(caminho))
        self.assertEqual(len(vulns), 1)
        self.assertEqual(vulns[0]["tipo"], "exec_eval")
        self.assertEqual(vulns[0]["severidade"], "critico")
    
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
        # Criar arquivos bons e ruins
        (Path(self.temp_dir) / "bom.py").write_text("def soma(a,b): return a+b\n", encoding="utf-8")
        (Path(self.temp_dir) / "ruim.gd").write_text("var password = '123'\n", encoding="utf-8")
        
        resultado = sa.auditar_diretorio(self.temp_dir)
        
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["arquivos_varridos"], 2)
        self.assertEqual(len(resultado["vulnerabilidades"]), 1)
        self.assertEqual(resultado["resumo"]["alto"], 1)


if __name__ == '__main__':
    unittest.main()
