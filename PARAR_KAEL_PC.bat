@echo off
echo ?? Parando o Kael IA...
taskkill /F /IM llama-server.exe 2>nul
taskkill /F /IM python.exe 2>nul
echo ? Processos encerrados.
timeout /t 2 >nul
