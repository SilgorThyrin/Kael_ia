"""Testes do revisor de UI/UX com visão."""
import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import ui_vision_reviewer as uvr


class UIVisionReviewerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        # Criar uma imagem "falsa" (dados inválidos) para testar o fallback de exceção
        self.fake_image = Path(self.temp_dir) / "ui_test.png"
        self.fake_image.write_bytes(b"fake image data")

    def test_analisar_screenshot_imagem_inexistente(self):
        resultado = uvr.analisar_screenshot("/caminho/que/nao/existe.png")
        self.assertFalse(resultado["sucesso"])
        self.assertIn("erro", resultado)

    def test_analisar_screenshot_fallback_excecao(self):
        # Como o arquivo é inválido, o PIL falhará ao abrir, 
        # caindo no bloco 'except Exception' e acionando o fallback seguro.
        resultado = uvr.analisar_screenshot(str(self.fake_image))
        
        self.assertTrue(resultado["sucesso"])
        self.assertLessEqual(resultado["score_ux"], 10.0)
        # Deve ter registrado a falha de processamento ou falta do PIL
        self.assertTrue(len(resultado["problemas_encontrados"]) > 0 or resultado["score_ux"] < 10.0)

    def test_gerar_prompt_correcao_ui(self):
        problemas = ["Botão muito pequeno", "Contraste baixo"]
        sugestoes = ["Aumentar padding", "Mudar cor do texto"]
        
        prompt = uvr.gerar_prompt_correcao_ui(problemas, sugestoes, "gdscript")
        
        self.assertIn("Botão muito pequeno", prompt)
        self.assertIn("gdscript", prompt)
        self.assertIn("Aumentar padding", prompt)

    def test_gerar_prompt_correcao_ui_sem_problemas(self):
        prompt = uvr.gerar_prompt_correcao_ui([], [], "lua")
        self.assertIn("boas condições", prompt)


if __name__ == '__main__':
    unittest.main()
