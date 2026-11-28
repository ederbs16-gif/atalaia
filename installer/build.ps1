<#
.SYNOPSIS
    Gera o instalador completo do Atalaia.

.DESCRIPTION
    1. Executa PyInstaller para gerar atalaia.exe e atalaia_setup.exe
    2. Executa o Inno Setup para empacotar tudo em Atalaia_Instalador_vX.X.X.exe

.PARAMETER SkipPyInstaller
    Pular o build do PyInstaller (usar dist/ já existente).

.EXAMPLE
    cd C:\atalaia
    .venv\Scripts\python.exe installer\build.ps1
    — ou —
    powershell -ExecutionPolicy Bypass -File installer\build.ps1
#>
param(
    [switch]$SkipPyInstaller = $false
)

$ErrorActionPreference = "Stop"
$ROOT = Split-Path $PSScriptRoot -Parent

function Log([string]$msg) { Write-Host ">> $msg" -ForegroundColor Cyan }
function Ok([string]$msg)  { Write-Host "[OK] $msg" -ForegroundColor Green }
function Err([string]$msg) { Write-Host "[ERRO] $msg" -ForegroundColor Red; exit 1 }

Set-Location $ROOT
Log "Diretório raiz: $ROOT"

# ── Verificar dependências ────────────────────────────────────────────────────
Log "Verificando dependências..."

$python = "$ROOT\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Err "Virtualenv não encontrado em .venv\Scripts\python.exe" }

# PyInstaller
$piTest = & $python -c "import PyInstaller; print(PyInstaller.__version__)" 2>&1
if ($LASTEXITCODE -ne 0) {
    Log "Instalando PyInstaller..."
    & $python -m pip install pyinstaller --quiet
}
Ok "PyInstaller: $piTest"

# Inno Setup
$innoPath = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $innoPath) {
    Err ("Inno Setup 6 não encontrado. Instale em: https://jrsoftware.org/isinfo.php`n" +
         "Depois rode este script novamente.")
}
Ok "Inno Setup: $innoPath"

# ── Garantir que openpyxl está no venv ───────────────────────────────────────
& $python -m pip install openpyxl --quiet

# ── Build PyInstaller ─────────────────────────────────────────────────────────
if (-not $SkipPyInstaller) {
    Log "Limpando build anterior..."
    Remove-Item "$ROOT\dist\atalaia"       -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item "$ROOT\dist\atalaia_setup" -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item "$ROOT\build"              -Recurse -Force -ErrorAction SilentlyContinue

    # Aplicação principal
    Log "Build PyInstaller — atalaia.exe..."
    $env:PYTHONPATH = "$ROOT\src"
    & $python -m PyInstaller "$ROOT\atalaia.spec" --noconfirm
    if ($LASTEXITCODE -ne 0) { Err "PyInstaller falhou para atalaia.exe" }
    Ok "atalaia.exe gerado em dist\atalaia\"

    # Setup utility
    Log "Build PyInstaller — atalaia_setup.exe..."
    & $python -m PyInstaller "$ROOT\installer\atalaia_setup.spec" --noconfirm
    if ($LASTEXITCODE -ne 0) { Err "PyInstaller falhou para atalaia_setup.exe" }
    Ok "atalaia_setup.exe gerado em dist\atalaia_setup\"
} else {
    Log "SkipPyInstaller ativo — usando dist/ existente."
}

# Verificar que os exes existem
if (-not (Test-Path "$ROOT\dist\atalaia\atalaia.exe")) {
    Err "dist\atalaia\atalaia.exe não encontrado. Execute sem -SkipPyInstaller."
}
if (-not (Test-Path "$ROOT\dist\atalaia_setup\atalaia_setup.exe")) {
    Err "dist\atalaia_setup\atalaia_setup.exe não encontrado."
}

# ── Build Inno Setup ──────────────────────────────────────────────────────────
Log "Build Inno Setup — gerando instalador final..."
New-Item -ItemType Directory -Force -Path "$ROOT\dist\installer" | Out-Null

& $innoPath "$ROOT\installer\setup.iss"
if ($LASTEXITCODE -ne 0) { Err "Inno Setup falhou." }

$installerFile = Get-ChildItem "$ROOT\dist\installer\*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($installerFile) {
    Ok "Instalador gerado: $($installerFile.FullName)"
    Ok "Tamanho: $([math]::Round($installerFile.Length / 1MB, 1)) MB"
} else {
    Err "Instalador não encontrado em dist\installer\"
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Yellow
Write-Host " Instalador pronto para distribuição:" -ForegroundColor Yellow
Write-Host " $($installerFile.FullName)" -ForegroundColor White
Write-Host "============================================" -ForegroundColor Yellow
