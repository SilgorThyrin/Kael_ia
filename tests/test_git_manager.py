"""Testes do gerenciador Git inteligente."""
import sys
import unittest
import tempfile
import subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import git_manager as gm


class GitManagerTests(unittest.TestCase):
    def setUp(self):
        """Cria repositório git temporário para testes."""
        self.temp_dir = tempfile.mkdtemp()
        subprocess.run(["git", "init"], cwd=self.temp_dir, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=self.temp_dir, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.temp_dir, capture_output=True)
        
        # Criar arquivo inicial e commit
        Path(self.temp_dir, "main.py").write_text("print('hello')", encoding="utf-8")
        subprocess.run(["git", "add", "main.py"], cwd=self.temp_dir, capture_output=True)
        subprocess.run(["git", "commit", "-m", "initial commit"], cwd=self.temp_dir, capture_output=True)
    
    def tearDown(self):
        """Limpa diretório temporário."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_gerar_mensagem_commit_com_llm_fake(self):
        fake_llm = lambda p: "feat(core): adiciona nova funcionalidade"
        diff = "+print('novo')"
        msg = gm.gerar_mensagem_commit(diff, llm=fake_llm)
        self.assertIn("feat", msg)
    
    def test_commit_automatico_com_mensagem(self):
        # Modificar arquivo
        Path(self.temp_dir, "main.py").write_text("print('hello world')", encoding="utf-8")
        
        resultado = gm.commit_automatico(["main.py"], mensagem="fix: corrige saída", cwd=self.temp_dir)
        
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["mensagem"], "fix: corrige saída")
        self.assertIn("hash_commit", resultado)
    
    def test_commit_automatico_sem_mensagem_gera_via_llm(self):
        Path(self.temp_dir, "main.py").write_text("print('teste')", encoding="utf-8")
        
        fake_llm = lambda p: "chore: atualização automática"
        # Patch temporário do fallback_manager
        import core.git_manager
        original_gerar = core.git_manager.gerar_mensagem_commit
        
        def fake_gerar(diff, llm=None):
            return fake_llm(diff)
        
        core.git_manager.gerar_mensagem_commit = fake_gerar
        
        try:
            resultado = gm.commit_automatico(["main.py"], cwd=self.temp_dir)
            self.assertTrue(resultado["sucesso"])
            self.assertEqual(resultado["mensagem"], "chore: atualização automática")
        finally:
            core.git_manager.gerar_mensagem_commit = original_gerar
    
    def test_criar_branch_feature(self):
        resultado = gm.criar_branch_feature("Minha Feature", cwd=self.temp_dir)
        
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["branch"], "feature/minha-feature")
        
        # Verificar se a branch foi criada
        branches = gm._run_git(["branch"], cwd=self.temp_dir)
        self.assertIn("feature/minha-feature", branches)


if __name__ == '__main__':
    unittest.main()
