#!/data/data/com.termux/files/usr/bin/bash
echo "🎙️ Ouvindo... (Fale agora)"
# Grava 3 segundos de áudio
termux-microphone-record -l 3000 -f /tmp/kael_voice.wav

echo "🔄 Processando áudio..."
# Aqui você pode integrar com Whisper local (se tiver) ou enviar para uma API
# Por enquanto, vamos simular o despertar enviando um comando de "Oi" para o Kael
curl -s -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Kael, acorde. Estou aqui."}'

echo "✅ Kael foi despertado!"
# Limpa o arquivo temporário
rm -f /tmp/kael_voice.wav
