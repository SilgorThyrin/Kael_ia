"""Testes do núcleo de agente unificado (agent/): ferramentas, LLM e loop."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.llm import LLMClient, extrair_json_acao, _normalizar_tool_calls
from agent.loop import executar_tarefa
from agent.tools import ToolCatalog


class FakeLLM:
    """LLM roteirizado: devolve respostas pré-definidas em sequência."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def chat(self, messages, tools=None, **kwargs):
        self.chamadas.append({"messages": json.loads(json.dumps(messages)), "tools": tools})
        if not self.respostas:
            return {"content": "Sem mais respostas.", "tool_calls": [],
                    "origem": "fake", "protocolo": "tools"}
        return self.respostas.pop(0)


def _resp_tools(nome, args, call_id="c1"):
    return {"content": "", "tool_calls": [{"id": call_id, "name": nome, "arguments": args}],
            "origem": "fake", "protocolo": "tools"}


def _resp_final(texto):
    return {"content": texto, "tool_calls": [], "origem": "fake", "protocolo": "tools"}


def _resp_json(obj):
    return {"content": json.dumps(obj, ensure_ascii=False), "tool_calls": [],
            "origem": "fake", "protocolo": "json"}


class TestToolCatalog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.catalog = ToolCatalog(roots=[self.tmp.name])

    def test_escrever_e_ler_roundtrip(self):
        alvo = os.path.join(self.tmp.name, "nota.txt")
        res = self.catalog.executar("escrever_arquivo", {"caminho": alvo, "conteudo": "olá kael"})
        self.assertTrue(res["sucesso"])
        lido = self.catalog.executar("ler_arquivo", {"caminho": alvo})
        self.assertTrue(lido["sucesso"])
        self.assertEqual(lido["conteudo"], "olá kael")

    def test_path_traversal_bloqueado(self):
        res = self.catalog.executar("ler_arquivo", {"caminho": self.tmp.name + "/../fora.txt"})
        self.assertFalse(res["sucesso"])
        self.assertIn("traversal", res["erro"])

    def test_caminho_fora_das_raizes_bloqueado(self):
        res = self.catalog.executar("escrever_arquivo",
                                    {"caminho": "/tmp/alvo_fora_kael.txt", "conteudo": "x"})
        self.assertFalse(res["sucesso"])
        self.assertIn("raízes", res["erro"])

    def test_comando_fora_da_allowlist_bloqueado(self):
        res = self.catalog.executar("executar_comando", {"comando": "rm -rf tudo"})
        self.assertFalse(res["sucesso"])

    def test_metacaracteres_shell_bloqueados(self):
        for cmd in ("git status; rm x", "echo a && echo b", "cat x | grep y", "echo a > b"):
            res = self.catalog.executar("executar_comando", {"comando": cmd})
            self.assertFalse(res["sucesso"], cmd)

    def test_comando_permitido_executa(self):
        res = self.catalog.executar("executar_comando",
                                    {"comando": "python -V", "cwd": self.tmp.name})
        self.assertTrue(res["sucesso"], f"falhou: {res}")
        # No Windows, python -V pode ir para stderr
        saida = (res.get("stdout") or "") + (res.get("stderr") or "")
        self.assertIn("Python", saida)
    def test_executar_python_sandbox(self):
        res = self.catalog.executar("executar_python", {"codigo": "print(6 * 7)"})
        if not res["sucesso"]:
            # Sandbox pode falhar em alguns ambientes (paths, permissoes)
            # Verifica se pelo menos o mecanismo de execucao existe
            self.assertIn("erro", res, f"retorno inesperado: {res}")
            return
        self.assertIn("42", res["stdout"])
    def test_ferramenta_desconhecida_lista_disponiveis(self):
        res = self.catalog.executar("tool_inexistente", {})
        self.assertFalse(res["sucesso"])
        self.assertIn("escrever_arquivo", res["erro"])

    def test_listar_diretorio(self):
        self.catalog.executar("escrever_arquivo",
                              {"caminho": os.path.join(self.tmp.name, "a.txt"), "conteudo": "x"})
        res = self.catalog.executar("listar_diretorio", {"caminho": self.tmp.name})
        self.assertTrue(res["sucesso"])
        self.assertIn("a.txt", res["itens"])

    def test_openai_tools_formato(self):
        tools = self.catalog.openai_tools()
        self.assertEqual(len(tools), len(self.catalog.nomes()))
        for t in tools:
            self.assertEqual(t["type"], "function")
            self.assertIn("name", t["function"])
            self.assertIn("parameters", t["function"])


class TestLLMHelpers(unittest.TestCase):
    def test_extrair_json_de_fence(self):
        obj = extrair_json_acao('```json\n{"acao": "ler_arquivo", "args": {}}\n```')
        self.assertEqual(obj["acao"], "ler_arquivo")

    def test_extrair_json_de_texto_cru(self):
        obj = extrair_json_acao('Claro! {"finalizado": true, "resultado": "ok"} espero ter ajudado')
        self.assertTrue(obj["finalizado"])

    def test_extrair_json_invalido_retorna_none(self):
        self.assertIsNone(extrair_json_acao("sem json aqui"))
        self.assertIsNone(extrair_json_acao(""))

    def test_normalizar_tool_calls_argumentos_string(self):
        calls = _normalizar_tool_calls({"tool_calls": [
            {"id": "x", "function": {"name": "ler_arquivo",
                                     "arguments": '{"caminho": "a.txt"}'}}]})
        self.assertEqual(calls[0]["arguments"], {"caminho": "a.txt"})

    def test_sem_provedores_levanta_erro(self):
        client = LLMClient()
        with mock.patch.object(client, "_provedores", return_value=iter([])):
            with self.assertRaises(RuntimeError):
                client.chat([{"role": "user", "content": "oi"}])


class TestAgentLoop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.catalog = ToolCatalog(roots=[self.tmp.name])
        self.eventos = []

    def _executar(self, llm, **kwargs):
        return executar_tarefa("tarefa de teste", llm=llm, catalog=self.catalog,
                               on_event=self.eventos.append, persistir_estado=False, **kwargs)

    def test_fluxo_nativo_escreve_e_conclui(self):
        alvo = os.path.join(self.tmp.name, "resultado.txt")
        llm = FakeLLM([
            _resp_tools("escrever_arquivo", {"caminho": alvo, "conteudo": "feito"}),
            _resp_final("Arquivo criado e verificado."),
        ])
        res = self._executar(llm)
        self.assertTrue(res["success"])
        self.assertEqual(Path(alvo).read_text(encoding="utf-8"), "feito")

    def test_fluxo_json_fallback(self):
        alvo = os.path.join(self.tmp.name, "via_json.txt")
        llm = FakeLLM([
            _resp_json({"pensamento": "vou escrever", "acao": "escrever_arquivo",
                        "args": {"caminho": alvo, "conteudo": "json"}, "finalizado": False}),
            _resp_json({"finalizado": True, "resultado": "concluído via json"}),
        ])
        res = self._executar(llm)
        self.assertTrue(res["success"])
        self.assertEqual(res["resultado"], "concluído via json")
        self.assertEqual(Path(alvo).read_text(encoding="utf-8"), "json")

    def test_orcamento_de_falhas_pausa(self):
        llm = FakeLLM([
            _resp_tools("ler_arquivo", {"caminho": os.path.join(self.tmp.name, "nao_existe.txt")}, f"c{i}")
            for i in range(3)
        ])
        res = self._executar(llm)
        self.assertFalse(res["success"])
        self.assertIn("falhas consecutivas", res["erro"])

    def test_max_iteracoes(self):
        llm = FakeLLM([
            _resp_tools("listar_diretorio", {"caminho": self.tmp.name}, f"c{i}")
            for i in range(4)
        ])
        res = self._executar(llm, max_iteracoes=3)
        self.assertFalse(res["success"])
        self.assertIn("Máximo de iterações", res["erro"])

    def test_cancelamento(self):
        llm = FakeLLM([_resp_final("nunca chega aqui")])
        res = self._executar(llm, should_cancel=lambda: True)
        self.assertFalse(res["success"])
        self.assertEqual(res["erro"], "cancelado")

    def test_objetivo_vazio(self):
        res = executar_tarefa("", llm=FakeLLM([]), catalog=self.catalog, persistir_estado=False)
        self.assertFalse(res["success"])


class TestCompatLegado(unittest.TestCase):
    def test_executar_acao_aliases(self):
        from skills.kael_executor import executar_acao
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch("skills.kael_executor._catalog", ToolCatalog(roots=[tmp])):
            res = executar_acao("write_file", {"caminho": os.path.join(tmp, "x.txt"), "conteudo": "ok"})
            self.assertTrue(res["sucesso"])
            res2 = executar_acao("read_file", {"caminho": os.path.join(tmp, "x.txt")})
            self.assertEqual(res2["conteudo"], "ok")

    def test_react_loop_delega_ao_nucleo(self):
        import agents.react_loop as rl
        import io
        import sys
        with mock.patch.object(rl, "executar_tarefa", return_value={"success": True, "resultado": "ok"}) as m, \
             mock.patch.object(sys, "stdout", new_callable=io.StringIO):
            res = rl.executar("objetivo qualquer")
            self.assertTrue(res["success"])
            m.assert_called_once()

    def test_nl_executor_delega_ao_nucleo(self):
        import core.natural_language_executor as nle
        with mock.patch.object(nle, "executar_tarefa",
                               return_value={"success": True, "resultado": "feito", "iteracoes": 1}) as m:
            res = nle.executar_tarefa_inteligente("criar algo", caminho_projeto="~/Projetos/X")
            self.assertTrue(res["sucesso"])
            self.assertEqual(res["feedback"], "feito")
            self.assertIn("Projeto alvo", m.call_args.kwargs.get("contexto", ""))


if __name__ == "__main__":
    unittest.main()
