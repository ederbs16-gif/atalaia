<#
.SYNOPSIS
    Instala e configura o MySQL 8.0 para uso com o Atalaia (modo servidor).

.DESCRIPTION
    - Verifica se MySQL ja esta instalado (servico AtalaiaMySql ou MySQL80).
    - Se nao estiver, baixa o ZIP do MySQL 8.0 e extrai em C:\AtalaiaMySql.
    - Inicializa o datadir, instala como servico Windows, inicia o servico.
    - Cria o banco 'atalaia' e o usuario 'atalaia_app' com a senha fornecida.
    - Configura acesso remoto para clientes da rede local.

.PARAMETER SenhaRoot
    Senha que sera definida para o usuario root do MySQL.

.PARAMETER SenhaApp
    Senha do usuario atalaia_app (usada pelo sistema).

.PARAMETER NomeBanco
    Nome do banco de dados (padrao: atalaia).
#>
param(
    [Parameter(Mandatory=$true)]  [string]$SenhaRoot,
    [Parameter(Mandatory=$true)]  [string]$SenhaApp,
    [Parameter(Mandatory=$false)] [string]$NomeBanco = "atalaia"
)

$ErrorActionPreference = "Stop"
$MYSQL_DIR  = "C:\AtalaiaMySql"
$MYSQL_BIN  = "$MYSQL_DIR\bin"
$MYSQL_DATA = "$MYSQL_DIR\data"
$MYSQL_ZIP  = "$env:TEMP\mysql80.zip"
$SERVICE    = "AtalaiaMySql"
$MYSQL_URL   = "https://dev.mysql.com/get/Downloads/MySQL-8.0/mysql-8.0.40-winx64.zip"
# Se o ZIP estiver pré-baixado no diretório do script, usa ele (instalação offline)
$MYSQL_LOCAL = Join-Path $PSScriptRoot "..\..\mysql-8.0.40-winx64.zip"

function Log([string]$msg) { Write-Host "[Atalaia] $msg" }

# ── 1. Verificar se MySQL ja esta instalado ──────────────────────────────────
$servicoExiste = Get-Service -Name $SERVICE -ErrorAction SilentlyContinue
if (-not $servicoExiste) {
    $servicoExiste = Get-Service -Name "MySQL80" -ErrorAction SilentlyContinue
}

if ($servicoExiste) {
    Log "MySQL ja esta instalado (servico: $($servicoExiste.Name)). Pulando instalacao."
    $MYSQL_BIN = (Split-Path (Get-Command mysqld.exe -ErrorAction SilentlyContinue).Source -Parent)
    if (-not $MYSQL_BIN) { $MYSQL_BIN = "$MYSQL_DIR\bin" }
} else {
    # ── 2. Baixar MySQL ZIP ──────────────────────────────────────────────────
    if (-not (Test-Path $MYSQL_DIR)) {
        # Verificar se existe ZIP local (modo offline)
        $zipFonte = Resolve-Path $MYSQL_LOCAL -ErrorAction SilentlyContinue
        if ($zipFonte) {
            Log "Usando MySQL ZIP local: $zipFonte"
            $MYSQL_ZIP = $zipFonte.Path
        } else {
            Log "Baixando MySQL 8.0 (pode levar alguns minutos)..."
            try {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                Invoke-WebRequest -Uri $MYSQL_URL -OutFile $MYSQL_ZIP -UseBasicParsing
            } catch {
                Log "ERRO: Falha ao baixar MySQL. Verifique a conexao com a internet."
                Log "URL: $MYSQL_URL"
                Log "Alternativa: baixe o arquivo manualmente e coloque em $MYSQL_LOCAL"
                exit 1
            }
        }

        Log "Extraindo MySQL..."
        Expand-Archive -Path $MYSQL_ZIP -DestinationPath "$env:TEMP\mysql_extract" -Force
        $subdir = Get-ChildItem "$env:TEMP\mysql_extract" -Directory | Select-Object -First 1
        Move-Item $subdir.FullName $MYSQL_DIR
        Remove-Item $MYSQL_ZIP -ErrorAction SilentlyContinue
        Remove-Item "$env:TEMP\mysql_extract" -Recurse -ErrorAction SilentlyContinue
        Log "MySQL extraido em $MYSQL_DIR"
    }

    # ── 3. Criar my.ini ──────────────────────────────────────────────────────
    $myIni = @"
[mysqld]
basedir=$($MYSQL_DIR -replace '\\','/')
datadir=$($MYSQL_DATA -replace '\\','/')
port=3306
default-authentication-plugin=mysql_native_password
character-set-server=utf8mb4
collation-server=utf8mb4_unicode_ci
bind-address=0.0.0.0
max_connections=50
innodb_buffer_pool_size=128M

[client]
default-character-set=utf8mb4
"@
    $myIni | Out-File -FilePath "$MYSQL_DIR\my.ini" -Encoding ascii

    # ── 4. Inicializar datadir ───────────────────────────────────────────────
    Log "Inicializando banco de dados MySQL..."
    & "$MYSQL_BIN\mysqld.exe" --defaults-file="$MYSQL_DIR\my.ini" --initialize-insecure --user=root 2>&1
    if ($LASTEXITCODE -ne 0) {
        Log "ERRO: Falha ao inicializar MySQL."
        exit 1
    }

    # ── 5. Instalar servico Windows ──────────────────────────────────────────
    Log "Instalando servico Windows '$SERVICE'..."
    & "$MYSQL_BIN\mysqld.exe" --install $SERVICE --defaults-file="$MYSQL_DIR\my.ini" 2>&1

    # ── 6. Iniciar servico ───────────────────────────────────────────────────
    Log "Iniciando servico MySQL..."
    Start-Service $SERVICE
    Start-Sleep -Seconds 5

    # Verificar se subiu
    $status = (Get-Service $SERVICE).Status
    if ($status -ne "Running") {
        Log "ERRO: Servico MySQL nao iniciou. Status: $status"
        exit 1
    }
    Log "MySQL em execucao."
}

# ── 7. Criar banco, usuario e permissoes ─────────────────────────────────────
Log "Configurando banco de dados e usuario..."

$sql = @"
ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY '$SenhaRoot';
CREATE DATABASE IF NOT EXISTS ``$NomeBanco`` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'atalaia_app'@'localhost' IDENTIFIED WITH mysql_native_password BY '$SenhaApp';
CREATE USER IF NOT EXISTS 'atalaia_app'@'%'          IDENTIFIED WITH mysql_native_password BY '$SenhaApp';
GRANT ALL PRIVILEGES ON ``$NomeBanco``.* TO 'atalaia_app'@'localhost';
GRANT ALL PRIVILEGES ON ``$NomeBanco``.* TO 'atalaia_app'@'%';
FLUSH PRIVILEGES;
"@

$sql | & "$MYSQL_BIN\mysql.exe" -u root --connect-expired-password 2>&1
if ($LASTEXITCODE -ne 0) {
    # Pode ser que root ja tenha senha (reinstalacao)
    Log "Aviso: configuracao do root falhou — tentando com senha existente."
}

# Verificar com usuario da app
$testeConexao = & "$MYSQL_BIN\mysql.exe" -u atalaia_app -p"$SenhaApp" -e "SELECT 1;" "$NomeBanco" 2>&1
if ($LASTEXITCODE -eq 0) {
    Log "Conexao com usuario atalaia_app OK."
} else {
    Log "AVISO: nao foi possivel verificar conexao. O banco pode precisar de ajuste manual."
}

# Adicionar mysql ao PATH do sistema para uso posterior
$currentPath = [Environment]::GetEnvironmentVariable("PATH", "Machine")
if ($currentPath -notlike "*$MYSQL_BIN*") {
    [Environment]::SetEnvironmentVariable("PATH", "$currentPath;$MYSQL_BIN", "Machine")
}

Log "Configuracao MySQL concluida."
Log "  Banco:   $NomeBanco"
Log "  Usuario: atalaia_app"
Log "  Host:    localhost (e acesso remoto pela rede)"
