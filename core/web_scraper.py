"""Web scraper resiliente usando requests + Scrapling Selector (sem curl_cffi)."""
import re
import requests
from core.curl_fetcher import fetch_url
from urllib.parse import urljoin
from scrapling.parser import Selector

class WebScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        })

    def _normalize_url(self, url):
        """Garante que a URL tenha scheme (https://)."""
        if not url:
            return ""
        if not url.startswith(("http://", "https://")):
            if url.startswith("//"):
                url = "https:" + url
            else:
                url = "https://" + url
        return url

    def search_ddg(self, query, max_results=5):
        """Busca no DuckDuckGo HTML com seletores Scrapling."""
        try:
            url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            page = Selector(resp.text)
            results = []
            for r in page.css(".result")[:max_results]:
                title = r.css(".result__a")[0] if r.css(".result__a") else None
                snippet = r.css(".result__snippet")[0] if r.css(".result__snippet") else None
                link = r.css(".result__url")[0] if r.css(".result__url") else None
                
                if title and title.text:
                    raw_url = link.text.strip() if link else ""
                    # Normalizar URL
                    normalized_url = self._normalize_url(raw_url)
                    results.append({
                        "title": title.text.strip(),
                        "url": normalized_url,
                        "snippet": snippet.text.strip() if snippet else ""
                    })
            return results
        except Exception as e:
            print(f"Erro na busca: {e}")
            return []

    def to_markdown(self, url):
        """Converte URL em Markdown limpo via Scrapling Selector."""
        try:
            url = self._normalize_url(url)
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            page = Selector(resp.text)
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
        except Exception as e:
            print(f"Erro ao buscar {url}: {e}")
            return None
