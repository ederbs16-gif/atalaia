# PROMPT — PyInstaller: Empacotamento do Sistema Atalaia

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório.

Leia antes de qualquer coisa:
- `src/atalaia/main.py`
- `src/atalaia/config_local.py`
- `requirements.txt`
- Estrutura completa de `src/atalaia/` (listar todos os subdiretórios e arquivos)

**DIAGNÓSTICO OBRIGATÓRIO ANTES DE QUALQUER AÇÃO:**
1. Verificar se existe `version.py` ou `__version__` em qualquer arquivo do projeto
2. Verificar se existe `atalaia.spec` ou qualquer arquivo `.spec` do PyInstaller
3. Verificar se existe pasta `tools/` com `mysqldump.exe`
4. Verificar se existe pasta `src/atalaia/assets/`
5. Documentar o que foi encontrado antes de criar qualquer arquivo novo

---

## PARTE 1 — Versionamento

Se `src/atalaia/version.py` não existir, criar:

```python
# src/atalaia/version.py
__version__ = "1.0.0"
APP_NAME = "Atalaia"
APP_DESC = "Sistema de Gestão — Cyber e Papelaria"
```

Importar em `main.py` para exibir na splash screen e no título da janela:

```python
from atalaia.version import __version__, APP_NAME
```

Se já existir alguma forma de versionamento, adaptar em vez de criar duplicata.

---

## PARTE 2 — Estrutura de diretórios para empacotamento

Criar (se não existirem):

```
C:\atalaia\
├── tools\
│   └── mysqldump.exe        ← copiar do MySQL instalado (C:\Program Files\MySQL\...)
├── src\
│   └── atalaia\
│       └── assets\
│           ├── logo.png     ← logo do sistema (placeholder se não existir)
│           └── icon.ico     ← ícone do executável Windows
├── installer\
│   ├── setup_servidor.iss   ← script Inno Setup para instalador servidor
│   └── setup_cliente.iss    ← script Inno Setup para instalador cliente
└── build_scripts\
    ├── build_servidor.ps1   ← script PowerShell para gerar o executável servidor
    └── build_cliente.ps1    ← script PowerShell para gerar o executável cliente
```

Para o `icon.ico` placeholder, gerar via Pillow se não existir:

```python
# Em um script separado: gerar_icon.py
from PIL import Image, ImageDraw, ImageFont
img = Image.new("RGBA", (256, 256), (26, 26, 46, 255))
draw = ImageDraw.Draw(img)
draw.ellipse([20, 20, 236, 236], fill=(255, 102, 0))
draw.text((80, 90), "A", fill="white", font=ImageFont.truetype("arial.ttf", 120))
img.save("src/atalaia/assets/icon.ico", format="ICO",
         sizes=[(256,256),(128,128),(64,64),(32,32),(16,16)])
```

---

## PARTE 3 — Arquivo de spec do PyInstaller

Criar `atalaia_servidor.spec`:

```python
# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Coletar todos os dados necessários
datas = [
    ("src/atalaia/assets/*", "atalaia/assets"),
    ("src/atalaia/modules/contratos/templates/*", "atalaia/modules/contratos/templates"),
    ("src/atalaia/modules/servicos/templates/*", "atalaia/modules/servicos/templates"),
    ("tools/mysqldump.exe", "tools"),
]

# Adicionar outros assets se existirem (verificar paths reais antes)
# datas += collect_data_files("escpos")  # se necessário

hiddenimports = [
    "atalaia",
    "atalaia.main",
    "atalaia.database",
    "PySide6.QtCore",
    "PySide6.QtWidgets",
    "PySide6.QtGui",
    "PySide6.QtPrintSupport",
    "sqlalchemy.dialects.mysql",
    "mysql.connector",
    "bcrypt",
    "qrcode",
    "escpos",
    "escpos.printer",
    "docxtpl",
    "docx",
    "docx2pdf",
    "pythoncom",
    "win32com",
    "win32com.client",
    "keyring",
    "keyring.backends.Windows",
    "PIL",
    "PIL.Image",
    "requests",
]
hiddenimports += collect_submodules("atalaia")
hiddenimports += collect_submodules("escpos")

a = Analysis(
    ["src/atalaia/main.py"],
    pathex=["src"],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib.tests", "numpy.tests"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Atalaia",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # sem janela de terminal
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="src/atalaia/assets/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Atalaia",
)
```

Criar `atalaia_cliente.spec` idêntico mas sem `tools/mysqldump.exe` nos datas
(cliente não precisa de mysqldump).

---

## PARTE 4 — Scripts de build PowerShell

Criar `build_scripts/build_servidor.ps1`:

```powershell
# build_servidor.ps1 — Gera o executável do servidor Atalaia
Set-Location $PSScriptRoot\..
$env:PYTHONPATH = "src"

Write-Host "Limpando build anterior..."
Remove-Item -Recurse -Force dist\Atalaia -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force build\Atalaia -ErrorAction SilentlyContinue

Write-Host "Copiando mysqldump.exe..."
$mysqldump = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe"
if (Test-Path $mysqldump) {
    Copy-Item $mysqldump tools\mysqldump.exe -Force
} else {
    Write-Warning "mysqldump.exe não encontrado em $mysqldump"
    Write-Warning "Procure em: Get-ChildItem 'C:\Program Files\MySQL' -Recurse -Filter mysqldump.exe"
}

Write-Host "Gerando executável..."
.venv\Scripts\pyinstaller.exe atalaia_servidor.spec --noconfirm

Write-Host "Pronto. Executável em: dist\Atalaia\Atalaia.exe"
```

Criar `build_scripts/build_cliente.ps1` equivalente sem a parte do mysqldump.

---

## PARTE 5 — Resolver caminhos relativos no código empacotado

Quando empacotado com PyInstaller, `__file__` e caminhos relativos se comportam
diferente. Criar utilitário centralizado em `src/atalaia/paths.py`:

```python
"""
Utilitário de caminhos compatível com execução normal e empacotada (PyInstaller).
Use sempre estas funções em vez de Path(__file__) ou caminhos hardcoded.
"""
import sys
from pathlib import Path


def _base_dir() -> Path:
    """Retorna a pasta raiz do executável ou do projeto em dev."""
    if getattr(sys, "frozen", False):
        # Empacotado: sys.executable aponta para Atalaia.exe
        return Path(sys.executable).parent
    # Desenvolvimento: pasta raiz do projeto
    return Path(__file__).parent.parent.parent


def get_assets_dir() -> Path:
    """Pasta de assets (logo, ícone etc.)."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "atalaia" / "assets"
    return Path(__file__).parent / "assets"


def get_tools_dir() -> Path:
    """Pasta tools/ com mysqldump.exe."""
    return _base_dir() / "tools"


def get_config_dir() -> Path:
    """Pasta onde o config.ini é salvo (sempre local, nunca no _MEIPASS)."""
    return _base_dir()


def get_templates_dir(modulo: str) -> Path:
    """
    Pasta de templates de um módulo.
    modulo: 'servicos', 'contratos' etc.
    """
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "atalaia" / "modules" / modulo / "templates"
    return Path(__file__).parent / "modules" / modulo / "templates"
```

Atualizar `config_local.py` para usar `get_config_dir()` de `paths.py`
em vez de caminhos relativos ao `__file__`.

Verificar em todos os módulos que usam `Path(__file__)` para acessar assets
ou templates e substituir pelas funções de `paths.py`. Fazer busca global por:
- `Path(__file__)`
- `os.path.dirname(__file__)`
- Caminhos hardcoded como `C:\atalaia\`

---

## PARTE 6 — Testar o build

Após gerar o spec e os scripts:

```powershell
# Instalar PyInstaller se não estiver instalado
pip install pyinstaller

# Rodar o build
.\build_scripts\build_servidor.ps1
```

Verificar:
1. `dist\Atalaia\Atalaia.exe` existe
2. Executar `dist\Atalaia\Atalaia.exe` e confirmar que abre normalmente
3. Verificar que `config.ini` é criado na pasta `dist\Atalaia\` (não dentro do exe)
4. Verificar que `pdv_rascunho.json` seria criado na pasta correta

---

## Critérios de aceite
- [ ] `src/atalaia/version.py` existe com `__version__ = "1.0.0"`
- [ ] `src/atalaia/paths.py` centraliza todos os caminhos
- [ ] `atalaia_servidor.spec` e `atalaia_cliente.spec` criados
- [ ] `build_scripts/build_servidor.ps1` executável sem erros
- [ ] `dist/Atalaia/Atalaia.exe` gerado com sucesso
- [ ] Sistema abre corretamente a partir do executável gerado
- [ ] `config.ini` salvo na pasta do executável, não dentro do bundle
- [ ] Templates de contratos e serviços acessíveis no executável
- [ ] Zero regressões nos testes existentes

## Restrições
- Nunca usar `Path(__file__)` para acessar assets em produção: sempre `paths.py`
- `config.ini` e `pdv_rascunho.json` NUNCA dentro do `_MEIPASS` (read-only)
- `mysqldump.exe` incluído apenas no pacote servidor
- Manter padrões do CLAUDE.md
