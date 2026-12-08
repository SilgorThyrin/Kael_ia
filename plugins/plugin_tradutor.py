"""Plugin tradutor simples (português ↔ inglês básico)."""

REGISTRO = {
    "nome": "Tradutor",
    "versao": "1.0",
    "descricao": "Tradução básica PT↔EN (dicionário local)",
    "comandos": ["/traduz", "/traduzir", "/translate"],
    "autor": "Kael"
}

DICT_PT_EN = {
    "ola": "hello", "mundo": "world", "bom dia": "good morning",
    "boa noite": "good night", "obrigado": "thank you",
    "sim": "yes", "nao": "no", "por favor": "please",
    "agua": "water", "comida": "food", "casa": "house",
    "carro": "car", "amigo": "friend", "amor": "love",
    "tempo": "time", "dia": "day", "noite": "night"
}

DICT_EN_PT = {v: k for k, v in DICT_PT_EN.items()}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /traduzir <texto>\nExemplo: /traduzir ola mundo"
    
    texto = " ".join(args).lower()
    palavras = texto.split()
    
    # Detecta idioma (se tem palavras em PT, traduz para EN)
    tem_pt = any(p in DICT_PT_EN for p in palavras)
    
    if tem_pt:
        traduzidas = [DICT_PT_EN.get(p, f"[{p}]") for p in palavras]
        return f"🇧🇷→🇺🇸 **{texto}**\n= {' '.join(traduzidas)}"
    else:
        traduzidas = [DICT_EN_PT.get(p, f"[{p}]") for p in palavras]
        return f"🇺🇸→🇧🇷 **{texto}**\n= {' '.join(traduzidas)}"
