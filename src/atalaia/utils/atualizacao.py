from __future__ import annotations

import json
import sys
import subprocess
import tempfile
from pathlib import Path


def _url_latest(owner: str, repo: str) -> str:
    return f"https://api.github.com/repos/{owner}/{repo}/releases/latest"


def verificar_atualizacao() -> dict | None:
    """
    Consulta a API do GitHub e retorna informações sobre nova versão,
    ou None se já estiver na versão mais recente ou ocorrer erro.
    """
    import urllib.request
    from atalaia.version import __version__
    from atalaia.config_local import get_config_atualizacao

    cfg = get_config_atualizacao()
    owner = cfg.get("owner", "").strip()
    repo = cfg.get("repo", "").strip()
    token = cfg.get("token", "").strip()

    if not owner or not repo:
        return None

    try:
        url = _url_latest(owner, repo)
        req = urllib.request.Request(url)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("User-Agent", f"Atalaia/{__version__}")
        if token:
            req.add_header("Authorization", f"Bearer {token}")

        with urllib.request.urlopen(req, timeout=10) as resp:
            dados = json.loads(resp.read())

        versao_remota = dados.get("tag_name", "").lstrip("v")
        if not versao_remota:
            return None

        if not _versao_mais_nova(versao_remota, __version__):
            return None

        assets = dados.get("assets", [])
        asset = _encontrar_asset_windows(assets)
        if not asset:
            return None

        return {
            "versao": versao_remota,
            "url_download": asset["browser_download_url"],
            "nome_arquivo": asset["name"],
            "tamanho_bytes": asset.get("size", 0),
            "notas": dados.get("body", ""),
        }

    except Exception:
        return None


def _versao_mais_nova(remota: str, local: str) -> bool:
    """Compara versões semânticas X.Y.Z sem dependência externa."""
    def parse(v: str) -> tuple:
        try:
            return tuple(int(x) for x in v.split(".")[:3])
        except ValueError:
            return (0, 0, 0)
    return parse(remota) > parse(local)


def _encontrar_asset_windows(assets: list) -> dict | None:
    """Localiza o instalador Windows na lista de assets do release."""
    for asset in assets:
        nome = asset.get("name", "").lower()
        if nome.endswith(".exe") and ("setup" in nome or "cliente" in nome or "atalaia" in nome):
            return asset
    for asset in assets:
        if asset.get("name", "").lower().endswith(".exe"):
            return asset
    return None


def baixar_e_instalar(info: dict, callback_progresso=None) -> None:
    """
    Baixa o instalador em %TEMP%, fecha o sistema e executa o instalador.
    callback_progresso(bytes_baixados, total_bytes): chamado durante download.

    ATENÇÃO: esta função encerra o processo atual via sys.exit().
    Chamar apenas após confirmação do usuário.
    """
    import urllib.request

    url = info["url_download"]
    nome = info["nome_arquivo"]
    token = ""
    try:
        from atalaia.config_local import get_config_atualizacao
        token = get_config_atualizacao().get("token", "")
    except Exception:
        pass

    caminho_temp = Path(tempfile.gettempdir()) / nome

    req = urllib.request.Request(url)
    req.add_header("User-Agent", "Atalaia-Updater")
    if token:
        req.add_header("Authorization", f"Bearer {token}")

    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length", 0))
        baixado = 0
        with open(caminho_temp, "wb") as f:
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                f.write(chunk)
                baixado += len(chunk)
                if callback_progresso:
                    callback_progresso(baixado, total)

    subprocess.Popen([str(caminho_temp)], shell=True)
    sys.exit(0)
