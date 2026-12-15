"""Verificação independente de código gerado (Verify-First)."""
import os
from pathlib import Path
from typing import Dict


def _detectar_linguagem(p: Path) -> str:
    return {
        ".py": "python",
        ".gd": "gdscript",
        ".lua": "luau",
        ".luau": "luau",
        ".cs": "csharp",
        ".js": "javascript",
        ".ts": "typescript",
    }.get(p.suffix.lower(), "unknown")


def _checar_sintaxe(conteudo: str, linguagem: str) -> Dict:
    if linguagem == "python":
        try:
            import ast
            ast.parse(conteudo)
            return {"ok": True, "detalhe": "ok"}
        except SyntaxError as e:
            return {"ok": False, "detalhe": f"SyntaxError linha {e.lineno}: {e.msg}"}
    if linguagem == "gdscript":
        try:
            from core.code_critic import validar_gdscript
            v = validar_gdscript(conteudo)
            erros = v.get("erros") or []
            return {"ok": bool(v.get("valido", False)), "detalhe": "; ".join(erros) if erros else "ok"}
        except Exception as e:
            return {"ok": False, "detalhe": f"code_critic falhou: {e}"}
    if linguagem == "luau":
        try:
            from core.code_critic import validar_luau
            v = validar_luau(conteudo)
            erros = v.get("erros") or []
            return {"ok": bool(v.get("valido", False)), "detalhe": "; ".join(erros) if erros else "ok"}
        except Exception as e:
            return {"ok": False, "detalhe": f"code_critic falhou: {e}"}
    return {"ok": True, "detalhe": f"sem validador para '{linguagem}'"}


def verificar_codigo_sandbox(caminho: str, linguagem: str = "auto") -> Dict:
    """Verificação independente de um arquivo de código. Sem dependência do LLM."""
    p = Path(os.path.expanduser(str(caminho)))
    checks = []

    if not p.is_file():
        return {"verified": False, "checks": [{"nome": "existe", "ok": False, "detalhe": str(p)}],
                "motivo": "arquivo não existe", "linguagem": linguagem}

    checks.append({"nome": "existe", "ok": True, "detalhe": str(p)})

    try:
        conteudo = p.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        return {"verified": False, "checks": checks + [{"nome": "leitura", "ok": False, "detalhe": str(e)}],
                "motivo": f"erro lendo: {e}", "linguagem": linguagem}

    nao_vazio = len(conteudo.strip()) >= 10
    checks.append({"nome": "conteudo", "ok": nao_vazio, "detalhe": f"{len(conteudo.strip())} chars"})

    if linguagem == "auto":
        linguagem = _detectar_linguagem(p)

    sint = _checar_sintaxe(conteudo, linguagem)
    checks.append({"nome": f"sintaxe_{linguagem}", "ok": sint["ok"], "detalhe": sint["detalhe"]})

    verified = all(c["ok"] for c in checks)
    motivo = "" if verified else "; ".join(f"{c['nome']}: {c['detalhe']}" for c in checks if not c["ok"])

    return {"verified": verified, "checks": checks, "motivo": motivo, "linguagem": linguagem}
