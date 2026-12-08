"""Vector store simples usando sqlite-vec para memória de longo prazo."""
import sqlite3
import json
import hashlib
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "kael_memoria.db"

def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS memorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            texto TEXT NOT NULL,
            embedding TEXT,
            timestamp TEXT NOT NULL,
            tipo TEXT DEFAULT 'geral'
        )
    """)
    conn.commit()
    return conn

def salvar_memoria(texto: str, tipo: str = "geral", embedding: list[float] = None):
    """Salva uma memória no banco."""
    conn = _get_conn()
    emb_json = json.dumps(embedding) if embedding else None
    conn.execute(
        "INSERT INTO memorias (texto, embedding, timestamp, tipo) VALUES (?, ?, ?, ?)",
        (texto, emb_json, datetime.now().isoformat(), tipo)
    )
    conn.commit()
    conn.close()

def buscar_memorias(query: str, limite: int = 5) -> list[dict]:
    """Busca memórias por similaridade de texto (busca simples por palavras)."""
    conn = _get_conn()
    # Busca por similaridade de palavras (fallback sem vetor real)
    palavras = query.lower().split()
    resultados = []
    cursor = conn.execute("SELECT id, texto, timestamp, tipo FROM memorias ORDER BY timestamp DESC")
    for row in cursor:
        texto_lower = row[1].lower()
        score = sum(1 for p in palavras if p in texto_lower)
        if score > 0:
            resultados.append({
                "id": row[0],
                "texto": row[1],
                "timestamp": row[2],
                "tipo": row[3],
                "score": score
            })
        if len(resultados) >= limite:
            break
    conn.close()
    return sorted(resultados, key=lambda x: x["score"], reverse=True)

def listar_memorias(tipo: str = None, limite: int = 20) -> list[dict]:
    """Lista memórias recentes."""
    conn = _get_conn()
    if tipo:
        cursor = conn.execute(
            "SELECT id, texto, timestamp, tipo FROM memorias WHERE tipo = ? ORDER BY timestamp DESC LIMIT ?",
            (tipo, limite)
        )
    else:
        cursor = conn.execute(
            "SELECT id, texto, timestamp, tipo FROM memorias ORDER BY timestamp DESC LIMIT ?",
            (limite,)
        )
    resultados = [{"id": r[0], "texto": r[1], "timestamp": r[2], "tipo": r[3]} for r in cursor]
    conn.close()
    return resultados

def estatisticas() -> dict:
    """Retorna estatísticas do banco."""
    conn = _get_conn()
    total = conn.execute("SELECT COUNT(*) FROM memorias").fetchone()[0]
    tipos = conn.execute("SELECT tipo, COUNT(*) FROM memorias GROUP BY tipo").fetchall()
    conn.close()
    return {
        "total_memorias": total,
        "por_tipo": {t[0]: t[1] for t in tipos}
    }

if __name__ == "__main__":
    # Teste
    salvar_memoria("Kael criou arquivo teste.py com sucesso", tipo="acao")
    salvar_memoria("Usuário pediu para criar jogo de plataforma", tipo="pedido")
    print("=== Estatísticas ===")
    print(json.dumps(estatisticas(), indent=2))
    print("\n=== Busca: 'criar' ===")
    for m in buscar_memorias("criar"):
        print(f"  [{m['score']}] {m['texto']}")
