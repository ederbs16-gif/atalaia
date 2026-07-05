# build_cliente.ps1 — Gera o executável do cliente Atalaia (sem mysqldump)
Set-Location $PSScriptRoot\..
$env:PYTHONPATH = "src"

Write-Host "=== Build Atalaia — Cliente ===" -ForegroundColor Cyan

Write-Host "Limpando build anterior..."
Remove-Item -Recurse -Force dist\Atalaia  -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force build\Atalaia -ErrorAction SilentlyContinue

Write-Host "Gerando executavel..."
.venv\Scripts\pyinstaller.exe atalaia_cliente.spec --noconfirm

if ($LASTEXITCODE -eq 0) {
    Write-Host "Pronto! Executavel em: dist\Atalaia\Atalaia.exe" -ForegroundColor Green
} else {
    Write-Host "ERRO no build. Verifique a saida acima." -ForegroundColor Red
    exit 1
}
