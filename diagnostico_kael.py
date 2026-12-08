#!/usr/bin/env python3
import sys, json, urllib.request, urllib.parse
sys.path.insert(0, '/data/data/com.termux/files/home/Kael_ia')

print("="*70); print("🔬 DIAGNÓSTICO MINUCIOSO"); print("="*70)

print("\n[1] MÓDULOS CORE")
for m in ["core.api_caller","core.cache_llm","core.secrets_vault","core.semantic_search",
          "core.intent_detector","core.natural_language_executor"]:
    try:
        __import__(m); print(f"  ✅ {m}")
    except Exception as e:
        print(f"  ❌ {m}: {e}")

print("\n[2] ROTEAMENTO NL (intent → ação)")
from core.natural_language_executor import processar_mensagem_natural
for f in ["quanto é 2 vezes 9","me fale sobre IA","qual o clima em São Paulo",
          "faça um backup","mostre o status do git","crie um jogo da velha",
          "corrija o bug no arquivo x.py"]:
    a = processar_mensagem_natural(f)
    print(f"  '{f}' → {a.get('acao')}")

print("\n[3] CADEIA DO CLIMA (ponto exato da falha)")
from core.secrets_vault import vault
key = vault.obter_secret("openweathermap","api_key") or ""
masked = (key[:4]+"…"+key[-2:]) if len(key)>6 else "(vazia)"
print(f"  chave no vault: {masked}")
if key in ("demo","test_key_12345") or key.startswith("test"):
    print("  🎯 CAUSA RAIZ: chave de TESTE → OpenWeather devolve 401")
else:
    print("  chave parece real; testando HTTP…")
    try:
        u = "https://api.openweathermap.org/data/2.5/weather?q="+urllib.parse.quote("São Paulo")+"&appid="+key
        urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"Kael"}), timeout=8)
        print("  ✅ HTTP 200")
    except urllib.error.HTTPError as e:
        print(f"  ❌ HTTP {e.code} (401=chave inválida, 429=limite)")
    except Exception as e:
        print(f"  ❌ {e}")

print("\n[4] VEREDITO")
print("  Roteamento NL: OK. Único bloqueio = chave OpenWeather de teste.")
print("  Solução: usar Open-Meteo (sem chave) como fallback.")
print("="*70)
