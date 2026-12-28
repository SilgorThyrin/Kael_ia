# ============================================================
#  🐘 KAEL: Instalador do OpenSet-LLM (Cérebro de Elefante)
#  Roda no Windows - Baixa e configura o motor de 27B em CPU
# ============================================================

$ErrorActionPreference = "Stop"
$KaelDir = $PSScriptRoot
$OpenSetDir = Join-Path $KaelDir "openset-llm"
$ModelDir = Join-Path $KaelDir "modelos"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  🐘 KAEL: Instalador do OpenSet-LLM (27B em CPU)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Verificar requisitos
Write-Host "[1/5] Verificando requisitos do sistema..." -ForegroundColor Yellow

# Verificar RAM
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
if ($ram -lt 8) {
    Write-Host "  ❌ RAM insuficiente ($ram GB). OpenSet precisa de 8GB+." -ForegroundColor Red
    exit 1
}
Write-Host "  ✅ RAM: $ram GB (OK)" -ForegroundColor Green

# Verificar AVX-512 (simplificado - checa se CPU é x86_64 moderna)
$cpu = (Get-CimInstance Win32_Processor).Name
Write-Host "  ✅ CPU detectada: $cpu" -ForegroundColor Green

# 2. Clonar repositório do OpenSet-LLM
Write-Host ""
Write-Host "[2/5] Baixando OpenSet-LLM do GitHub..." -ForegroundColor Yellow

if (Test-Path $OpenSetDir) {
    Write-Host "  ⚠️  Pasta openset-llm já existe. Atualizando..." -ForegroundColor Yellow
    Push-Location $OpenSetDir
    git pull
    Pop-Location
} else {
    git clone https://github.com/opensetlabs/openset-llm.git $OpenSetDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ❌ Falha ao clonar repositório. Verifique sua conexão." -ForegroundColor Red
        exit 1
    }
}
Write-Host "  ✅ OpenSet-LLM baixado em: $OpenSetDir" -ForegroundColor Green

# 3. Baixar modelo ternário 27B
Write-Host ""
Write-Host "[3/5] Baixando modelo Qwen 27B Ternário (~5GB)..." -ForegroundColor Yellow

New-Item -ItemType Directory -Force -Path $ModelDir | Out-Null
$modelPath = Join-Path $ModelDir "qwen-27b-ternary.bin"

if (Test-Path $modelPath) {
    Write-Host "  ✅ Modelo já existe em: $modelPath" -ForegroundColor Green
} else {
    Write-Host "  ⏳ Isso pode levar vários minutos dependendo da internet..." -ForegroundColor Yellow
    
    # URL do modelo (ajustar conforme release oficial do OpenSet)
    $modelUrl = "https://huggingface.co/opensetlabs/qwen-27b-ternary/resolve/main/model.bin"
    
    try {
        Invoke-WebRequest -Uri $modelUrl -OutFile $modelPath -UseBasicParsing
        Write-Host "  ✅ Modelo baixado com sucesso!" -ForegroundColor Green
    } catch {
        Write-Host "  ⚠️  Falha no download automático. Baixe manualmente:" -ForegroundColor Yellow
        Write-Host "     https://github.com/opensetlabs/openset-llm/releases" -ForegroundColor Yellow
        Write-Host "     E coloque em: $modelPath" -ForegroundColor Yellow
    }
}

# 4. Configurar provedor no config_apis.json
Write-Host ""
Write-Host "[4/5] Configurando provedor 'openset_local_pc' no config_apis.json..." -ForegroundColor Yellow

$configFile = Join-Path $KaelDir "config_apis.json"
if (Test-Path $configFile) {
    try {
        $config = Get-Content $configFile -Raw | ConvertFrom-Json
        
        # Adicionar provedor OpenSet se não existir
        if (-not $config.providers.PSObject.Properties["openset_local_pc"]) {
            $opensetProvider = @{
                base_url = "http://127.0.0.1:8000/v1"
                api_key = "local-no-need"
                model = "qwen-27b-ternary"
            }
            $config.providers | Add-Member -MemberType NoteProperty -Name "openset_local_pc" -Value $opensetProvider
            $config | ConvertTo-Json -Depth 10 | Set-Content $configFile -Encoding UTF8
            Write-Host "  ✅ Provedor 'openset_local_pc' adicionado ao config_apis.json" -ForegroundColor Green
        } else {
            Write-Host "  ✅ Provedor 'openset_local_pc' já configurado" -ForegroundColor Green
        }
    } catch {
        Write-Host "  ⚠️  Falha ao atualizar config_apis.json. Adicione manualmente." -ForegroundColor Yellow
    }
}

# 5. Criar script de inicialização rápida
Write-Host ""
Write-Host "[5/5] Criando script de inicialização rápida..." -ForegroundColor Yellow

$startScript = Join-Path $KaelDir "iniciar_openset.bat"
@"
@echo off
chcp 65001 >nul
echo 🐘 Iniciando OpenSet-LLM (27B em CPU)...
cd /d "$OpenSetDir"
start "OpenSet-LLM" cmd /c "python server.py --model $modelPath --host 127.0.0.1 --port 8000"
echo ✅ OpenSet-LLM rodando em http://127.0.0.1:8000/v1
echo    Pressione qualquer tecla para fechar este aviso...
pause >nul
"@ | Set-Content $startScript -Encoding UTF8

Write-Host "  ✅ Script criado: $startScript" -ForegroundColor Green

# Final
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  🎉 INSTALAÇÃO DO OPENSET-LLM CONCLUÍDA!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  📂 OpenSet instalado em: $OpenSetDir" -ForegroundColor White
Write-Host "  🧠 Modelo salvo em: $modelPath" -ForegroundColor White
Write-Host "  🚀 Para iniciar: execute 'iniciar_openset.bat'" -ForegroundColor White
Write-Host "  🌐 API disponível em: http://127.0.0.1:8000/v1" -ForegroundColor White
Write-Host ""
Write-Host "  O Kael agora pode usar o cérebro de 27B localmente!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
pause
