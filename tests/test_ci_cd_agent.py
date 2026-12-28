"""Testes do agente de CI/CD e Release."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import ci_cd_agent as ci


class CICDAgentTests(unittest.TestCase):
    @patch('core.ci_cd_agent.subprocess.run')
    def test_obter_status_git_sucesso(self, mock_run):
        mock_run.side_effect = [
            MagicMock(stdout=" M core/teste.py\n?? novo.py\n", returncode=0),
            MagicMock(stdout="abc1234 feat: teste\n", returncode=0),
            MagicMock(stdout="v1.0.0\n", returncode=0)
        ]
        status = ci.obter_status_git()
        self.assertTrue(status["sucesso"])
        self.assertTrue(any("core/teste.py" in arq for arq in status["arquivos_modificados"]))

    def test_gerar_changelog_com_llm_fake(self):
        fake_llm = lambda p: "## [v1.1.0]\n### Adicionado\n- Nova feature"
        changelog = ci.gerar_changelog(["abc123 feat: nova"], llm=fake_llm)
        self.assertIn("v1.1.0", changelog)

    @patch('core.ci_cd_agent.subprocess.run')
    def test_executar_pre_commit_checks_sucesso(self, mock_run):
        mock_run.return_value = MagicMock(stdout="Ran 10 tests in 1.0s\nOK\n", stderr="", returncode=0)
        resultado = ci.executar_pre_commit_checks()
        self.assertTrue(resultado["sucesso"])
        self.assertIn("OK", resultado["resumo"])

    @patch('core.ci_cd_agent.subprocess.run')
    @patch('core.ci_cd_agent.obter_status_git')
    @patch('core.ci_cd_agent.gerar_changelog')
    def test_criar_release_sucesso(self, mock_changelog, mock_status, mock_run):
        mock_status.return_value = {"sucesso": True, "arquivos_modificados": [], "ultima_tag": "v1.0.0"}
        mock_changelog.return_value = "Changelog gerado"
        
        def side_effect(args, **kwargs):
            if args[0] == "git" and args[1] == "tag":
                return MagicMock(returncode=0)
            return MagicMock(stdout="abc123 commit1\n", returncode=0)
        mock_run.side_effect = side_effect
        
        resultado = ci.criar_release("v1.1.0")
        self.assertTrue(resultado["sucesso"])
        self.assertEqual(resultado["version"], "v1.1.0")

    @patch('core.ci_cd_agent.obter_status_git')
    def test_criar_release_falha_com_mudancas(self, mock_status):
        mock_status.return_value = {"sucesso": True, "arquivos_modificados": ["M arquivo.py"], "ultima_tag": "v1.0.0"}
        resultado = ci.criar_release("v1.1.0")
        self.assertFalse(resultado["sucesso"])
        self.assertIn("não commitados", resultado["erro"])


if __name__ == '__main__':
    unittest.main()
