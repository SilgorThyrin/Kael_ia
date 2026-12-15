"""Testes do revisor de UI/UX (#21 + #24 design genérico)."""
import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import ui_vision_reviewer as uvr


class UIVisionReviewerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.fake_image = Path(self.temp_dir) / "ui_test.png"
        self.fake_image.write_bytes(b"fake image data")

    # --- #21 testes originais ---
    def test_analisar_screenshot_imagem_inexistente(self):
        resultado = uvr.analisar_screenshot("/caminho/que/nao/existe.png")
        self.assertFalse(resultado["sucesso"])
        self.assertIn("erro", resultado)

    def test_analisar_screenshot_fallback_excecao(self):
        resultado = uvr.analisar_screenshot(str(self.fake_image))
        self.assertTrue(resultado["sucesso"])
        self.assertLessEqual(resultado["score_ux"], 10.0)

    def test_gerar_prompt_correcao_ui(self):
        problemas = ["Botão muito pequeno", "Contraste baixo"]
        sugestoes = ["Aumentar padding", "Mudar cor do texto"]
        prompt = uvr.gerar_prompt_correcao_ui(problemas, sugestoes, "gdscript")
        self.assertIn("Botão muito pequeno", prompt)
        self.assertIn("gdscript", prompt)

    def test_gerar_prompt_correcao_ui_sem_problemas(self):
        prompt = uvr.gerar_prompt_correcao_ui([], [], "lua")
        self.assertIn("boas condições", prompt)

    # --- #24 testes de design genérico ---
    def test_analisar_design_generico_gradiente(self):
        css = "body { background: linear-gradient(to bottom, #fff, #000); }"
        problemas = uvr.analisar_design_generico(css)
        tipos = [p["tipo"] for p in problemas]
        self.assertIn("gradiente_default", tipos)

    def test_analisar_design_generico_paleta_roxa(self):
        css = ".btn { background: #8B5CF6; color: white; }"
        problemas = uvr.analisar_design_generico(css)
        tipos = [p["tipo"] for p in problemas]
        self.assertIn("paleta_roxa_ia", tipos)

    def test_analisar_design_generico_contraste_baixo(self):
        css = "p { color: #9CA3AF; background: #F3F4F6; }"
        problemas = uvr.analisar_design_generico(css)
        tipos = [p["tipo"] for p in problemas]
        self.assertIn("contraste_baixo", tipos)

    def test_analisar_design_generico_css_limpo(self):
        css = ".custom { background: #1a1a2e; color: #e94560; font-family: 'Inter', sans-serif; }"
        problemas = uvr.analisar_design_generico(css)
        self.assertEqual(len(problemas), 0)

    def test_revisar_ui_completa_com_css_generico(self):
        css = "body { background: linear-gradient(to bottom, #fff, #000); } .btn { background: #8B5CF6; }"
        resultado = uvr.revisar_ui_completa(str(self.fake_image), codigo_css=css)
        self.assertTrue(resultado["sucesso"])
        self.assertIn("problemas_generics", resultado)
        self.assertGreater(len(resultado["problemas_generics"]), 0)
        # Score deve ter sido reduzido pelos problemas genéricos
        self.assertLess(resultado["score_ux"], 10.0)

    def test_analisar_screenshot_com_vision_fallback(self):
        # Deve cair no fallback heurístico (NotImplementedError)
        resultado = uvr.analisar_screenshot_com_vision(str(self.fake_image))
        self.assertTrue(resultado["sucesso"])


if __name__ == '__main__':
    unittest.main()
