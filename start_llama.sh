#!/data/data/com.termux/files/usr/bin/bash
# Supervisor: mantém llama-server rodando. Rode em uma sessão Termux DEDICADA.
MODELO="${1:-$HOME/modelos/modelo_local.gguf}"
PORTA="${2:-8080}"
CTX="${3:-8192}"
THREADS="${4:-6}"
LOG="$HOME/llama_server.log"

termux-wake-lock 2>/dev/null || true
echo "=== $(date) supervisor iniciado (CTX=$CTX THREADS=$THREADS) ===" | tee -a "$LOG"

while true; do
    echo "=== $(date) iniciando llama-server ===" | tee -a "$LOG"
    llama-server \
        -m "$MODELO" \
        --host 127.0.0.1 --port "$PORTA" \
        -c "$CTX" -np 1 -t "$THREADS" \
        --no-warmup \
        </dev/null >> "$LOG" 2>&1
    echo "=== $(date) llama-server morreu, reiniciando em 2s ===" | tee -a "$LOG"
    sleep 2
done
