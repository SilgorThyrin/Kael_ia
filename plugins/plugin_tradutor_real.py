"""Plugin tradutor real usando MyMemory API (gratuita, 5000 req/dia)."""
import urllib.request
import json
import urllib.parse

REGISTRO = {
    "nome": "Tradutor Real",
    "versao": "1.0",
    "descricao": "Tradução PT↔EN via MyMemory API (gratuita)",
    "comandos": ["/traduzir_real", "/translate_real"],
    "autor": "Kael"
}

def traduzir(texto: str, de: str = "pt", para: str = "en") -> dict:
    """Traduz texto usando MyMemory API."""
    url = f"https://api.mymemory.translated.net/get?q={urllib.parse.quote(texto)}&langpair={de}|{para}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Kael/1.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            return {
                "sucesso": True,
                "traducao": data.get("responseData", {}).get("translatedText", ""),
                "qualidade": data.get("responseData", {}).get("match", 0)
            }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /traduzir_real <texto>\nExemplo: /traduzir_real ola mundo"
    
    texto = " ".join(args)
    resultado = traduzir(texto, "pt", "en")
    
    if resultado["sucesso"]:
        return f"🇧🇷→🇺🇸 **{texto}**\n= {resultado['traducao']}\n(qualidade: {resultado['qualidade']:.0%})"
    else:
        return f"❌ Erro: {resultado['erro']}"

if __name__ == "__main__":
    print(handler("/traduzir_real", ["ola", "mundo"]))
