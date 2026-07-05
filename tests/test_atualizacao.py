from __future__ import annotations

import json
from unittest.mock import MagicMock, patch


from atalaia.utils.atualizacao import (
    _versao_mais_nova,
    _encontrar_asset_windows,
    verificar_atualizacao,
)


# ── _versao_mais_nova ────────────────────────────────────────────────────────

def test_versao_mais_nova_maior():
    assert _versao_mais_nova("1.1.0", "1.0.0") is True


def test_versao_mais_nova_igual():
    assert _versao_mais_nova("1.0.0", "1.0.0") is False


def test_versao_mais_nova_menor():
    assert _versao_mais_nova("0.9.9", "1.0.0") is False


def test_versao_mais_nova_patch_maior():
    assert _versao_mais_nova("1.0.1", "1.0.0") is True


def test_versao_mais_nova_major_maior():
    assert _versao_mais_nova("2.0.0", "1.9.9") is True


# ── _encontrar_asset_windows ─────────────────────────────────────────────────

def test_encontrar_asset_setup():
    assets = [
        {"name": "Atalaia_Setup_1.1.0.exe", "browser_download_url": "http://x/setup.exe"},
        {"name": "source.zip", "browser_download_url": "http://x/src.zip"},
    ]
    asset = _encontrar_asset_windows(assets)
    assert asset is not None
    assert asset["name"] == "Atalaia_Setup_1.1.0.exe"


def test_encontrar_asset_fallback_qualquer_exe():
    assets = [
        {"name": "qualquer.exe", "browser_download_url": "http://x/q.exe"},
    ]
    asset = _encontrar_asset_windows(assets)
    assert asset is not None
    assert asset["name"] == "qualquer.exe"


def test_encontrar_asset_sem_exe():
    assets = [{"name": "source.tar.gz", "browser_download_url": "http://x/src.tar.gz"}]
    assert _encontrar_asset_windows(assets) is None


# ── verificar_atualizacao ─────────────────────────────────────────────────────

def test_verificar_sem_owner_repo(monkeypatch):
    monkeypatch.setattr(
        "atalaia.config_local.get_config_atualizacao",
        lambda: {"owner": "", "repo": "", "token": ""},
    )
    assert verificar_atualizacao() is None


def test_verificar_com_versao_nova(monkeypatch):
    payload = {
        "tag_name": "v1.1.0",
        "body": "Notas da versao",
        "assets": [
            {
                "name": "Atalaia_Setup_1.1.0.exe",
                "browser_download_url": "https://github.com/x/y/releases/download/v1.1.0/Atalaia_Setup_1.1.0.exe",
                "size": 10_000_000,
            }
        ],
    }

    mock_resp = MagicMock()
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)
    mock_resp.read.return_value = json.dumps(payload).encode()

    monkeypatch.setattr(
        "atalaia.config_local.get_config_atualizacao",
        lambda: {"owner": "user", "repo": "atalaia", "token": ""},
    )
    monkeypatch.setattr("atalaia.version.__version__", "1.0.0")

    import urllib.request as _urllib
    with patch.object(_urllib, "urlopen", return_value=mock_resp):
        info = verificar_atualizacao()

    assert info is not None
    assert info["versao"] == "1.1.0"
    assert "exe" in info["nome_arquivo"].lower()


def test_verificar_versao_igual(monkeypatch):
    payload = {
        "tag_name": "v1.0.0",
        "body": "",
        "assets": [{"name": "Atalaia_Setup_1.0.0.exe",
                    "browser_download_url": "http://x",
                    "size": 1}],
    }
    mock_resp = MagicMock()
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)
    mock_resp.read.return_value = json.dumps(payload).encode()

    monkeypatch.setattr(
        "atalaia.config_local.get_config_atualizacao",
        lambda: {"owner": "user", "repo": "atalaia", "token": ""},
    )
    monkeypatch.setattr("atalaia.version.__version__", "1.0.0")

    import urllib.request as _urllib
    with patch.object(_urllib, "urlopen", return_value=mock_resp):
        info = verificar_atualizacao()

    assert info is None


def test_verificar_erro_rede(monkeypatch):
    monkeypatch.setattr(
        "atalaia.config_local.get_config_atualizacao",
        lambda: {"owner": "user", "repo": "atalaia", "token": ""},
    )
    import urllib.request as _urllib
    with patch.object(_urllib, "urlopen", side_effect=OSError("timeout")):
        info = verificar_atualizacao()
    assert info is None
