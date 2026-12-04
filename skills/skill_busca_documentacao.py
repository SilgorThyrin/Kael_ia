"""Skill: Busca trechos de documentação oficial via DuckDuckGo HTML (Regex resiliente)."""
from __future__ import annotations
import urllib.request
import urllib.parse
import re
import json

DOCS_BASE = {
    "roblox": "site:create.roblox.com",
    "luau": "site:create.roblox.com luau",
    "godot": "site:docs.godotengine.org",
    "python": "site:docs.python.org",
    "termux": "site:wiki.termux.com"
}

def buscar_documentacao(topico: str, fonte: str = "roblox", max_resultados: int = 3) -> list:
    prefixo = DOCS_BASE.get(fonte.lower(), "")
    query = f"{prefixo} {topico}".strip()
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    try:
        html = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
        
        # Regex mais resiliente para capturar snippets do DDG
        snippets = re.findall(r'class="result__snippet[^>]*>(.*?)</a>', html, re.IGNORECASE | re.DOTALL)
        if not snippets:
            snippets = re.findall(r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', html, re.IGNORECASE | re.DOTALL)
            
        limpos = [re.sub(r'<[^>]+>', '', s).replace('&quot;', '"').replace('&amp;', '&').strip() 
                  for s in snippets[:max_resultados]]
        
        urls = re.findall(r'class="result__url"[^>]*>(.*?)</a>', html)
        
        resultados = []
        for i, snippet in enumerate(limpos):
            if len(snippet) > 20:
                resultados.append({
                    "snippet": snippet,
                    "url": urls[i] if i < len(urls) else "URL não capturada",
                    "fonte": fonte
                })
        return resultados if resultados else [{"info": "Nenhum resultado relevante encontrado. Tente termos mais específicos."}]
    except Exception as e:
        return [{"erro": str(e), "fonte": fonte}]

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: python3 skills/skill_busca_documentacao.py 'topico' [fonte]")
        sys.exit(1)
    
    topico = sys.argv[1]
    fonte = sys.argv[2] if len(sys.argv) > 2 else "roblox"
    
    print(f"🔍 Buscando documentação sobre '{topico}' em {fonte.upper()}...\n")
    resultados = buscar_documentacao(topico, fonte)
    print(json.dumps(resultados, indent=2, ensure_ascii=False))
