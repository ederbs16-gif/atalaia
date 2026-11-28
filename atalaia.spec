# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec — Atalaia (aplicação principal)
Gera: dist/atalaia/atalaia.exe
"""

import sys
from pathlib import Path

ROOT = Path(SPECPATH)
SRC  = ROOT / "src"

block_cipher = None

a = Analysis(
    [str(SRC / "atalaia" / "main.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[
        # migrações Alembic
        (str(ROOT / "alembic"),        "alembic"),
        (str(ROOT / "alembic.ini"),    "."),
        # ferramenta de importação
        (str(ROOT / "tools"),          "tools"),
    ],
    hiddenimports=[
        # SQLAlchemy / mysql-connector
        "sqlalchemy.dialects.mysql",
        "sqlalchemy.dialects.mysql.mysqlconnector",
        "mysql.connector",
        "mysql.connector.locales.eng.client_error",
        # Alembic
        "alembic",
        "alembic.config",
        "alembic.command",
        "alembic.runtime.migration",
        "alembic.runtime.environment",
        "alembic.script",
        "alembic.script.revision",
        "alembic.operations",
        "alembic.operations.ops",
        # passlib / bcrypt
        "passlib",
        "passlib.context",
        "passlib.handlers.bcrypt",
        "bcrypt",
        # dotenv
        "dotenv",
        # openpyxl (usado pela ferramenta de migração)
        "openpyxl",
        "openpyxl.styles",
        "openpyxl.utils",
        # PySide6 — plugins Qt necessários
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PySide6.QtPrintSupport",
        "PySide6.QtSvg",
        # reportlab (relatórios PDF)
        "reportlab",
        "reportlab.pdfgen",
        "reportlab.lib",
        "reportlab.platypus",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "pandas", "scipy"],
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
    name="atalaia",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # sem janela de console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,              # adicionar atalaia.ico aqui quando disponível
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="atalaia",
)
