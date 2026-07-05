"""
Rascunho local do PDV — persiste itens da venda em arquivo JSON local.
Cada PC tem seu próprio arquivo, independente dos outros PCs na rede.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


def _caminho_rascunho() -> Path:
    from atalaia.config_local import get_pasta_config
    return get_pasta_config() / "pdv_rascunho.json"


def rascunho_salvar(itens: list[dict], venda_id: int | None = None) -> None:
    """
    Sobrescreve o arquivo de rascunho com o estado atual da venda.
    Chamado a cada modificação na lista de itens (lançamento, cancelamento).
    """
    caminho = _caminho_rascunho()
    dados: dict = {
        "salvo_em": datetime.now().isoformat(),
        "itens": itens,
    }
    if venda_id is not None:
        dados["venda_id"] = venda_id
    caminho.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def rascunho_limpar() -> None:
    """Remove o arquivo de rascunho. Chamado ao finalizar ou cancelar a venda."""
    caminho = _caminho_rascunho()
    if caminho.exists():
        caminho.unlink()


def rascunho_existe() -> bool:
    """Retorna True se há um rascunho com itens salvo."""
    caminho = _caminho_rascunho()
    if not caminho.exists():
        return False
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return len(dados.get("itens", [])) > 0
    except Exception:
        return False


def rascunho_carregar() -> list[dict]:
    """
    Lê e retorna os itens do rascunho.
    Retorna lista vazia se arquivo não existir ou estiver corrompido.
    """
    caminho = _caminho_rascunho()
    if not caminho.exists():
        return []
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados.get("itens", [])
    except Exception:
        rascunho_limpar()
        return []


def rascunho_info() -> dict | None:
    """
    Retorna metadados do rascunho (qtd de itens, horário do último save, venda_id).
    Retorna None se não houver rascunho.
    """
    caminho = _caminho_rascunho()
    if not caminho.exists():
        return None
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        itens = dados.get("itens", [])
        if not itens:
            return None
        return {
            "qtd_itens": len(itens),
            "salvo_em": dados.get("salvo_em", ""),
            "total": sum(i.get("total", 0) for i in itens),
            "venda_id": dados.get("venda_id"),
        }
    except Exception:
        return None
