"""Web scraper resiliente usando requests (sem dependências de Rust/C++)."""
import requests
import re

class WebScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        })

    def search_ddg(self, query, max_results=5):
        """Busca no DuckDuckGo HTML usando requests."""
        url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            html = resp.text
            results = []
            # Regex para extrair resultados do HTML do DDG
            pattern = r'<a rel="nofollow" class="result__a" href="([^"]+)">(.*?)</a>.*?<a class="result__snippet[^>]*>(.*?)</a>'
            matches = re.findall(pattern, html, re.DOTALL | re.IGNORECASE)
            for match in matches[:max_results]:
                url_res = match[0]
                title = re.sub(r'<[^>]+>', '', match[1]).strip()
                snippet = re.sub(r'<[^>]+>', '', match[2]).strip()
                if title and url_res:
                    results.append({"title": title, "url": url_res, "snippet": snippet})
            return results
        except Exception as e:
            print(f"Erro na busca: {e}")
            return []

    def to_markdown(self, url):
        """Busca URL e extrai texto limpo (Markdown simplificado)."""
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            html = resp.text
            # Remove scripts e styles
            text = re.sub(r'<script.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r'<style.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
            # Remove tags HTML
            text = re.sub(r'<[^>]+>', '\n', text)
            # Limpa espaços em branco
            text = re.sub(r'\n\s*\n', '\n\n', text)
            return text.strip()
        except Exception as e:
            print(f"Erro ao buscar {url}: {e}")
            return None
