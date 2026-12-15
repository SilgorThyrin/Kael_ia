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


# --- #23 DETECÇÃO DE CÓDIGO MÍNIMO (Ponytail-style) ---

def detectar_minimalismo(codigo: str) -> List[Dict]:
    """
    Detecta violações do princípio de código mínimo:
    - Imports não usados
    - Variáveis atribuídas mas nunca lidas
    - Funções/métodos nunca chamados (no próprio arquivo)
    - Blocos try/except vazios ou com 'pass' desnecessário
    - Abstrações prematuras (função de 1 linha chamada 1x)
    """
    smells = []
    try:
        tree = ast.parse(codigo)
        linhas = codigo.split("\n")
        
        # 1. Imports não usados
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    nome = alias.asname or alias.name
                    imports.append((nome, node.lineno))
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    nome = alias.asname or alias.name
                    imports.append((nome, node.lineno))
        
        for nome, linha in imports:
            # Contar ocorrências fora da linha de import
            ocorrencias = sum(1 for i, l in enumerate(linhas, 1) 
                            if i != linha and re.search(r"\b" + re.escape(nome) + r"\b", l))
            if ocorrencias == 0:
                smells.append({
                    "tipo": "import_nao_usado",
                    "linha": linha,
                    "mensagem": f"Import '{nome}' não é usado no código.",
                    "severidade": "medio"
                })
        
        # 2. Variáveis atribuídas mas nunca lidas
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        nome = target.id
                        # Ignorar _ (convenção de descarte)
                        if nome == '_':
                            continue
                        # Contar leituras (uso sem ser atribuição)
                        leituras = 0
                        for n in ast.walk(tree):
                            if isinstance(n, ast.Name) and n.id == nome:
                                # É leitura se não é o target de um Assign
                                if not (isinstance(getattr(n, '_parent', None), ast.Assign) and n in getattr(n._parent, 'targets', [])):
                                    leituras += 1
                        # Heurística simples: se aparece só 1x no AST (a própria atribuição)
                        total_usos = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == nome)
                        if total_usos == 1:
                            smells.append({
                                "tipo": "variavel_morta",
                                "linha": node.lineno,
                                "mensagem": f"Variável '{nome}' é atribuída mas nunca lida.",
                                "severidade": "baixo"
                            })
        
        # 3. Try/except com 'pass' vazio (engole exceções)
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                if (len(node.body) == 1 and isinstance(node.body[0], ast.Pass)):
                    smells.append({
                        "tipo": "except_vazio",
                        "linha": node.lineno,
                        "mensagem": "Bloco except vazio (engole exceção sem tratamento).",
                        "severidade": "alto"
                    })
        
        # 4. Funções de 1 linha chamadas apenas 1x (abstração prematura)
        funcs = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fim = getattr(node, "end_lineno", node.lineno)
                tamanho = fim - node.lineno + 1
                if tamanho <= 2:
                    funcs[node.name] = node.lineno
        
        for nome_func, linha in funcs.items():
            # Contar chamadas
            chamadas = sum(1 for n in ast.walk(tree) 
                         if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == nome_func)
            if chamadas <= 1:
                smells.append({
                    "tipo": "abstracao_prematura",
                    "linha": linha,
                    "mensagem": f"Função '{nome_func}' tem 1-2 linhas e é chamada {chamadas}x (possível abstração prematura).",
                    "severidade": "baixo"
                })
    
    except SyntaxError:
        pass
    except Exception:
        pass
    
    return smells


def refatorar_minimalista(codigo: str, llm=None) -> Dict:
    """
    Refatora código aplicando princípio de código mínimo.
    Retorna: {sucesso, codigo_refatorado, smells_detectados, explicacao}
    """
    smells = detectar_minimalismo(codigo)
    
    if not smells:
        return {"sucesso": True, "codigo_refatorado": codigo,
                "smells_detectados": [], "explicacao": "Código já segue princípio de minimalismo."}
    
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    resumo = "\n".join(f"- [{s['severidade']}] linha {s['linha']}: {s['mensagem']}" for s in smells)
    
    prompt = f"""Refatore o código Python abaixo aplicando o PRINCÍPIO DE CÓDIGO MÍNIMO.

Código original:
```python
{codigo}
```

Problemas de minimalismo detectados:
{resumo}

Regras:
- Remova imports não usados
- Remova variáveis atribuídas mas nunca lidas
- Remova funções de 1 linha chamadas apenas 1x (inline o conteúdo)
- Remova try/except vazios ou substitua por tratamento real
- Mantenha a mesma funcionalidade pública
- Responda APENAS com o código refatorado, sem explicações
"""
    try:
        resposta = llm(prompt)
        resposta = re.sub(r'^```python\s*', '', resposta.strip())
        resposta = re.sub(r'\s*```$', '', resposta.strip())
        ast.parse(resposta)  # valida sintaxe
        return {"sucesso": True, "codigo_refatorado": resposta,
                "smells_detectados": smells,
                "explicacao": f"{len(smells)} problemas de minimalismo corrigidos"}
    except SyntaxError as e:
        return {"sucesso": False, "codigo_refatorado": codigo,
                "smells_detectados": smells,
                "explicacao": f"Refatoração gerou código inválido: {e}"}
    except Exception as e:
        return {"sucesso": False, "codigo_refatorado": codigo,
                "smells_detectados": smells, "explicacao": str(e)}
