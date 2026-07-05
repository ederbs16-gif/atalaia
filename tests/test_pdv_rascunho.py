"""Testes do módulo de rascunho local do PDV."""
from __future__ import annotations


def test_salvar_e_carregar(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: tmp_path / "rascunho.json",
    )
    from atalaia.modules.pdv.rascunho import rascunho_salvar, rascunho_carregar

    itens = [{"nome": "Produto A", "quantidade": 2, "total": 10.0}]
    rascunho_salvar(itens)
    assert rascunho_carregar() == itens


def test_limpar(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: tmp_path / "rascunho.json",
    )
    from atalaia.modules.pdv.rascunho import rascunho_salvar, rascunho_limpar, rascunho_existe

    rascunho_salvar([{"nome": "X", "quantidade": 1, "total": 5.0}])
    assert rascunho_existe()
    rascunho_limpar()
    assert not rascunho_existe()


def test_arquivo_corrompido(tmp_path, monkeypatch):
    caminho = tmp_path / "rascunho.json"
    caminho.write_text("conteudo invalido json {{{{", encoding="utf-8")
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: caminho,
    )
    from atalaia.modules.pdv.rascunho import rascunho_carregar

    assert rascunho_carregar() == []


def test_sem_arquivo(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: tmp_path / "inexistente.json",
    )
    from atalaia.modules.pdv.rascunho import rascunho_existe, rascunho_carregar

    assert not rascunho_existe()
    assert rascunho_carregar() == []
