import subprocess
import shutil

def fetch_url(url, timeout=15):
    """Fallback de web scraping usando o curl nativo do Termux (burlar Cloudflare/TLS)."""
    if not shutil.which("curl"):
        return None
    try:
        # User-Agent de navegador real + timeout
        cmd = [
            "curl", "-s", "-L", 
            "--max-time", str(timeout),
            "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            url
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout+5)
        if result.returncode == 0 and len(result.stdout) > 100:
            return result.stdout
    except Exception as e:
        print(f"[CURL-FETCHER] Falha ao buscar {url}: {e}")
    return None
