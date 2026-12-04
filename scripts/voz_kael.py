"""Interface de voz bidirecional para o Kael via Termux:API."""
from __future__ import annotations
import subprocess
import sys
import requests
import re
from pathlib import Path

# Configuração
API_URL = "http://127.0.0.1:8000/chat"  # Ajuste se sua porta for diferente

def limpar_texto_para_tts(texto: str) -> str:
    """Remove markdown e caracteres que atrapalham a síntese de voz."""
    texto = re.sub(r'\*+', '', texto)  # Remove asteriscos
    texto = re.sub(r'#+', '', texto)   # Remove hashtags
    texto = re.sub(r'`+', '', texto)   # Remove crases
    texto = re.sub(r'\n+', '. ', texto) # Quebras de linha viram pausas
    return texto.strip()

def ouvir() -> str:
    """Captura fala do usuário."""
    print("🎤 Ouvindo... (fale agora)")
    # Opcional: beep para indicar que está ouvindo
    subprocess.run(["termux-vibrate", "-d", "100"], capture_output=True)
    
    result = subprocess.run(["termux-speech-to-text"], capture_output=True, text=True)
    comando = result.stdout.strip()
    
    if not comando:
        falar("Não entendi. Tente novamente.")
    return comando

def falar(texto: str):
    """Sintetiza a resposta em voz alta."""
    texto_limpo = limpar_texto_para_tts(texto)
    print(f"🗣️ Kael: {texto_limpo}")
    subprocess.run(["termux-tts-speak", texto_limpo], capture_output=True)

def main():
    falar("Estou ouvindo. Qual é a sua ordem?")
    comando = ouvir()
    
    if not comando:
        return

    falar(f"Processando: {comando}")
    
    try:
        # Envia para o cérebro do Kael
        payload = {"mensagem": comando, "stream": False}
        response = requests.post(API_URL, json=payload, timeout=30)
        
        if response.status_code == 200:
            dados = response.json()
            # Ajuste a chave 'resposta' conforme o formato real do seu api_server.py
            resposta = dados.get("resposta") or dados.get("message") or str(dados)
            falar(resposta)
        else:
            falar(f"Erro no servidor. Código: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        falar("Não consegui conectar ao servidor do Kael. Ele está ligado?")
    except Exception as e:
        falar(f"Ocorreu um erro inesperado: {str(e)}")

if __name__ == "__main__":
    main()
