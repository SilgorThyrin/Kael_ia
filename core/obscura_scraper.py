# -*- coding: utf-8 -*-
"""Wrapper para o Obscura (Headless Browser em Rust) via CDP."""
import subprocess
import time
import os
from pathlib import Path

OBSCURA_PATH = r"C:\PortableAI\obscura\obscura.exe"
CDP_PORT = 9222

def _is_running():
    try:
        import urllib.request
        urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=2)
        return True
    except Exception:
        return False

def garantir_obscura():
    """Inicia o Obscura se não estiver rodando."""
    if _is_running():
        return True
    if not Path(OBSCURA_PATH).exists():
        return False
    
    try:
        # Inicia o servidor CDP em segundo plano
        subprocess.Popen(
            [OBSCURA_PATH, "serve", "-p", str(CDP_PORT)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        # Aguardar inicialização (o Obscura é rápido, mas damos um tempo)
        for _ in range(10):
            time.sleep(0.5)
            if _is_running():
                return True
        return False
    except Exception as e:
        print(f"Erro ao iniciar Obscura: {e}")
        return False

def raspar_url(url: str, timeout: int = 15) -> dict:
    """Raspa uma URL usando o Obscura via Playwright CDP."""
    if not garantir_obscura():
        return {"sucesso": False, "erro": "Falha ao iniciar o Obscura. Verifique o caminho ou permissões."}
    
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            # Conecta ao CDP do Obscura
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP_PORT}")
            context = browser.new_context()
            page = context.new_page()
            
            # Navega e aguarda carregamento básico
            response = page.goto(url, timeout=timeout * 1000, wait_until="domcontentloaded")
            
            if not response or response.status >= 400:
                return {"sucesso": False, "erro": f"HTTP {response.status if response else 'Unknown'}"}
            
            # Extrai texto e título
            titulo = page.title()
            conteudo = page.evaluate("document.body.innerText")
            
            browser.close()
            
            return {
                "sucesso": True,
                "url": url,
                "titulo": titulo,
                "conteudo": conteudo[:4000],  # Limite para não estourar contexto
                "truncado": len(conteudo) > 4000
            }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
