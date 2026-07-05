# build_servidor.ps1 — Gera o executável do servidor Atalaia (com mysqldump)
Set-Location $PSScriptRoot\..
$env:PYTHONPATH = "src"

Write-Host "=== Build Atalaia — Servidor ===" -ForegroundColor Cyan

Write-Host "Limpando build anterior..."
Remove-Item -Recurse -Force dist\Atalaia  -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force build\Atalaia -ErrorAction SilentlyContinue

Write-Host "Copiando mysqldump.exe..."
$candidatos = @(
    "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe",
    "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqldump.exe",
    "C:\Program Files\MySQL\MySQL Server 9.0\bin\mysqldump.exe"
)
$mysqldump_encontrado = $false
foreach ($c in $candidatos) {
    if (Test-Path $c) {
        Copy-Item $c tools\mysqldump.exe -Force
        Write-Host "mysqldump.exe copiado de: $c" -ForegroundColor Green
        $mysqldump_encontrado = $true
        break
    }
}
if (-not $mysqldump_encontrado) {
    Write-Warning "mysqldump.exe nao encontrado. Procure com:"
    Write-Warning "  Get-ChildItem 'C:\Program Files\MySQL' -Recurse -Filter mysqldump.exe"
    Write-Warning "Copie manualmente para tools\mysqldump.exe antes de distribuir."
}

Write-Host "Gerando executavel..."
.venv\Scripts\pyinstaller.exe atalaia_servidor.spec --noconfirm

if ($LASTEXITCODE -eq 0) {
    Write-Host "Pronto! Executavel em: dist\Atalaia\Atalaia.exe" -ForegroundColor Green
} else {
    Write-Host "ERRO no build. Verifique a saida acima." -ForegroundColor Red
    exit 1
}
