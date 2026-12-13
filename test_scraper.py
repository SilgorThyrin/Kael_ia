"""Teste do web_scraper com path correto"""
import sys
import os

# Adiciona diretório raiz ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.web_scraper import WebScraper

print("🧪 Testando WebScraper...")
scraper = WebScraper()

print("\n🔍 Buscando 'Godot 4 tutorial'...")
results = scraper.search_ddg("Godot 4 tutorial", max_results=3)

if results:
    print(f"✅ {len(results)} resultados encontrados:")
    for r in results:
        print(f"  📄 {r.get('title', 'Sem título')[:70]}")
        print(f"     {r.get('url', '')}")
else:
    print("❌ Nenhum resultado encontrado")

print("\n📝 Gerando Markdown de página...")
md = scraper.to_markdown("https://docs.godotengine.org/en/stable/getting_started/first_2d_game/index.html")
print(f"✅ {len(md)} caracteres gerados")
print(f"Preview: {md[:100]}...")
