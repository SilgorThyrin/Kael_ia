"""RAG por chunks (funcao/bloco) — aditivo sobre RAGLocal, sem alterar a busca existente."""
import re
from pathlib import Path
from core.rag_local import RAGLocal


def _starts(lines, lang):
    out = []
    for i, l in enumerate(lines):
        if not l or l[0] in " \t":
            continue
        if lang in ("py", "python"):
            m = re.match(r'(?:async\s+)?(?:def|class)\s+(\w+)', l)
        elif lang in ("gd", "gdscript"):
            m = re.match(r'func\s+(\w+)', l)
        elif lang == "lua":
            m = re.match(r'(?:local\s+)?function\s+([\w.:]+)', l) or re.match(r'([\w.:]+)\s*=\s*function', l)
        else:
            m = None
        if m:
            out.append((i, m.group(1)))
    return out


def chunk_codigo(conteudo, linguagem):
    lang = (linguagem or "").lower().lstrip(".")
    lines = conteudo.split("\n")
    starts = _starts(lines, lang)
    chunks = []
    for k, (i, name) in enumerate(starts):
        if lang == "lua":
            j = i + 1; fim = None
            while j < len(lines):
                l = lines[j]
                if l and l[0] not in " \t" and l.strip().startswith("end"):
                    fim = j; break
                j += 1
            if fim is None:
                fim = (starts[k + 1][0] - 1) if k + 1 < len(starts) else len(lines) - 1
        else:
            j = i + 1
            while j < len(lines):
                l = lines[j]
                if l.strip() and (len(l) - len(l.lstrip())) == 0:
                    break
                j += 1
            fim = j - 1
        body = "\n".join(lines[i:fim + 1]).strip("\n")
        if body.strip():
            chunks.append({"simbolo": name, "inicio": i + 1, "fim": fim + 1, "conteudo": body})
    return chunks


class RAGChunks(RAGLocal):
    def __init__(self, db_path="data/rag_index.db"):
        super().__init__(db_path)
        self.conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(
                caminho, simbolo, linguagem,
                inicio UNINDEXED, fim UNINDEXED,
                conteudo, hash, tokenize='unicode61'
            )
        """)
        self.conn.commit()

    def indexar_chunks_arquivo(self, caminho, conteudo, linguagem):
        chunks = chunk_codigo(conteudo, linguagem)
        if not chunks:
            chunks = [{"simbolo": "(arquivo)", "inicio": 1,
                       "fim": conteudo.count("\n") + 1, "conteudo": conteudo}]
        self.conn.execute("DELETE FROM chunks WHERE caminho = ?", (caminho,))
        n = 0
        for c in chunks:
            h = self._gerar_hash(c["conteudo"])
            self.conn.execute(
                "INSERT INTO chunks (caminho, simbolo, linguagem, inicio, fim, conteudo, hash) VALUES (?,?,?,?,?,?,?)",
                (caminho, c["simbolo"], linguagem, str(c["inicio"]), str(c["fim"]), c["conteudo"], h))
            n += 1
        self.conn.commit()
        return n

    def indexar_projeto_chunks(self, diretorio, extensoes=(".py", ".gd", ".lua")):
        dirp = Path(diretorio)
        if not dirp.exists():
            return {"arquivos": 0, "chunks": 0}
        total = 0; arquivos = 0
        for ext in extensoes:
            for fp in dirp.rglob(f"*{ext}"):
                if any(p.startswith('.') or p in ('venv', '__pycache__', 'node_modules') for p in fp.parts):
                    continue
                if fp.is_file():
                    try:
                        txt = fp.read_text(encoding="utf-8")
                        if len(txt.strip()) > 20:
                            total += self.indexar_chunks_arquivo(str(fp), txt, fp.suffix.lstrip("."))
                            arquivos += 1
                    except Exception:
                        pass
        return {"arquivos": arquivos, "chunks": total}

    def buscar_chunks(self, query, top_k=5):
        ql = re.sub(r'[^a-zA-Z0-9\s]', ' ', query)
        if not ql.strip():
            return []
        termos = " OR ".join(t + "*" for t in ql.split())
        try:
            cur = self.conn.execute(
                """SELECT caminho, simbolo, linguagem, inicio, fim, conteudo, bm25(chunks) as score
                   FROM chunks WHERE chunks MATCH ? ORDER BY score ASC LIMIT ?""",
                (termos, top_k))
            return [{"caminho": r[0], "simbolo": r[1], "linguagem": r[2],
                     "inicio": int(r[3]), "fim": int(r[4]), "conteudo": r[5], "score": r[6]}
                    for r in cur.fetchall()]
        except Exception as e:
            print(f"⚠️ Erro busca chunks: {e}")
            return []
