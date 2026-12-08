"""Plugin de Text-to-Speech usando termux-tts-speak."""

import subprocess
import os

def handler(plugin_nome, comando, args):
    """Fala o texto usando TTS do Termux."""
    if not args:
        return "❌ Uso: /falar <texto>"
    
    texto = ' '.join(args)
    
    try:
        # Usa termux-tts-speak
        result = subprocess.run(
            ['termux-tts-speak', texto],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            return f"🔊 Falando: {texto}"
        else:
            return f"❌ Erro TTS: {result.stderr}"
    except FileNotFoundError:
        return "❌ termux-tts-speak não encontrado. Instale: pkg install termux-api"
    except Exception as e:
        return f"❌ Erro: {e}"

# Metadados do plugin
METADATA = {
    'nome': 'Áudio TTS',
    'descricao': 'Text-to-Speech usando Termux API',
    'comandos': ['/falar', '/speak', '/tts'],
    'autor': 'Kael'
}
