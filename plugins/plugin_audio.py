"""Plugin de Text-to-Speech via termux-tts-speak."""
import subprocess

REGISTRO = {
    "nome": "Áudio TTS",
    "versao": "2.0",
    "descricao": "Text-to-Speech usando Termux API",
    "comandos": ["/falar", "/speak", "/tts"],
    "autor": "Kael"
}
METADATA = REGISTRO

def handler(comando: str, args: list) -> str:
    if not args:
        return "❌ Uso: /falar <texto>"
    texto = " ".join(args)
    try:
        r = subprocess.run(["termux-tts-speak", texto], capture_output=True, text=True, timeout=15)
        if r.returncode == 0:
            return f"🔊 Falando: {texto}"
        return f"❌ Erro TTS: {r.stderr.strip()}"
    except FileNotFoundError:
        return "❌ termux-tts-speak não encontrado. Instale: pkg install termux-api"
    except Exception as e:
        return f"❌ Erro: {e}"
