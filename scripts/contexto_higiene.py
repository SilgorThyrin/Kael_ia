"""Camadas de economia de contexto para o Kael:
1. RTK: compacta saídas longas de terminal/comandos.
2. context-mode: limpa e limita retornos verbosos de ferramentas.
3. Headroom: reserva margem de segurança para evitar estouro de janela de contexto.
"""

from __future__ import annotations


def comprimir_saida_terminal(texto: str, max_chars: int = 1800) -> str:
    """Compacta saídas longas de terminal preservando erros, caminhos e resumo."""
    if not texto:
        return ""
    s = texto.strip()
    if len(s) <= max_chars:
        return s

    linhas = s.splitlines()
    if len(linhas) <= 12:
        metade = max_chars // 2 - 40
        return f"{s[:metade]}\n\n... [RTK: {len(s) - max_chars} chars omitidos] ...\n\n{s[-metade:]}"

    prioritarias: list[str] = []
    outros: list[str] = []
    palavras_chave = ("error", "erro", "exception", "traceback", "fail", "falha", "warning", "aviso", "conflict", "404", "500", "400")

    for linha in linhas:
        low = linha.lower()
        if any(p in low for p in palavras_chave) or linha.strip().startswith(("+", "-", "@@", "commit ", "fatal:")):
            prioritarias.append(linha)
        else:
            outros.append(linha)

    cabeca = linhas[:8]
    cauda = linhas[-10:]
    selecionadas: list[str] = []
    vistos: set[str] = set()

    for grupo in (cabeca, prioritarias[:25], cauda, outros[:15]):
        for l in grupo:
            if l not in vistos:
                vistos.add(l)
                selecionadas.append(l)

    resultado = "\n".join(selecionadas)
    if len(resultado) > max_chars:
        resultado = resultado[: max_chars - 60] + "\n... [RTK truncado para economizar contexto]"
    return f"{resultado}\n[RTK: {len(linhas)} linhas -> resumo compacto]"


def sanitizar_retorno_ferramenta(payload: object, max_chars: int = 2200) -> str:
    """Limita e organiza o retorno de ferramentas antes de alimentar o modelo."""
    if payload is None:
        return ""
    if isinstance(payload, (dict, list)):
        import json
        texto = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        texto = str(payload)

    texto = texto.strip()
    if len(texto) <= max_chars:
        return texto

    corte = max_chars - 80
    return (
        f"{texto[:corte]}\n"
        f"... [context-mode: retorno reduzido de {len(texto)} para {corte} chars]"
    )


def aplicar_headroom_contexto(
    contexto_texto: str,
    mensagem_usuario: str,
    limite_total_chars: int = 5600,
    headroom_chars: int = 1200,
) -> str:
    """Garante margem livre (headroom) na janela de contexto antes de enviar ao LLM."""
    ctx = (contexto_texto or "").strip()
    msg = (mensagem_usuario or "").strip()
    orcamento_ctx = max(600, limite_total_chars - headroom_chars - len(msg))

    if len(ctx) <= orcamento_ctx:
        return ctx

    # Mantém a parte final (mais recente) do contexto dentro do orçamento reservado
    recorte = ctx[-orcamento_ctx:]
    if "\n" in recorte:
        recorte = recorte.split("\n", 1)[1]
    return f"[Headroom ativo: {len(ctx) - len(recorte)} chars podados]\n{recorte}"
