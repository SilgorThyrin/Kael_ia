"""Testes das ferramentas GitHub/skills (Fase 10) — sem rede real."""
import subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.tools import ToolCatalog, COMANDOS_PERMITIDOS
from agent import tools_github as tg

class TestFase10(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.catalog = ToolCatalog(roots=[self.tmp.name])

    def test_ferramentas_registradas(self):
        for n in ("git_sync", "github_api", "instalar_skill"):
            self.assertIn(n, self.catalog.nomes())

    def test_gh_na_allowlist(self):
        self.assertIn("gh", COMANDOS_PERMITIDOS)

    def test_git_sync_commit_local(self):
        repo = self.tmp.name
        def git(*a):
            subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, check=True)
        git("init", "-q"); git("config", "user.email", "t@t"); git("config", "user.name", "T")
        Path(repo, "a.txt").write_text("oi", encoding="utf-8")
        res = self.catalog.executar("git_sync", {"caminho_repo": repo, "mensagem": "feat: teste", "push": False})
        self.assertTrue(res["sucesso"], res)
        self.assertTrue(res.get("hash_commit"))

    def test_git_sync_repo_invalido(self):
        res = self.catalog.executar("git_sync", {"caminho_repo": self.tmp.name, "push": False})
        self.assertFalse(res["sucesso"])

    def test_github_api_buscar_mock(self):
        with mock.patch("scripts.github_busca.buscar_repos_github", return_value={"resultados": []}) as m:
            res = self.catalog.executar("github_api", {"acao": "buscar_repos", "query": "kael"})
            self.assertTrue(res["sucesso"])
            m.assert_called_once()

    def test_github_api_ler_arquivo_mock(self):
        fake = mock.Mock(status_code=200, text="conteudo remoto")
        with mock.patch.object(tg, "_token_github", return_value=None), \
             mock.patch.object(tg.requests, "get", return_value=fake) as g:
            res = self.catalog.executar("github_api", {"acao": "ler_arquivo", "repo": "x/y", "caminho": "README.md"})
            self.assertTrue(res["sucesso"])
            self.assertEqual(res["conteudo"], "conteudo remoto")
            self.assertIn("api.github.com/repos/x/y/contents/README.md", g.call_args.args[0])

    def test_github_api_repo_invalido(self):
        res = self.catalog.executar("github_api", {"acao": "ler_arquivo", "repo": "http://evil", "caminho": "a"})
        self.assertFalse(res["sucesso"])

    def test_instalar_skill_sem_skill_md(self):
        origem = Path(self.tmp.name, "src"); origem.mkdir()
        res = tg._instalar_skill_dir(origem, "x", skills_dir=Path(self.tmp.name, "skills"), registrar=False)
        self.assertFalse(res["sucesso"])
        self.assertIn("SKILL.md", res["erro"])

    def test_instalar_skill_bloqueia_codigo_perigoso(self):
        origem = Path(self.tmp.name, "src"); origem.mkdir()
        (origem / "SKILL.md").write_text("# skill", encoding="utf-8")
        (origem / "evil.py").write_text("eval(input())\n", encoding="utf-8")
        res = tg._instalar_skill_dir(origem, "x", skills_dir=Path(self.tmp.name, "skills"), registrar=False)
        self.assertFalse(res["sucesso"])
        self.assertIn("auditor", res["erro"])

    def test_instalar_skill_ok(self):
        origem = Path(self.tmp.name, "src"); origem.mkdir()
        (origem / "SKILL.md").write_text("# skill boa\ninstrucoes", encoding="utf-8")
        (origem / "ok.py").write_text("print('oi')\n", encoding="utf-8")
        dest = Path(self.tmp.name, "skills")
        res = tg._instalar_skill_dir(origem, "Boa Skill!", skills_dir=dest, registrar=False)
        self.assertTrue(res["sucesso"], res)
        self.assertEqual(res["nome"], "boa-skill")
        self.assertTrue((dest / "boa-skill" / "SKILL.md").is_file())

if __name__ == "__main__":
    unittest.main()
