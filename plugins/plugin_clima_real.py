"""Clima real: OpenWeatherMap (se chave válida) ou Open-Meteo (sem chave)."""
import urllib.request, urllib.parse, json, os
from core.secrets_vault import vault

REGISTRO = {"nome":"Clima Real","versao":"3.0",
    "descricao":"Clima real via Open-Meteo (sem chave) ou OpenWeatherMap",
    "comandos":["/clima_real","/tempo_real","/weather"],"autor":"Kael"}
METADATA = REGISTRO

def _json(url):
    req = urllib.request.Request(url, headers={"User-Agent":"Kael/3.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())

def _code(c):
    m = {0:"Céu limpo",1:"Predom. limpo",2:"Parcialmente nublado",3:"Nublado",
         45:"Nevoeiro",48:"Nevoeiro c/ geada",51:"Garoa leve",53:"Garoa",55:"Garoa forte",
         61:"Chuva leve",63:"Chuva",65:"Chuva forte",71:"Neve leve",73:"Neve",75:"Neve forte",
         80:"Pancadas leves",81:"Pancadas",82:"Pancadas fortes",95:"Trovoada",96:"Trovoada c/ granizo"}
    return m.get(c, f"Código {c}")

def open_meteo(cidade):
    g = _json("https://geocoding-api.open-meteo.com/v1/search?name="+urllib.parse.quote(cidade)+"&count=1&language=pt&format=json")
    res = g.get("results")
    if not res: return {"sucesso":False,"erro":f"Cidade '{cidade}' não encontrada"}
    r0 = res[0]
    w = _json(f"https://api.open-meteo.com/v1/forecast?latitude={r0['latitude']}&longitude={r0['longitude']}&current_weather=true")
    cw = w.get("current_weather",{})
    return {"sucesso":True,"cidade":r0["name"],"pais":r0.get("country",""),
            "temperatura":cw.get("temperature"),"vento":cw.get("windspeed"),
            "descricao":_code(cw.get("weathercode")),"umidade":None,"fonte":"Open-Meteo (sem chave)"}

def openweather(cidade, key):
    u = ("https://api.openweathermap.org/data/2.5/weather?q="+urllib.parse.quote(cidade)+
         "&appid="+key+"&units=metric&lang=pt_br")
    d = _json(u)
    return {"sucesso":True,"cidade":d["name"],"pais":d["sys"]["country"],
            "temperatura":d["main"]["temp"],"vento":d["wind"]["speed"],
            "descricao":d["weather"][0]["description"].title(),"umidade":d["main"]["humidity"],
            "fonte":"OpenWeatherMap"}

def handler(comando, args):
    if not args: return "⚠️ Uso: /clima_real <cidade>"
    cidade = " ".join(args)
    key = vault.obter_secret("openweathermap","api_key") or os.environ.get("OPENWEATHER_API_KEY","")
    if key and key not in ("demo","test_key_12345") and not key.startswith("test"):
        try:
            r = openweather(cidade, key)
            if r.get("sucesso"): return _fmt(r)
        except Exception:
            pass
    try:
        r = open_meteo(cidade)
        return _fmt(r) if r.get("sucesso") else f"❌ {r['erro']}"
    except Exception as e:
        return f"❌ Erro: {e}"

def _fmt(r):
    s = (f"🌤️ **{r['cidade']}, {r['pais']}**\n"
         f"🌡️ {r['temperatura']}°C\n☁️ {r['descricao']}\n💨 Vento: {r['vento']} km/h\n")
    if r.get("umidade") is not None: s += f"💧 Umidade: {r['umidade']}%\n"
    return s + f"📡 Fonte: {r['fonte']}"
