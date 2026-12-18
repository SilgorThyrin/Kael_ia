"""Extração determinística de dados sensíveis — só cai no LLM se o regex falhar."""
import re
from pathlib import Path
import datetime, json

_SVC = r"([\w\s\-\.]+?)"
_VAL = r"(.+?)$"

_SAVE_PATTERNS = [
    re.compile(rf"salv[ae]r?\s+(?:a\s+)?senha\s+(?:do|de|da)?\s*{_SVC}\s*[:=]\s*{_VAL}", re.I),
    re.compile(rf"salv[ae]r?\s+(?:o\s+)?token\s+(?:do|de|da)?\s*{_SVC}\s*[:=]\s*{_VAL}", re.I),
    re.compile(rf"senha\s+(?:do|de|da)?\s*{_SVC}\s+(?:é|e)\s+{_VAL}", re.I),
    re.compile(rf"guard[ae]r?\s+(?:a\s+)?chave\s+(?:do|de|da)?\s*{_SVC}\s*[:=]\s*{_VAL}", re.I),
    re.compile(rf"(?:anota|memoriza|guarda|salva)[\s:]+(?:a\s+)?senha\s+(?:do|de|da)?\s*{_SVC}\s*[:=]\s*{_VAL}", re.I),
    re.compile(rf"senha[\s:]+{_SVC}\s*[:=]\s*{_VAL}", re.I),
]


def tentar_salvar(msg: str) -> str | None:
    """Se a mensagem é 'salvar senha X: Y', retorna confirmação. Senão, None."""
    for pat in _SAVE_PATTERNS:
        m = pat.search(msg)
        if m:
            servico = m.group(1).strip()
            valor = m.group(2).strip()
            if not valor:
                continue
            vault = Path.home() / ".kael_vault.json"
            dados = {}
            if vault.exists():
                try:
                    dados = json.loads(vault.read_text(encoding="utf-8"))
                except Exception:
                    dados = {}
            dados.setdefault("senhas", {})[servico] = {
                "valor": valor,
                "salvo_em": datetime.datetime.now().isoformat(),
            }
            vault.write_text(json.dumps(dados, indent=2), encoding="utf-8")
            vault.chmod(0o600)
            return f"Salvo com segurança (serviço: {servico})."
    return None


# --- Filtro Anti-XSS (aditivo para #32 Pentest) ---
import re

PADROES_XSS = [
    re.compile(r'<\s*script', re.IGNORECASE),
    re.compile(r'on\w+\s*=', re.IGNORECASE),  # onerror=, onload=, onclick=
    re.compile(r'javascript\s*:', re.IGNORECASE),
    re.compile(r'<\s*img[^>]+onerror', re.IGNORECASE),
    re.compile(r'<\s*svg[^>]+onload', re.IGNORECASE),
    re.compile(r'<\s*iframe', re.IGNORECASE),
    re.compile(r'expression\s*\(', re.IGNORECASE),
    re.compile(r'url\s*\(\s*[\'\""]\s*javascript', re.IGNORECASE),
]


PADROES_SQLI = [
    re.compile(r"'\s*OR\s+'1'\s*=\s*'1", re.IGNORECASE),
    re.compile(r"';\s*DROP\s+TABLE", re.IGNORECASE),
    re.compile(r"UNION\s+SELECT", re.IGNORECASE),
    re.compile(r"'\s*OR\s+1\s*=\s*1", re.IGNORECASE),
    re.compile(r"admin'--"),
]

PADROES_PATH_TRAVERSAL = [
    re.compile(r"\.\./"),
    re.compile(r"\.\.\\\\"),
    re.compile(r"/etc/passwd"),
    re.compile(r"/etc/shadow"),
    re.compile(r"windows\\system32", re.IGNORECASE),
    re.compile(r"%2e%2e%2f", re.IGNORECASE),
]



PADROES_RCE = [
    # Funções de execução de código
    re.compile(r"\beval\s*\(", re.IGNORECASE),
    re.compile(r"\bexec\s*\(", re.IGNORECASE),
    re.compile(r"\bcompile\s*\(", re.IGNORECASE),
    # Importação dinâmica
    re.compile(r"__import__\s*\(", re.IGNORECASE),
    re.compile(r"\bimport\s+os\b", re.IGNORECASE),
    re.compile(r"\bimport\s+subprocess\b", re.IGNORECASE),
    re.compile(r"\bimport\s+sys\b", re.IGNORECASE),
    # Execução de comandos
    re.compile(r"os\.system\s*\(", re.IGNORECASE),
    re.compile(r"os\.popen\s*\(", re.IGNORECASE),
    re.compile(r"subprocess\.", re.IGNORECASE),
    # Deserialização perigosa
    re.compile(r"pickle\.loads?\s*\(", re.IGNORECASE),
    re.compile(r"yaml\.load\s*\(", re.IGNORECASE),
    re.compile(r"marshal\.loads?\s*\(", re.IGNORECASE),
    # Introspecção perigosa
    re.compile(r"\bglobals\s*\(", re.IGNORECASE),
    re.compile(r"\blocals\s*\(", re.IGNORECASE),
    re.compile(r"\bgetattr\s*\(", re.IGNORECASE),
    re.compile(r"\bsetattr\s*\(", re.IGNORECASE),
]

PADROES_SSRF = [
    # IPs internos e localhost
    re.compile(r"https?://127\.0\.0\.1", re.IGNORECASE),
    re.compile(r"https?://localhost", re.IGNORECASE),
    re.compile(r"https?://0\.0\.0\.0", re.IGNORECASE),
    # Cloud metadata (AWS, GCP, Azure, Alibaba)
    re.compile(r"https?://169\.254\.169\.254", re.IGNORECASE),
    re.compile(r"https?://metadata\.google\.internal", re.IGNORECASE),
    re.compile(r"https?://100\.100\.100\.200", re.IGNORECASE),
    # Protocolos perigosos
    re.compile(r"gopher://", re.IGNORECASE),
    re.compile(r"file://", re.IGNORECASE),
    re.compile(r"dict://", re.IGNORECASE),
    re.compile(r"ftp://", re.IGNORECASE),
    # Redes privadas
    re.compile(r"https?://10\.", re.IGNORECASE),
    re.compile(r"https?://192\.168\.", re.IGNORECASE),
    re.compile(r"https?://172\.(1[6-9]|2[0-9]|3[01])\.", re.IGNORECASE),
]

PADROES_CMD_INJECTION = [
    re.compile(r";\s*ls\s"),
    re.compile(r"\|\s*cat\s"),
    re.compile(r"\$\(whoami\)"),
    re.compile(r"`id`"),
    re.compile(r"&&\s*rm\s"),
]

def filtrar_xss(texto: str) -> tuple[str, bool, bool]:
    """
    Sanitiza texto removendo padrões maliciosos (XSS, SQLi, Path Traversal, Cmd Injection).
    Retorna (texto_limpo, foi_modificado, deve_rejeitar).
    Se deve_rejeitar=True, o endpoint deve retornar HTTP 400.
    """
    if not texto:
        return texto, False, False
    
    texto_limpo = texto
    detectou = False
    for padrao in PADROES_XSS + PADROES_SQLI + PADROES_PATH_TRAVERSAL + PADROES_CMD_INJECTION + PADROES_SSRF + PADROES_RCE:
        if padrao.search(texto):
            detectou = True
        texto_limpo = padrao.sub('[removido]', texto_limpo)
    
    return texto_limpo, detectou, detectou


# --- Decorator para endpoints ---
from functools import wraps
from flask import request, jsonify

def filtro_xss(campo: str):
    """Decorator que REJEITA entrada maliciosa (XSS/SQLi/Path/Cmd).
    Não sobrescreve request._cached_json (causa KeyError no Flask).
    A sanitização fica a cargo do endpoint quando necessário."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            d = request.get_json(silent=True) or {}
            valor = d.get(campo, '')
            if isinstance(valor, str):
                _, _, rejeitar = filtrar_xss(valor)
                if rejeitar:
                    return jsonify({"sucesso": False, "erro": "entrada bloqueada: conteudo malicioso detectado"}), 400
            return func(*args, **kwargs)
        return wrapper
    return decorator
