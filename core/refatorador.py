"""Refatorador Inteligente: detecta code smells via AST e refatora via LLM."""
import ast
import re
from typing import List, Dict


# --- DETECÇÃO (100% AST, sem LLM) ---

def _complexidade_ciclomatica(node: ast.AST) -> int:
    """Conta decisões: if/for/while/and/or/except/with."""
    score = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With)):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += len(child.values) - 1
    return score


def detectar_smells(codigo: str) -> List[Dict]:
    """
    Retorna lista de code smells detectados.
    Cada smell: {tipo, linha, mensagem, severidade}
    """
    try:
        tree = ast.parse(codigo)
    except SyntaxError as e:
        return [{"tipo": "syntax_error", "linha": e.lineno or 0,
                 "mensagem": str(e), "severidade": "critico"}]

    smells = []
    linhas = codigo.split("\n")

    for node in ast.walk(tree):
        # Função longa (> 30 linhas)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fim = getattr(node, "end_lineno", node.lineno)
            tamanho = fim - node.lineno + 1
            if tamanho > 30:
                smells.append({
                    "tipo": "funcao_longa",
                    "linha": node.lineno,
                    "mensagem": f"Função '{node.name}' tem {tamanho} linhas (limite: 30)",
                    "severidade": "medio"
                })

            # Complexidade alta (> 8)
            cc = _complexidade_ciclomatica(node)
            if cc > 8:
                smells.append({
                    "tipo": "complexidade_alta",
                    "linha": node.lineno,
                    "mensagem": f"Função '{node.name}' tem complexidade ciclomática {cc} (limite: 8)",
                    "severidade": "alto"
                })

            # Muitos parâmetros (> 5)
            args = node.args
            total_args = len(args.args) + len(args.posonlyargs) + len(args.kwonlyargs)
            if args.vararg: total_args += 1
            if args.kwarg: total_args += 1
            if total_args > 5:
                smells.append({
                    "tipo": "muitos_parametros",
                    "linha": node.lineno,
                    "mensagem": f"Função '{node.name}' tem {total_args} parâmetros (limite: 5)",
                    "severidade": "medio"
                })

        # Classe longa (> 100 linhas)
        elif isinstance(node, ast.ClassDef):
            fim = getattr(node, "end_lineno", node.lineno)
            tamanho = fim - node.lineno + 1
            if tamanho > 100:
                smells.append({
                    "tipo": "classe_longa",
                    "linha": node.lineno,
                    "mensagem": f"Classe '{node.name}' tem {tamanho} linhas (limite: 100)",
                    "severidade": "medio"
                })

    # Duplicação de linhas (3+ linhas idênticas consecutivas, ignorando vazias)
    bloco = []
    for i, linha in enumerate(linhas, 1):
        limpa = linha.strip()
        if not limpa or limpa.startswith("#"):
            if len(bloco) >= 3:
                smells.append({
                    "tipo": "duplicacao",
                    "linha": i - len(bloco),
                    "mensagem": f"{len(bloco)} linhas idênticas consecutivas",
                    "severidade": "baixo"
                })
            bloco = []
            continue
        if bloco and bloco[-1] == limpa:
            bloco.append(limpa)
        else:
            if len(bloco) >= 3:
                smells.append({
                    "tipo": "duplicacao",
                    "linha": i - len(bloco),
                    "mensagem": f"{len(bloco)} linhas idênticas consecutivas",
                    "severidade": "baixo"
                })
            bloco = [limpa]
    if len(bloco) >= 3:
        smells.append({
            "tipo": "duplicacao",
            "linha": len(linhas) - len(bloco) + 1,
            "mensagem": f"{len(bloco)} linhas idênticas consecutivas",
            "severidade": "baixo"
        })

    # Ordenar por severidade
    ordem = {"critico": 0, "alto": 1, "medio": 2, "baixo": 3}
    smells.sort(key=lambda s: ordem.get(s["severidade"], 9))
    return smells


# --- REFATORAÇÃO (LLM) ---

def refatorar(codigo: str, smells: List[Dict] = None, llm=None) -> Dict:
    """
    Refatora o código baseado nos smells detectados.
    Retorna: {sucesso, codigo_refatorado, smells_detectados, explicacao}
    """
    if smells is None:
        smells = detectar_smells(codigo)

    if not smells:
        return {"sucesso": True, "codigo_refatorado": codigo,
                "smells_detectados": [], "explicacao": "Nenhum code smell detectado."}

    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud

    resumo_smells = "\n".join(f"- [{s['severidade']}] linha {s['linha']}: {s['mensagem']}"
                              for s in smells)

    prompt = f"""Refatore o código Python abaixo para resolver os code smells detectados.

Código original:
```python
{codigo}
```

Code smells detectados:
{resumo_smells}

Regras:
- Mantenha a mesma funcionalidade (API pública inalterada)
- Melhore legibilidade: nomes claros, funções pequenas, menos aninhamento
- Não adicione imports desnecessários
- Responda APENAS com o código refatorado, sem explicações
"""
    try:
        resposta = llm(prompt)
        resposta = re.sub(r'^```python\s*', '', resposta.strip())
        resposta = re.sub(r'\s*```$', '', resposta.strip())
        # Validar sintaxe
        ast.parse(resposta)
        return {"sucesso": True, "codigo_refatorado": resposta,
                "smells_detectados": smells,
                "explicacao": f"{len(smells)} code smells corrigidos"}
    except SyntaxError as e:
        return {"sucesso": False, "codigo_refatorado": codigo,
                "smells_detectados": smells,
                "explicacao": f"Refatoração gerou código inválido: {e}"}
    except Exception as e:
        return {"sucesso": False, "codigo_refatorado": codigo,
                "smells_detectados": smells, "explicacao": str(e)}


def refatorar_com_testes(codigo: str, llm=None) -> Dict:
    """
    Refatora e valida com testes (usa #13).
    Retorna: {sucesso, codigo_refatorado, testes_passaram, explicacao}
    """
    resultado = refatorar(codigo, llm=llm)
    if not resultado["sucesso"]:
        return resultado

    # Gerar+executar testes no código refatorado
    try:
        from core.gerador_testes import gerar_e_validar
        testes = gerar_e_validar(resultado["codigo_refatorado"])
        resultado["testes_passaram"] = testes.get("sucesso", False)
        resultado["resultado_testes"] = testes.get("resultado", {})
    except Exception:
        resultado["testes_passaram"] = None
    return resultado
