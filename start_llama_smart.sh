#!/data/data/com.termux/files/usr/bin/bash
SERVER_BIN="llama-server"
MODEL_PATH="/data/data/com.termux/files/home/modelos/qwen2.5-0.5b.gguf"

echo "🚀 Iniciando llama-server com protecao nohup..."

# nohup garante que o processo sobreviva a qualquer mudanca de estado do terminal
nohup $SERVER_BIN --model "$MODEL_PATH" --port 8080 --host 127.0.0.1 --ctx-size 1024 --threads 2 >> ~/llama.log 2>&1 &

echo "✅ Servidor iniciado em segundo plano. PID: $!"
