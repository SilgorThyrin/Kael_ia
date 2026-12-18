@echo off
echo ?? Iniciando Kael IA no Windows...
echo.

:: Iniciar llama-server com GPU
start /B C:\PortableAI\llama_extracted\llama-server.exe -m C:\PortableAI\modelos\Qwen3-8B-Q4_K_M.gguf -c 4096 --port 8080 -ngl 35 -t 8 --host 0.0.0.0
echo ? llama-server iniciado (porta 8080, GPU mode)

:: Aguardar llama-server
timeout /t 5 /nobreak >nul

:: Iniciar API Flask
cd /d C:\PortableAI\Kael_ia
call venv\Scripts\activate.bat
set KAEL_CONFIG=config\config_windows.json
python api_server.py

pause
