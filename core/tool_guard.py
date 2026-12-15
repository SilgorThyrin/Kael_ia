"""Tool Guardrails — validação pré-execução e parse estruturado de resultados."""

import re

PADROES_BLOQUEADOS = [
    (r"\brm\s+-rf\b", "comando_destrutivo", "rm -rf bloqueado"),
    (r"\bsudo\b", "privilegio", "sudo bloqueado"),
    (r"\bformat\s+[a-z]:", "comando_destrutivo", "format de disco bloqueado"),
    (r"\bdd\s+if=", "comando_destrutivo", "dd bloqueado"),
    (r"\bdel\s+/[fs]", "comando_destrutivo", "del /f ou /s bloqueado"),
    (r"\breg\s+delete\b", "comando_destrutivo", "reg delete bloqueado"),
    (r"\bbcdedit\b", "comando_destrutivo", "bcdedit bloqueado"),
    (r"\bdiskpart\b", "comando_destrutivo", "diskpart bloqueado"),
    (r"\bshutdown\s+/s", "comando_destrutivo", "shutdown bloqueado"),
    (r"\bchmod\s+777\b", "privilegio", "chmod 777 bloqueado"),
]

CAMINHOS_PROIBIDOS = ("/system/", "/proc/", "/sys/", "/dev/", "/data/data/")

FAILURE_MARKERS = (
    ("falha", "falha"),
    ("erro ao", "erro_execucao"),
    ("erro:", "erro_execucao"),
    ("expirou", "expirada"),
    ("não foi executada", "nao_executada"),
    ("nao foi executada", "nao_executada"),
    ("bloqueada", "bloqueada"),
    ("arquivo bloqueado", "arquivo_bloqueado"),
    ("arquivo nao alterado", "arquivo_nao_alterado"),
    ("não encontrado", "nao_encontrado"),
    ("not found", "nao_encontrado"),
)


def validar_subtask(subtask: str, project_path: str = "") -> dict:
    if not subtask or not str(subtask).strip():
        return {"ok": False, "erro": "subtask vazia", "erro_code": "empty",
                "hint": "descreva a ação específica", "retryable": False}

    s = str(subtask).lower()

    for pattern, code, msg in PADROES_BLOQUEADOS:
        if re.search(pattern, s):
            return {"ok": False, "erro": msg, "erro_code": code,
                    "hint": "opere apenas dentro do projeto (criar/editar/mover)",
                    "retryable": False}

    for path in CAMINHOS_PROIBIDOS:
        if path in str(subtask):
            return {"ok": False, "erro": f"caminho proibido: {path}", "erro_code": "forbidden_path",
                    "hint": "opere apenas em ~/Projetos/", "retryable": False}

    if ".." in subtask and ("/" in subtask or "\\" in subtask):
        return {"ok": False, "erro": "path traversal detectado", "erro_code": "path_traversal",
                "hint": "use caminho relativo dentro do projeto", "retryable": False}

    return {"ok": True, "erro": "", "erro_code": "", "hint": "", "retryable": True}


def parse_result(result) -> dict:
    if not result or not str(result).strip():
        return {"ok": False, "erro": "sem resultado", "erro_code": "empty_result",
                "hint": "a ferramenta não retornou nada", "retryable": True}

    s = str(result).lower()

    if "negada" in s or "negado" in s:
        return {"ok": False, "erro": str(result)[:200], "erro_code": "negada",
                "hint": "aprovação negada pelo usuário", "retryable": False}

    for marker, code in FAILURE_MARKERS:
        if marker in s:
            return {"ok": False, "erro": str(result)[:200], "erro_code": code,
                    "hint": "verifique o motivo e tente abordagem diferente", "retryable": True}

    if len(str(result).strip()) < 15:
        return {"ok": False, "erro": f"resposta suspeita: {str(result)[:80]}",
                "erro_code": "vague_success", "hint": "confirme se a ação realmente foi executada",
                "retryable": True}

    return {"ok": True, "erro": "", "erro_code": "", "hint": "", "retryable": True}
