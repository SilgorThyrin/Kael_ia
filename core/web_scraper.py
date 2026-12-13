"""Scraping resiliente com Scrapling + Markdown para RAG."""
import requests
from scrapling.parser import Selector

def _first(el, selector):
    """Pega o primeiro elemento que casa com o seletor, ou None."""
    found = el.css(selector)
    return found[0] if found else None

class WebScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        })

    def fetch(self, url, timeout=15):
        resp = self.session.get(url, timeout=timeout)
        resp.raise_for_status()
        return Selector(resp.text)

    def to_markdown(self, url):
        """Converte página em Markdown limpo para RAG (FTS5)."""
        page = self.fetch(url)
        lines = []
        for el in page.css("h1, h2, h3, h4, p, li, pre, code, td"):
            text = el.text.strip() if el.text else ""
            if not text or len(text) < 3:
                continue
            tag = el.tag
            if tag in ("h1", "h2", "h3", "h4"):
                lines.append("#" * int(tag[1]) + " " + text)
            elif tag == "li":
                lines.append("- " + text)
            elif tag in ("pre", "code"):
                lines.append("```\n" + text + "\n```")
            else:
                lines.append(text)
        return "\n\n".join(lines)

    def search_ddg(self, query, max_results=5):
        """Busca no DuckDuckGo com fallback para Bing."""
        try:
            url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
            page = self.fetch(url)
            results = []
            for r in page.css(".result")[:max_results]:
                title = _first(r, ".result__a")
                snippet = _first(r, ".result__snippet")
                link = _first(r, ".result__url")
                if title and title.text:
                    results.append({
                        "titulo": title.text.strip(),
                        "url": link.text.strip() if link else "",
                        "snippet": snippet.text.strip() if snippet else ""
                    })
            if results:
                return results
        except Exception:
            pass

        try:
            url = f"https://www.bing.com/search?q={requests.utils.quote(query)}"
            page = self.fetch(url)
            results = []
            for r in page.css("li.b_algo")[:max_results]:
                title = _first(r, "h2 a")
                snippet = _first(r, ".b_caption p")
                if title and title.text:
                    results.append({
                        "titulo": title.text.strip(),
                        "url": title.attrib.get("href", ""),
                        "snippet": snippet.text.strip() if snippet else ""
                    })
            return results
        except Exception as e:
            return [{"titulo": f"Erro: {e}", "url": "", "snippet": ""}]
