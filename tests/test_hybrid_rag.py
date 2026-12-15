import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import core.hybrid_rag as hr
from core.hybrid_rag import _rrf_merge, _norm_fts5, _norm_vetorial, buscar_hibrido


class HybridRagTests(unittest.TestCase):
    def setUp(self):
        hr._rag_instance = None

    def test_rrf_doc_em_ambas_listas_sobe(self):
        lista1 = [{"id": "a", "rank": 1, "content": "c1", "source": "fts5", "metadata": {}},
                  {"id": "b", "rank": 2, "content": "c2", "source": "fts5", "metadata": {}}]
        lista2 = [{"id": "a", "rank": 1, "content": "c1b", "source": "vec", "metadata": {}},
                  {"id": "c", "rank": 2, "content": "c3", "source": "vec", "metadata": {}}]
        merged = _rrf_merge([lista1, lista2])
        self.assertEqual(merged[0]["id"], "a")
        self.assertEqual(len(merged), 3)

    def test_rrf_ordem_decrescente(self):
        lista = [{"id": f"d{i}", "rank": i + 1, "content": "x", "source": "fts5", "metadata": {}}
                 for i in range(5)]
        merged = _rrf_merge([lista])
        for i in range(1, len(merged)):
            self.assertGreaterEqual(merged[i - 1]["rrf_score"], merged[i]["rrf_score"])

    def test_norm_fts5_dict(self):
        rows = [{"caminho": "a.py", "conteudo": "def foo(): pass", "score": -1.5}]
        out = _norm_fts5(rows)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["source"], "fts5")
        self.assertEqual(out[0]["rank"], 1)
        self.assertIn("a.py", out[0]["id"])

    def test_norm_fts5_tuple(self):
        rows = [("a.py", "def foo(): pass", -1.5)]
        out = _norm_fts5(rows)
        self.assertEqual(len(out), 1)
        self.assertIn("a.py", out[0]["id"])

    def test_norm_vetorial(self):
        rows = [{"id": 42, "conteudo": "texto sobre godot", "similaridade": 0.9}]
        out = _norm_vetorial(rows)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["source"], "vetorial")
        self.assertEqual(out[0]["content"], "texto sobre godot")

    def test_buscar_hibrido_sem_dados(self):
        with patch("core.rag_local.RAGLocal") as mock_rag, \
             patch("core.memoria_vetorial.buscar_memoria", return_value=[]):
            mock_rag.return_value.buscar.return_value = []
            r = buscar_hibrido("query", top_k=5)
            self.assertEqual(r, [])

    def test_buscar_hibrido_com_mocks_ambos(self):
        with patch("core.rag_local.RAGLocal") as mock_rag, \
             patch("core.memoria_vetorial.buscar_memoria",
                   return_value=[{"id": 1, "conteudo": "memoria sobre godot", "similaridade": 0.8}]):
            mock_rag.return_value.buscar.return_value = [
                {"caminho": "doc.py", "conteudo": "script godot", "score": -1.2},
            ]
            r = buscar_hibrido("godot", top_k=5)
            self.assertGreaterEqual(len(r), 1)
            sources = {x["source"] for x in r}
            self.assertIn("fts5", sources)
            self.assertIn("vetorial", sources)

    def test_buscar_hibrido_so_fts5(self):
        with patch("core.rag_local.RAGLocal") as mock_rag:
            mock_rag.return_value.buscar.return_value = [
                {"caminho": "a.py", "conteudo": "x", "score": -1.0},
            ]
            r = buscar_hibrido("x", top_k=5, usar_vetorial=False)
            self.assertGreaterEqual(len(r), 1)
            self.assertEqual({x["source"] for x in r}, {"fts5"})

    def test_buscar_hibrido_top_k_respeitado(self):
        with patch("core.rag_local.RAGLocal") as mock_rag:
            mock_rag.return_value.buscar.return_value = [
                {"caminho": f"d{i}.py", "conteudo": "x", "score": -i} for i in range(20)
            ]
            r = buscar_hibrido("x", top_k=3, usar_vetorial=False)
            self.assertEqual(len(r), 3)


if __name__ == "__main__":
    unittest.main()
