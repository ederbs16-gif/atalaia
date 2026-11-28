param(
    [switch]$SkipPyInstaller = $false
)

$ErrorActionPreference = "Continue"
$ROOT = Split-Path $PSScriptRoot -Parent

function Log([string]$msg) { Write-Host ">> $msg" -ForegroundColor Cyan }
function Ok([string]$msg)  { Write-Host "[OK] $msg" -ForegroundColor Green }
function Err([string]$msg) { Write-Host "[ERRO] $msg" -ForegroundColor Red; exit 1 }

Set-Location $ROOT
Log "Diretorio raiz: $ROOT"

Log "Verificando dependencias..."

$python = "$ROOT\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Err "Virtualenv nao encontrado em .venv\Scripts\python.exe" }

$piTest = & $python -c "import PyInstaller; print(PyInstaller.__version__)" 2>$null
if (-not $piTest) {
    Log "Instalando PyInstaller..."
    & $python -m pip install pyinstaller --quiet 2>$null
    $piTest = & $python -c "import PyInstaller; print(PyInstaller.__version__)" 2>$null
}
Ok "PyInstaller $piTest"

$innoPath = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    "C:\Program Files (x86)\Inno Setup 7\ISCC.exe",
    "C:\Program Files\Inno Setup 7\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $innoPath) {
    Err "Inno Setup 6 nao encontrado. Instale em: https://jrsoftware.org/isinfo.php"
}
Ok "Inno Setup: $innoPath"

& $python -m pip install openpyxl --quiet 2>$null

if (-not $SkipPyInstaller) {
    Log "Limpando build anterior..."
    Remove-Item "$ROOT\dist\atalaia"       -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item "$ROOT\dist\atalaia_setup" -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item "$ROOT\build"              -Recurse -Force -ErrorAction SilentlyContinue

    Log "Build PyInstaller: atalaia.exe..."
    $env:PYTHONPATH = "$ROOT\src"
    & $python -m PyInstaller "$ROOT\atalaia.spec" --noconfirm
    if ($LASTEXITCODE -ne 0) { Err "PyInstaller falhou para atalaia.exe" }
    Ok "atalaia.exe gerado"

    Log "Build PyInstaller: atalaia_setup.exe..."
    & $python -m PyInstaller "$ROOT\installer\atalaia_setup.spec" --noconfirm
    if ($LASTEXITCODE -ne 0) { Err "PyInstaller falhou para atalaia_setup.exe" }
    Ok "atalaia_setup.exe gerado"
} else {
    Log "SkipPyInstaller ativo: usando dist/ existente."
}

if (-not (Test-Path "$ROOT\dist\atalaia\atalaia.exe")) {
    Err "dist/atalaia/atalaia.exe nao encontrado. Execute sem -SkipPyInstaller."
}
if (-not (Test-Path "$ROOT\dist\atalaia_setup\atalaia_setup.exe")) {
    Err "dist/atalaia_setup/atalaia_setup.exe nao encontrado."
}

Log "Build Inno Setup: gerando instalador final..."
New-Item -ItemType Directory -Force -Path "$ROOT\dist\installer" | Out-Null

& $innoPath "$ROOT\installer\setup.iss"
if ($LASTEXITCODE -ne 0) { Err "Inno Setup falhou." }

$installerFile = Get-ChildItem "$ROOT\dist\installer\*.exe" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if ($installerFile) {
    Ok "Instalador gerado: $($installerFile.FullName)"
    Ok "Tamanho: $([math]::Round($installerFile.Length / 1MB, 1)) MB"
} else {
    Err "Instalador nao encontrado em dist/installer/"
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Yellow
Write-Host " Instalador pronto para distribuicao:" -ForegroundColor Yellow
Write-Host " $($installerFile.FullName)" -ForegroundColor White
Write-Host "============================================" -ForegroundColor Yellow
