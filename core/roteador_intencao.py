"""Roteia cada pedido para o motor LOCAL (sensível) ou CLOUD (geral)."""
import re

# Palavras que FORÇAM local — dados que nunca devem sair do device
_GATILHOS_LOCAL = (
    "senha", "password", "passwd", "token", "api key", "apikey",
    "chave de api", "chave api", "secret", "segredo", "credencial",
    "cpf", "cnpj", "cartão", "cartao", "pix", "cvv",
    "conta bancária", "conta bancaria", "cartao de credito", "cartão de crédito",
    "backup pessoal", "contatos", "sms", "whatsapp", "criptograf",
    ".ssh", "id_rsa", "id_ed25519", ".env", "android/data",
)

# Palavras que indicam tarefa geral (aceita cloud)
_GATILHOS_CLOUD = (
    "explica", "explicar", "como funciona", "o que é", "o que e",
    "escreve", "criar", "gerar", "traduzir", "resumir",
    "código", "codigo", "função", "funcao", "classe", "algoritmo",
    "gdd", "game design", "roteiro", "história", "historia", "personagem",
    "pesquise", "pesquisar", "buscar na web", "notícias", "noticias",
)

_REDIGIR = (
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "[REDACTED_OPENAI]"),
    (re.compile(r"gsk_[A-Za-z0-9]{20,}"), "[REDACTED_GROQ]"),
    (re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"), "[REDACTED_ANTHROPIC]"),
    (re.compile(r"AIza[A-Za-z0-9_-]{20,}"), "[REDACTED_GOOGLE]"),
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[REDACTED_CPF]"),
    (re.compile(r"\b\d{16}\b"), "[REDACTED_CARD]"),
)


def classificar(msg: str, forcar: str | None = None) -> str:
    """Retorna 'local' ou 'cloud'. forcar: 'local' | 'cloud' | None."""
    if forcar in ("local", "cloud"):
        return forcar
    low = (msg or "").lower()

    # Local tem prioridade
    if any(g in low for g in _GATILHOS_LOCAL):
        return "local"
    if re.search(r"(/\.ssh/|/\.env\b|Android/data|id_rsa|id_ed25519)", msg or ""):
        return "local"
    if any(c in low for c in ("executar comando", "rodar comando", "shell ", "instalar ", "apagar ", "deletar ", "rm -")):
        return "local"

    return "cloud"  # padrão = externo (rápido)


def redigir(texto: str) -> str:
    """Remove padrões de chave/CPF/cartão antes de enviar ao cloud."""
    if not texto:
        return texto
    out = texto
    for pat, sub in _REDIGIR:
        out = pat.sub(sub, out)
    return out
