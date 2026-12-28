@echo off
chcp 65001 >nul
title Kael IA - Windows PC
echo ============================================================
echo  ?? INICIANDO KAEL IA NO WINDOWS (PC MASTER RACE) ??
echo ============================================================
echo.

echo [1/3] Ativando ambiente virtual Python...
call venv\Scripts\activate.bat

echo [2/3] Iniciando Motor de IA Local (Qwen3 4B na GTX 1060)...
start /B "" "C:\PortableAI\llama_extracted\llama-server.exe" -m "C:\PortableAI\modelos\Qwen3-4B-Instruct-2507-Q4_K_M.gguf" -c 6144 --port 8080 -ngl 99 -t 8 --host 127.0.0.1

echo [3/3] Aguardando 15 segundos para o modelo carregar na VRAM...
timeout /t 8 /nobreak >nul

echo ? Motor pronto! Iniciando API do Kael...
echo.
echo ?? Dica: Abra http://localhost:8000 no seu navegador para a UI.
echo ?? Dica: Pressione Ctrl+C neste terminal para parar o Kael.
echo ============================================================
echo.

set PYTHONIOENCODING=utf-8
python api_server.py

pause
