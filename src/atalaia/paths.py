"""
Utilitário de caminhos compatível com execução normal e empacotada (PyInstaller).
Use sempre estas funções em vez de Path(__file__) ou caminhos hardcoded.
"""
from __future__ import annotations

import sys
from pathlib import Path


def _base_dir() -> Path:
    """Retorna a pasta raiz do executável ou do projeto em dev."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    # Desenvolvimento: src/atalaia/paths.py → src/atalaia → src → raiz
    return Path(__file__).parent.parent.parent


def get_assets_dir() -> Path:
    """Pasta de assets (logo, ícone etc.)."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "atalaia" / "assets"  # type: ignore[attr-defined]
    return Path(__file__).parent / "assets"


def get_tools_dir() -> Path:
    """Pasta tools/ com mysqldump.exe."""
    return _base_dir() / "tools"


def get_config_dir() -> Path:
    """Pasta onde o config.ini é salvo (sempre local, nunca dentro do _MEIPASS)."""
    return _base_dir()


def get_templates_dir(modulo: str) -> Path:
    """
    Pasta de templates de um módulo (servicos, contratos etc.).
    Em dev: src/atalaia/modules/<modulo>/templates/
    Empacotado: _MEIPASS/atalaia/modules/<modulo>/templates/
    """
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "atalaia" / "modules" / modulo / "templates"  # type: ignore[attr-defined]
    return Path(__file__).parent / "modules" / modulo / "templates"
