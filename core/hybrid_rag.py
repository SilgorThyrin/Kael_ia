"""Hybrid RAG — funde FTS5 (lexical) + TF-IDF vetorial com RRF."""

from typing import List, Dict

RRF_K = 60

_rag_instance = None


def _get_rag_local():
    """Cache singleton do RAGLocal (evita reabrir SQLite a cada call)."""
    global _rag_instance
    if _rag_instance is None:
        from core.rag_local import RAGLocal
        _rag_instance = RAGLocal()
    return _rag_instance


def _norm_fts5(rows) -> List[Dict]:
    """Normaliza saída de RAGLocal.buscar: dict {caminho, conteudo, score} ou tuple."""
    out = []
    for i, r in enumerate(rows or []):
        if isinstance(r, dict):
            content = r.get("conteudo") or r.get("content") or ""
            doc_id = r.get("caminho") or r.get("id") or f"fts5:{i}"
        elif isinstance(r, (list, tuple)) and len(r) >= 2:
            doc_id = str(r[0])
            content = str(r[1])
        else:
            continue
        out.append({
            "id": f"fts5:{doc_id}",
            "content": content,
            "source": "fts5",
            "metadata": {"caminho": doc_id},
            "rank": i + 1,
        })
    return out


def _norm_vetorial(rows) -> List[Dict]:
    """Normaliza saída de buscar_memoria (dicts)."""
    out = []
    for i, r in enumerate(rows or []):
        if not isinstance(r, dict):
            continue
        content = r.get("conteudo") or r.get("texto") or r.get("content") or ""
        doc_id = r.get("id") or r.get("caminho") or f"vec:{i}"
        meta = {k: v for k, v in r.items() if k not in ("conteudo", "texto", "content")}
        out.append({
            "id": f"vec:{doc_id}",
            "content": content,
            "source": "vetorial",
            "metadata": meta,
            "rank": i + 1,
        })
    return out


def _rrf_merge(listas: List[List[Dict]], k: int = RRF_K) -> List[Dict]:
    """Reciprocal Rank Fusion — combina listas ranqueadas por score 1/(k + rank)."""
    scores: Dict[str, float] = {}
    docs: Dict[str, Dict] = {}
    for lista in listas:
        for item in lista:
            doc_id = item["id"]
            rank = item["rank"]
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
            if doc_id not in docs:
                docs[doc_id] = {
                    "id": doc_id,
                    "content": item.get("content", ""),
                    "source": item.get("source", ""),
                    "metadata": dict(item.get("metadata", {})),
                }
            else:
                if len(item.get("content", "")) > len(docs[doc_id]["content"]):
                    docs[doc_id]["content"] = item.get("content", "")
                docs[doc_id]["metadata"].update(item.get("metadata", {}))
    result = []
    for doc_id, score in sorted(scores.items(), key=lambda x: -x[1]):
        d = docs[doc_id]
        d["rrf_score"] = round(score, 6)
        result.append(d)
    return result


def buscar_hibrido(query: str, top_k: int = 10,
                   usar_vetorial: bool = True,
                   usar_fts5: bool = True) -> List[Dict]:
    """
    Busca híbrida em RAG local (FTS5) + memória vetorial (TF-IDF) via RRF.

    Returns: Lista ordenada por rrf_score, cada item {id, content, source, metadata, rrf_score}
    """
    if not query or not str(query).strip():
        return []

    listas = []
    if usar_fts5:
        try:
            rag = _get_rag_local()
            fts5_rows = rag.buscar(query, top_k=top_k * 2)
            listas.append(_norm_fts5(fts5_rows))
        except Exception as e:
            print(f"[HYBRID-RAG] fts5 falhou: {e}", flush=True)

    if usar_vetorial:
        try:
            from core.memoria_vetorial import buscar_memoria
            vec_rows = buscar_memoria(query, top_k=top_k * 2)
            listas.append(_norm_vetorial(vec_rows))
        except Exception as e:
            print(f"[HYBRID-RAG] vetorial falhou: {e}", flush=True)

    if not listas:
        return []

    merged = _rrf_merge(listas)
    return merged[:top_k]
