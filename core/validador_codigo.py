"""Validador de codigo gerado por LLM - sintaxe e regras por linguagem."""
import ast
import re

def validar_python(codigo):
    try:
        ast.parse(codigo)
        return {"sucesso": True, "erro": None}
    except SyntaxError as e:
        return {"sucesso": False, "erro": f"SyntaxError linha {e.lineno}: {e.msg}"}

def validar_gdscript(codigo):
    erros = []
    if "CharacterBody2D" in codigo and not codigo.strip().startswith("extends"):
        erros.append("CharacterBody2D requer 'extends' no topo")
    if "velocity" in codigo and "move_and_slide" not in codigo:
        erros.append("usa velocity sem move_and_slide()")
    if erros:
        return {"sucesso": False, "erro": "; ".join(erros)}
    return {"sucesso": True, "erro": None}

def validar_lua(codigo):
    erros = []
    aberturas = sum(len(re.findall(rf"\b{k}\b", codigo)) for k in ("function", "if", "for", "while"))
    fins = len(re.findall(r"\bend\b", codigo))
    if aberturas != fins:
        erros.append(f"balanceamento: {aberturas} aberturas vs {fins} 'end'")
    if len(re.findall(r"\brepeat\b", codigo)) != len(re.findall(r"\buntil\b", codigo)):
        erros.append("'repeat' sem 'until'")
    if "Touched" in codigo and "Connect" not in codigo:
        erros.append("evento Touched sem .Connect()")
    if erros:
        return {"sucesso": False, "erro": "; ".join(erros)}
    return {"sucesso": True, "erro": None}

def validar(codigo, linguagem):
    if linguagem == "python":
        return validar_python(codigo)
    if linguagem == "gdscript":
        return validar_gdscript(codigo)
    if linguagem == "lua":
        return validar_lua(codigo)
    return {"sucesso": True, "erro": None}
