import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.rag_chunks import chunk_codigo, RAGChunks

PY = "def soma(a, b):\n    return a + b\n\ndef sub(a, b):\n    return a - b\n"
LUA = "local M = {}\nfunction M.new(x)\n    return x\nend\nfunction M:go(y)\n    if y then\n        return y\n    end\nend\nreturn M\n"
GD = "extends Node2D\nfunc _ready():\n\tprint(1)\nfunc _process(delta):\n\tvar x = delta\n"

class ChunkTests(unittest.TestCase):
    def test_python(self):
        cs = chunk_codigo(PY, "py")
        self.assertEqual([c["simbolo"] for c in cs], ["soma", "sub"])
        self.assertEqual(cs[0]["inicio"], 1)
    def test_lua_inclui_end_e_respeita_aninhado(self):
        cs = chunk_codigo(LUA, "lua")
        self.assertEqual([c["simbolo"] for c in cs], ["M.new", "M:go"])
        self.assertTrue(cs[1]["conteudo"].rstrip().endswith("end"))
        self.assertIn("if y then", cs[1]["conteudo"])
    def test_gdscript(self):
        cs = chunk_codigo(GD, "gd")
        self.assertEqual([c["simbolo"] for c in cs], ["_ready", "_process"])
    def test_sem_funcao_vazio(self):
        self.assertEqual(chunk_codigo("x = 1\ny = 2\n", "py"), [])
    def test_index_e_busca(self):
        r = RAGChunks(str(Path(tempfile.mkdtemp()) / "rag.db"))
        r.indexar_chunks_arquivo("player.gd", GD, "gd")
        res = r.buscar_chunks("process delta", top_k=3)
        self.assertTrue(res)
        self.assertEqual(res[0]["simbolo"], "_process")
        self.assertEqual(res[0]["caminho"], "player.gd")
    def test_busca_sanitizada(self):
        r = RAGChunks(str(Path(tempfile.mkdtemp()) / "rag.db"))
        r.indexar_chunks_arquivo("a.py", PY, "py")
        res = r.buscar_chunks("soma(a,b)?? *'", top_k=3)
        self.assertTrue(any(c["simbolo"] == "soma" for c in res))
    def test_fallback_sem_funcao(self):
        r = RAGChunks(str(Path(tempfile.mkdtemp()) / "rag.db"))
        self.assertEqual(r.indexar_chunks_arquivo("data.lua", "return { a = 1, b = 2 }\n", "lua"), 1)

if __name__ == "__main__":
    unittest.main()
