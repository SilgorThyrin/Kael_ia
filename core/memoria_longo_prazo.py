import re
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.expanduser("~/.kael_memoria_longo_prazo.db")


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _inicializar_tabela():
    conn = _get_conn()
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memorias
            USING fts5(conteudo, contexto, data_criacao)
        """)
        conn.commit()
    finally:
        conn.close()


def _sanitizar_query_fts(termo: str) -> str:
    """Converte frase natural em tokens seguros para FTS5 MATCH sem quebrar com pontuação."""
    palavras = re.findall(r"[A-Za-zÀ-ÿ0-9_]{3,}", (termo or "").lower())
    stopwords = {"para", "com", "que", "como", "isso", "esse", "esta", "aqui", "mais", "uma", "uns", "das", "dos", "por", "nao", "não", "sim", "mas", "voce", "você", "kael"}
    filtradas = []
    for p in palavras:
        if p not in stopwords and p not in filtradas:
            filtradas.append(p)
    if not filtradas:
        return ""
    return " OR ".join(f'"{p}"' for p in filtradas[:6])


def salvar_lembranca(conteudo: str, contexto: str = ""):
    """Salva uma lembrança importante (preferência, decisão, projeto ou lição)."""
    if not (conteudo or "").strip():
        return
    _inicializar_tabela()
    conn = _get_conn()
    try:
        data = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn.execute(
            "INSERT INTO memorias (conteudo, contexto, data_criacao) VALUES (?, ?, ?)",
            (conteudo.strip(), contexto.strip(), data)
        )
        conn.commit()
    finally:
        conn.close()


def buscar_lembrancas(termo: str, limite: int = 3) -> list:
    """Busca lembranças relevantes sanitizando pontuação da fala natural."""
    _inicializar_tabela()
    query_fts = _sanitizar_query_fts(termo)
    if not query_fts:
        return []
    conn = _get_conn()
    try:
        cursor = conn.execute(
            "SELECT conteudo, contexto, data_criacao FROM memorias WHERE memorias MATCH ? ORDER BY rank LIMIT ?",
            (query_fts, int(limite))
        )
        return [
            {"conteudo": row[0], "contexto": row[1], "data": row[2]}
            for row in cursor.fetchall()
        ]
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()


def buscar_contexto_conversacional(msg: str, limite: int = 4) -> list:
    """Combina busca semântica da mensagem atual com fatos recentes do usuário/projetos."""
    _inicializar_tabela()
    vistos = set()
    saida = []

    for item in buscar_lembrancas(msg, limite=limite):
        chave = item["conteudo"][:100]
        if chave not in vistos:
            vistos.add(chave)
            saida.append(item)

    if len(saida) < limite:
        conn = _get_conn()
        try:
            cursor = conn.execute(
                "SELECT conteudo, contexto, data_criacao FROM memorias ORDER BY rowid DESC LIMIT ?",
                (limite,)
            )
            for row in cursor.fetchall():
                chave = row[0][:100]
                if chave not in vistos:
                    vistos.add(chave)
                    saida.append({"conteudo": row[0], "contexto": row[1], "data": row[2]})
                if len(saida) >= limite:
                    break
        except Exception:
            pass
        finally:
            conn.close()

    return saida


def resumir_e_salvar_se_novo(assunto: str, resolucao: str):
    """Atalho para salvar lições ou fatos evitando duplicatas."""
    existentes = buscar_lembrancas(assunto, limite=2)
    if any(resolucao in e["conteudo"] for e in existentes):
        return False

    salvar_lembranca(
        conteudo=f"{assunto}: {resolucao}",
        contexto="Memória persistente do Kael"
    )
    return True


_inicializar_tabela()


def registrar_resumo_topico(resumo: str, categoria: str = "resumo_topico") -> bool:
    """Grava resumo de 1 linha de tópico encerrado no SQLite FTS5 sem duplicar registros recentes."""
    texto = re.sub(r"\s+", " ", (resumo or "")).strip()
    if len(texto) < 15:
        return False

    try:
        db_file = globals().get("DB_PATH") or globals().get("MEMORIA_DB_PATH") or (Path.home() / ".kael_memoria_longo_prazo.db")
        conn = sqlite3.connect(str(db_file))
        cur = conn.cursor()

        tabelas = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "memorias" not in tabelas:
            conn.close()
            return False

        cols = [r[1] for r in cur.execute("PRAGMA table_info(memorias)").fetchall()]
        col_texto = "conteudo" if "conteudo" in cols else ("texto" if "texto" in cols else cols[1])

        existe = cur.execute(
            f"SELECT 1 FROM memorias WHERE {col_texto} = ? LIMIT 1",
            (texto,),
        ).fetchone()
        if existe:
            conn.close()
            return False

        if "categoria" in cols and "timestamp" in cols:
            from datetime import datetime
            cur.execute(
                f"INSERT INTO memorias ({col_texto}, categoria, timestamp) VALUES (?, ?, ?)",
                (texto, categoria, datetime.now().isoformat()),
            )
        elif "categoria" in cols:
            cur.execute(
                f"INSERT INTO memorias ({col_texto}, categoria) VALUES (?, ?)",
                (texto, categoria),
            )
        else:
            cur.execute(f"INSERT INTO memorias ({col_texto}) VALUES (?)", (texto,))

        row_id = cur.lastrowid
        if "memorias_fts" in tabelas and row_id:
            try:
                cur.execute(
                    "INSERT INTO memorias_fts (rowid, conteudo) VALUES (?, ?)",
                    (row_id, texto),
                )
            except Exception:
                pass

        conn.commit()
        conn.close()
        return True
    except Exception:
        return False
