"""Planejador multi-passo: decompoe objetivo complexo em subtarefas e gera/valida cada uma."""
import json
import re


def _default_llm():
    from core.fallback_manager import gerar_resposta_cloud
    return gerar_resposta_cloud


def _default_gerador():
    from core.gerador_dinamico import gerar_codigo_llm
    return gerar_codigo_llm


def _extrair_lista_json(texto):
    m = re.search(r'\[[^\]]*\]', texto, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        if isinstance(data, list):
            return [str(x) for x in data if str(x).strip()]
    except Exception:
        pass
    return None


def decompor_objetivo(objetivo, linguagem="python", llm=None):
    llm = llm or _default_llm()
    prompt = (
        f"Decomponha o objetivo de programacao abaixo em subtarefas pequenas, ordenadas e independentes.\n"
        f"Linguagem: {linguagem}\nObjetivo: {objetivo}\n"
        'Responda APENAS com um JSON array de strings, ex: ["criar funcao X", "validar entrada Y"]. Sem texto extra.'
    )
    try:
        bruto = llm(prompt)
        sub = _extrair_lista_json(bruto or "")
        if sub:
            return sub
    except Exception:
        pass
    return [objetivo]


def montar_codigo_final(subcodigos, linguagem="python"):
    partes = []
    for i, c in enumerate(subcodigos, 1):
        partes.append(f"# --- passo {i} ---\n{c.strip()}")
    return "\n\n".join(partes)


def executar_plano(objetivo, linguagem="python", llm=None, gerador=None):
    gerador = gerador or _default_gerador()
    plano = decompor_objetivo(objetivo, linguagem, llm=llm)
    passos = []
    codigos = []
    ok = True
    for i, sub in enumerate(plano, 1):
        res = gerador(sub, linguagem)
        if res.get("sucesso"):
            codigos.append(res["codigo"])
            passos.append({"passo": i, "sub": sub, "sucesso": True,
                           "nota": (res.get("avaliacao_qualidade") or {}).get("nota")})
        else:
            ok = False
            passos.append({"passo": i, "sub": sub, "sucesso": False, "erro": res.get("erro")})
            break
    resultado = {"sucesso": ok, "plano": plano, "passos": passos}
    if ok:
        resultado["codigo_final"] = montar_codigo_final(codigos, linguagem)
    return resultado
