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
