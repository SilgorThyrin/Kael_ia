"""Geracao dinamica v5: cloud-first + validador sintatico/semantico + anti-eco. Local = fallback."""
import re, requests, difflib

REGRAS = {
    "gdscript": ("gdscript",
        "Godot 4 GDScript: func/var/extends, indentacao 4 espacos. PROIBIDO: chaves para blocos, 'self.', 'def', 'end', velocity.z em 2D.",
        'extends CharacterBody2D\nvar speed := 200.0\nfunc _physics_process(delta):\n    velocity.x = Input.get_axis("ui_left", "ui_right") * speed\n    move_and_slide()'),
    "lua": ("lua",
        "Roblox Luau: local/function/end. Toque: part.Touched:Connect(function(hit) ... end); hit ja e a peca que tocou. PROIBIDO: 'def', 'func', part:Connect, hit.Part.",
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
        if re.search(r"\bvelocity\.z\b", codigo): erros.append("velocity.z nao existe em 2D")
        if "_input_process" in codigo: erros.append("_input_process nao existe")
        if "CharacterBody2D" in codigo and "move_and_slide" not in codigo:
            erros.append("CharacterBody2D sem move_and_slide")
    elif lang == "lua":
        if re.search(r"^\s*def\b", codigo, re.M): erros.append("def (Python)")
        if re.search(r"^\s*func\b", codigo, re.M): erros.append("func (GDScript)")
        if re.search(r"\bpart:Connect\b", codigo): erros.append("part:Connect nao existe")
        if re.search(r"\bhit\.Part\b", codigo): erros.append("hit.Part nao existe")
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

def _checar(codigo, lang, exemplo):
    if not codigo:
        return ["vazio"]
    erros = validar_sintaxe(codigo, lang)
    if difflib.SequenceMatcher(None, exemplo.split(), codigo.split()).ratio() > 0.9:
        erros.append("eco do exemplo (nao resolve o objetivo)")
    return erros

def gerar_codigo_llm(objetivo, linguagem=None, origem_preferida="cloud"):
    lang = detectar_linguagem(objetivo, linguagem)
    fence, regra, exemplo = REGRAS[lang]
    sys_msg = (f"Voce gera APENAS codigo {fence} valido dentro de ```{fence} ... ```. "
               f"Regras: {regra}\nExemplo de sintaxe (NAO copie, resolva o objetivo):\n{exemplo}")
    messages = [{"role": "system", "content": sys_msg},
                {"role": "user", "content": objetivo}]
    ordem = ["local", "cloud"] if origem_preferida == "local" else ["cloud", "local"]
    falhas = {}
    for origem in ordem:
        try:
            if origem == "cloud":
                from core.fallback_manager import gerar_resposta_cloud
                texto = _texto_de_resp(gerar_resposta_cloud(messages, sys_prompt=sys_msg))
            else:
                texto = _chamar(messages)
            codigo = _extrair(texto)
            erros = _checar(codigo, lang, exemplo)
            if not erros:
                return {"sucesso": True, "codigo": codigo, "linguagem": lang,
                        "modo": "dinamico", "origem": origem}
            falhas[origem] = ", ".join(erros)
        except Exception as e:
            falhas[origem] = str(e)
    return {"sucesso": False, "erro": falhas, "linguagem": lang}
