@echo off
echo ?? Parando Kael IA...

:: Matar llama-server
taskkill /F /IM llama-server.exe 2>nul

:: Matar Python (api_server)
taskkill /F /FI "WINDOWTITLE eq api_server.py" 2>nul

echo ? Kael parado
pause
