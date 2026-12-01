#!/bin/bash
# Script auxiliar para capturar saída do llama-cli via pseudo-terminal

MODEL_PATH="$1"
PROMPT="$2"
MAX_TOKENS="$3"
TEMP="$4"
OUTPUT_FILE="$5"

# Usa 'script' para criar um PTY real e capturar tudo
script -q -e -c "echo '/exit' | timeout 5 llama-cli --model '$MODEL_PATH' --prompt '$PROMPT' --n-predict $MAX_TOKENS --temp $TEMP --threads 2" "$OUTPUT_FILE" > /dev/null 2>&1

# Aguarda o processo terminar
wait
