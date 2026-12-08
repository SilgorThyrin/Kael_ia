"""Plugin de clima real usando OpenWeatherMap API (free tier: 60 req/min)."""
import urllib.request
import json
import os
from core.secrets_vault import vault
from pathlib import Path

REGISTRO = {
    "nome": "Clima Real",
    "versao": "1.0",
    "descricao": "Clima atual via OpenWeatherMap (API key necessária)",
    "comandos": ["/clima_real", "/tempo_real", "/weather"],
    "autor": "Kael"
}

# API key gratuita (registre em openweathermap.org)
API_KEY = vault.obter_secret("openweathermap", "api_key") or os.environ.get("OPENWEATHER_API_KEY", "demo")  # Substitua por sua key

def obter_clima(cidade: str) -> dict:
    """Obtém clima atual da cidade."""
    if API_KEY == "demo":
        return {"sucesso": False, "erro": "API key não configurada. Exporte OPENWEATHER_API_KEY"}
    
    url = f"https://api.openweathermap.org/data/2.5/weather?q={cidade}&appid={API_KEY}&units=metric&lang=pt_br"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Kael/1.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            return {
                "sucesso": True,
                "cidade": data["name"],
                "pais": data["sys"]["country"],
                "temperatura": data["main"]["temp"],
                "sensacao": data["main"]["feels_like"],
                "descricao": data["weather"][0]["description"].title(),
                "umidade": data["main"]["humidity"],
                "vento": data["wind"]["speed"]
            }
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"sucesso": False, "erro": f"Cidade '{cidade}' não encontrada"}
        return {"sucesso": False, "erro": f"Erro HTTP {e.code}"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /clima_real <cidade>\nExemplo: /clima_real São Paulo"
    
    cidade = " ".join(args)
    resultado = obter_clima(cidade)
    
    if resultado["sucesso"]:
        return (f"🌤️ **{resultado['cidade']}, {resultado['pais']}**\n"
                f"🌡️ Temperatura: {resultado['temperatura']}°C (sensação {resultado['sensacao']}°C)\n"
                f"☁️ {resultado['descricao']}\n"
                f"💧 Umidade: {resultado['umidade']}%\n"
                f"💨 Vento: {resultado['vento']} m/s")
    else:
        return f"❌ {resultado['erro']}"

if __name__ == "__main__":
    print(handler("/clima_real", ["São", "Paulo"]))
