"""Plugin de geração de imagens via Pollinations.ai (gratuita, sem API key)."""
import urllib.request
import json
from pathlib import Path
from datetime import datetime

REGISTRO = {
    "nome": "Imagem",
    "versao": "1.0",
    "descricao": "Gera imagens via Pollinations.ai (gratuita)",
    "comandos": ["/imagem", "/img", "/gerar"],
    "autor": "Kael"
}

IMAGENS_DIR = Path(__file__).resolve().parent.parent / "data" / "media" / "geradas"

def gerar_imagem_url(prompt: str, width: int = 512, height: int = 512) -> str:
    """Gera URL da imagem via Pollinations.ai."""
    prompt_encoded = urllib.request.quote(prompt)
    return f"https://image.pollinations.ai/prompt/{prompt_encoded}?width={width}&height={height}&nologo=true"

def baixar_imagem(url: str, nome_arquivo: str) -> Path | None:
    """Baixa a imagem para data/media/geradas/."""
    IMAGENS_DIR.mkdir(parents=True, exist_ok=True)
    caminho = IMAGENS_DIR / nome_arquivo
    try:
        urllib.request.urlretrieve(url, str(caminho))
        return caminho
    except Exception as e:
        print(f"Erro ao baixar: {e}")
        return None

def handler(comando: str, args: list) -> str:
    if not args:
        return "⚠️ Uso: /imagem <descrição>\nExemplo: /imagem gato astronauta no espaço"
    
    prompt = " ".join(args)
    url = gerar_imagem_url(prompt)
    
    # Tenta baixar
    nome_arquivo = f"kael_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    caminho = baixar_imagem(url, nome_arquivo)
    
    if caminho and caminho.exists():
        tamanho_kb = caminho.stat().st_size // 1024
        return (f"🖼️ **Imagem gerada!**\n"
                f"📝 Prompt: {prompt}\n"
                f"📁 Arquivo: {caminho.name}\n"
                f"📏 Tamanho: {tamanho_kb} KB\n"
                f"🔗 URL: {url}")
    else:
        return (f"🖼️ **Imagem gerada (URL):**\n"
                f"📝 Prompt: {prompt}\n"
                f"🔗 {url}\n"
                f"⚠️ Download falhou, mas a URL está válida")

if __name__ == "__main__":
    print(handler("/imagem", ["gato", "astronauta"]))
