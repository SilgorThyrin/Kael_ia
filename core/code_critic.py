import re

def validar_gdscript(codigo: str) -> dict:
    """Valida sintaxe básica e APIs comuns de GDScript (Godot 4)."""
    erros = []
    
    # 1. Checa chaves e parênteses balanceados
    if codigo.count("{") != codigo.count("}"):
        erros.append("Chaves '{ }' desbalanceadas.")
    if codigo.count("(") != codigo.count(")"):
        erros.append("Parênteses '( )' desbalanceados.")

    # 2. Checa se tem a declaração 'extends' (obrigatório no topo)
    if not re.search(r"^extends\s+[A-Za-z0-9_]+", codigo, re.MULTILINE):
        erros.append("Falta a declaração 'extends' no topo do script.")

    # 3. Alucinações comuns do LLM (Godot 3 vs Godot 4)
    if "KinematicBody2D" in codigo:
        erros.append("API obsoleta: Use 'CharacterBody2D' em vez de 'KinematicBody2D'.")
    if "move_and_slide(velocity)" in codigo:
        erros.append("API obsoleta: No Godot 4, use 'velocity = ...' e depois 'move_and_slide()'.")
    
    # 4. Checa indentação com espaços (GDScript prefere tabs ou 4 espaços)
    if re.search(r"^\t+func", codigo, re.MULTILINE):
        erros.append("Uso de tabs em funções (o padrão do Godot é 4 espaços).")

    return {"valido": len(erros) == 0, "erros": erros}

def validar_luau(codigo: str) -> dict:
    """Valida sintaxe básica de Luau (Roblox)."""
    erros = []
    if codigo.count("do") != codigo.count("end"):
        erros.append("Blocos 'do/end' desbalanceados.")
    if codigo.count("function") != codigo.count("end"):
        erros.append("Blocos 'function/end' desbalanceados.")
    if "game.Workspace" in codigo and "workspace" in codigo:
        erros.append("Mistura de 'game.Workspace' e 'workspace' no mesmo script.")
    return {"valido": len(erros) == 0, "erros": erros}
