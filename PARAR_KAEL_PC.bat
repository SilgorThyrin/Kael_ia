@echo off
echo Parando o Kael IA...
taskkill /F /IM llama-server.exe 2>nul
taskkill /F /IM python.exe 2>nul
echo ? Kael parado com sucesso.
timeout /t 3 >nul
