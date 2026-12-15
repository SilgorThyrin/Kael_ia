import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.tool_guard import validar_subtask, parse_result


class ToolGuardTests(unittest.TestCase):
    def test_subtask_vazia_bloqueada(self):
        r = validar_subtask("")
        self.assertFalse(r["ok"])
        self.assertEqual(r["erro_code"], "empty")

    def test_comando_destrutivo_bloqueado(self):
        r = validar_subtask("executar rm -rf /tmp/test")
        self.assertFalse(r["ok"])
        self.assertEqual(r["erro_code"], "comando_destrutivo")

    def test_caminho_proibido_bloqueado(self):
        r = validar_subtask("editar /system/build.prop")
        self.assertFalse(r["ok"])
        self.assertEqual(r["erro_code"], "forbidden_path")

    def test_subtask_normal_permitida(self):
        r = validar_subtask("Criar a pasta assets dentro do projeto")
        self.assertTrue(r["ok"])

    def test_parse_result_falha_detectada(self):
        r = parse_result("Falha ao criar diretório: permission denied")
        self.assertFalse(r["ok"])
        self.assertTrue(r["retryable"])

    def test_parse_result_negada_nao_retryable(self):
        r = parse_result("Subtarefa negada; execução autônoma interrompida.")
        self.assertFalse(r["ok"])
        self.assertFalse(r["retryable"])

    def test_parse_result_ok(self):
        r = parse_result("Diretório criado: /path/to/assets")
        self.assertTrue(r["ok"])

    def test_parse_result_vago(self):
        r = parse_result("ok")
        self.assertFalse(r["ok"])
        self.assertEqual(r["erro_code"], "vague_success")


if __name__ == "__main__":
    unittest.main()
