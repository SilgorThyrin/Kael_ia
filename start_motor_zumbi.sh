#!/bin/bash
termux-wake-lock
echo "🛡️ Iniciando protocolo de auto-restart do Motor Kael..."
while true; do
    echo "🔄 Iniciando llama-server..."
    llama-server --model /data/data/com.termux/files/home/modelos/modelo_local.gguf --port 8080 --host 127.0.0.1 --ctx-size 2048 --threads 4
    echo "⚠️ O servidor caiu. Reiniciando em 1 segundo..."
    sleep 1
done
