@echo off
chcp 65001 >nul
title Kael IA - Windows PC (Agente Unificado)
echo ============================================================
echo  ?? INICIANDO KAEL IA NO WINDOWS (PC MASTER RACE) ??
echo ============================================================
echo.
echo [1/2] Verificando ambiente Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ? Python n?o encontrado no PATH. Instale ou adicione ao PATH.
    pause
    exit /b
)

echo [2/2] Iniciando API do Kael (Servidor Flask + Agente)...
echo ?? Dica: O motor LLM (llama-server) acordar? automaticamente quando necess?rio.
echo ?? Acesse http://localhost:8000 no navegador.
echo ============================================================
echo.

set PYTHONIOENCODING=utf-8
python api_server.py

pause
