@echo off
cd /d C:\PortableAI\Kael_ia
set PYTHONIOENCODING=utf-8

:: Iniciar o motor de IA em segundo plano
start /B "" "C:\PortableAI\llama_extracted\llama-server.exe" -m "C:\PortableAI\modelos\Qwen3-8B-Q4_K_M.gguf" -c 4096 --port 8080 -ngl 35 -t 8 --host 127.0.0.1

:: Aguardar 12 segundos para o modelo carregar na VRAM
timeout /t 12 /nobreak >nul

:: Iniciar a API do Kael usando o Python EXATO do ambiente virtual
C:\PortableAI\Kael_ia\venv\Scripts\python.exe api_server.py
