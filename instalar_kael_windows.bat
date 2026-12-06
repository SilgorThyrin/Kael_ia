@echo off
chcp 65001 >nul
echo ============================================================
echo  🤖 KAEL: Instalador Inteligente para Windows
echo ============================================================
echo.
echo [1/3] Verificando instalacao do Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] Python nao foi encontrado no seu sistema!
    echo.
    echo Por favor, baixe e instale o Python 3.10+ em: https://www.python.org/downloads/
    echo IMPORTANTE: Marque a caixa "Add Python to PATH" durante a instalacao.
    echo.
    pause
    exit /b
)
echo [OK] Python detectado com sucesso.
echo.
echo [2/3] Verificando dependencias basicas...
pip install -r requirements.txt --quiet
echo [OK] Dependencias Python verificadas.
echo.
echo [3/3] Iniciando o Instalador Inteligente do Kael...
echo (O sistema detectara sua GPU NVIDIA, CPU AVX-512 e RAM para escolher o melhor modelo)
echo.
python scripts\installador_inteligente_kael.py
echo.
echo ============================================================
echo  🎉 INSTALACAO DO KAEL NO WINDOWS CONCLUIDA!
echo  🚀 Para iniciar, execute: python kael_app.py start
echo  🐘 Se instalou o OpenSet, execute: iniciar_openset.bat
echo ============================================================
echo.
pause
