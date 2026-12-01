#!/bin/bash
termux-wake-lock
echo "🛡️ Iniciando protocolo de auto-restart do Motor Kael..."
while true; do
    echo "🔄 Iniciando llama-server..."
    llama-server --model /data/data/com.termux/files/home/modelos/qwen2.5-0.5b.gguf --port 8080 --host 127.0.0.1 --ctx-size 1024 --threads 2
    echo "⚠️ O servidor caiu. Reiniciando em 1 segundo..."
    sleep 1
done
