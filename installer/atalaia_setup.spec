# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec — atalaia_setup (utilitário de configuração pós-instalação)
Gera: dist/atalaia_setup/atalaia_setup.exe
Incluído pelo instalador Inno Setup e chamado ao final da instalação.
"""

from pathlib import Path

ROOT = Path(SPECPATH).parent
SRC  = ROOT / "src"

block_cipher = None

a = Analysis(
    [str(Path(SPECPATH) / "setup_app.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[
        (str(ROOT / "alembic"),     "alembic"),
        (str(ROOT / "alembic.ini"), "."),
        (str(ROOT / "tools"),       "tools"),
    ],
    hiddenimports=[
        # stdlib necessários para alembic/logging
        "logging.config",
        "logging.handlers",
        "configparser",
        "importlib.metadata",
        "importlib.resources",
        # sqlalchemy
        "sqlalchemy.dialects.mysql",
        "sqlalchemy.dialects.mysql.mysqlconnector",
        "mysql.connector",
        "mysql.connector.plugins",
        "mysql.connector.plugins.mysql_native_password",
        "mysql.connector.plugins.caching_sha2_password",
        "mysql.connector.locales.eng.client_error",
        "alembic",
        "alembic.config",
        "alembic.command",
        "alembic.runtime.migration",
        "alembic.runtime.environment",
        "alembic.script",
        "alembic.script.revision",
        "alembic.operations",
        "alembic.operations.ops",
        "passlib",
        "passlib.context",
        "passlib.handlers.bcrypt",
        "bcrypt",
        "dotenv",
        "openpyxl",
        "openpyxl.styles",
        "openpyxl.utils",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=["PySide6", "tkinter", "matplotlib"],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="atalaia_setup",
    debug=False,
    strip=False,
    upx=True,
    console=True,   # console visível para log durante instalação
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="atalaia_setup",
)
