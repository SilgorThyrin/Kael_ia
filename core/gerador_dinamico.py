"""Geracao dinamica v3: few-shot + validacao + retry local + fallback cloud."""
import re, requests

REGRAS = {
    "gdscript": ("gdscript",
        "Godot 4 GDScript: func/var/extends, indentacao 4 espacos. PROIBIDO: chaves para blocos, 'self.', 'def', 'end'.",
        'extends CharacterBody2D\nvar speed := 200.0\nfunc _physics_process(delta):\n    velocity.x = Input.get_axis("ui_left", "ui_right") * speed\n    move_and_slide()'),
    "lua": ("lua",
        "Roblox Luau: local/function/end. PROIBIDO: 'def', 'func', chaves para blocos.",
        'local part = Instance.new("Part")\npart.Size = Vector3.new(4, 1, 4)\npart.Parent = workspace'),
    "python": ("python",
        "Python 3: def + indentacao 4 espacos. PROIBIDO: 'func', 'end', chaves para blocos.",
        'def soma(a, b):\n    return a + b'),
}

def detectar_linguagem(objetivo, linguagem=None):
    if linguagem in REGRAS:
        return linguagem
    t = objetivo.lower()
    if "roblox" in t or "lua" in t: return "lua"
    if "godot" in t or "gdscript" in t: return "gdscript"
    return "python"

def validar_sintaxe(codigo, lang):
    erros = []
    if re.search(r"\{\s*$", codigo, re.M):
        erros.append("bloco com chave {")
    if lang == "gdscript":
        if re.search(r"\bself\.", codigo): erros.append("self. (Python)")
        if re.search(r"^\s*def\b", codigo, re.M): erros.append("def (Python)")
        if re.search(r"\bend\s*$", codigo, re.M): erros.append("end (Lua)")
    elif lang == "lua":
        if re.search(r"^\s*def\b", codigo, re.M): erros.append("def (Python)")
        if re.search(r"^\s*func\b", codigo, re.M): erros.append("func (GDScript)")
    elif lang == "python":
        if re.search(r"^\s*func\b", codigo, re.M): erros.append("func (GDScript)")
        if re.search(r"\bend\s*$", codigo, re.M): erros.append("end (Lua)")
    return erros

def _chamar(messages):
    r = requests.post("http://127.0.0.1:8080/v1/chat/completions",
        json={"messages": messages, "temperature": 0.15, "max_tokens": 700},
        timeout=120)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def _extrair(texto):
    m = re.search(r"```(?:\w+)?\s*\n(.*?)```", texto, re.S)
    return (m.group(1) if m else texto).strip()

def _texto_de_resp(resp):
    if resp is None:
        return ""
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        if resp.get("sucesso") is False:
            return ""
        for k in ("resposta", "texto", "content", "response", "message", "codigo"):
            v = resp.get(k)
            if isinstance(v, str) and v.strip():
                return v
        vals = [v for v in resp.values() if isinstance(v, str) and v.strip()]
        return max(vals, key=len) if vals else ""
    return str(resp)

def gerar_codigo_llm(objetivo, linguagem=None):
    lang = detectar_linguagem(objetivo, linguagem)
    fence, regra, exemplo = REGRAS[lang]
    sys_msg = (f"Voce gera APENAS codigo {fence} valido dentro de ```{fence} ... ```. "
               f"Regras: {regra}\nExemplo de sintaxe correta:\n{exemplo}")
    messages = [{"role": "system", "content": sys_msg},
                {"role": "user", "content": objetivo}]
    codigo = ""
    try:
        codigo = _extrair(_chamar(messages))
        erros = validar_sintaxe(codigo, lang) if codigo else ["vazio"]
        if erros:
            messages += [
                {"role": "assistant", "content": codigo},
                {"role": "user", "content": f"ERRADO: {', '.join(erros)}. Reescreva em {fence} puro seguindo o exemplo. Somente codigo."},
            ]
            codigo = _extrair(_chamar(messages))
            erros = validar_sintaxe(codigo, lang) if codigo else ["vazio"]
        if not erros:
            return {"sucesso": True, "codigo": codigo, "linguagem": lang,
                    "modo": "dinamico", "origem": "local"}
        erro_local = "sintaxe invalida: " + ", ".join(erros)
    except Exception as e:
        erro_local = f"local falhou: {e}"
    try:
        from core.fallback_manager import gerar_resposta_cloud
        resp = gerar_resposta_cloud(messages, sys_prompt=sys_msg)
        codigo_cloud = _extrair(_texto_de_resp(resp))
        erros_cloud = validar_sintaxe(codigo_cloud, lang) if codigo_cloud else ["vazio"]
        if not erros_cloud:
            return {"sucesso": True, "codigo": codigo_cloud, "linguagem": lang,
                    "modo": "dinamico", "origem": "cloud"}
        erro_cloud = "cloud reprovou: " + ", ".join(erros_cloud)
    except Exception as e:
        erro_cloud = f"cloud falhou: {e}"
    return {"sucesso": False, "erro": erro_local, "cloud_erro": erro_cloud,
            "codigo": codigo, "linguagem": lang}
