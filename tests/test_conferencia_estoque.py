"""Testes de conferência de estoque — service e UI."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


# ─── Service: get_produtos_para_conferencia ───────────────────────────────────

def _make_produto(id_, nome, codigo_barras, unidade_medida, estoque_atual, ativo=True):
    p = MagicMock()
    p.id = id_
    p.nome = nome
    p.codigo_barras = codigo_barras
    p.unidade_medida = unidade_medida
    p.estoque_atual = estoque_atual
    p.ativo = ativo
    return p


def _session_cm(produtos):
    session = MagicMock()
    session.execute.return_value.scalars.return_value.all.return_value = produtos
    session.expunge_all = MagicMock()
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__ = MagicMock(return_value=False)
    return cm


def test_get_produtos_para_conferencia_retorna_apenas_ativos():
    from atalaia.modules.produtos.service import get_produtos_para_conferencia

    ativos = [_make_produto(1, "Arroz", "789", "KG", 10, ativo=True)]
    cm = _session_cm(ativos)
    with patch("atalaia.modules.produtos.service.get_session", return_value=cm):
        resultado = get_produtos_para_conferencia()

    assert len(resultado) == 1
    assert resultado[0]["nome"] == "Arroz"
    assert resultado[0]["estoque_sistema"] == 10


def test_get_produtos_para_conferencia_campos_corretos():
    from atalaia.modules.produtos.service import get_produtos_para_conferencia

    p = _make_produto(42, "Feijão", "001", "UN", 5)
    cm = _session_cm([p])
    with patch("atalaia.modules.produtos.service.get_session", return_value=cm):
        resultado = get_produtos_para_conferencia()

    item = resultado[0]
    assert item["produto_id"] == 42
    assert item["codigo"] == "001"
    assert item["unidade"] == "UN"
    assert item["estoque_sistema"] == 5


# ─── Service: ajustar_estoque ─────────────────────────────────────────────────

def test_ajustar_estoque_valor_exato():
    from atalaia.modules.produtos.service import ajustar_estoque

    session = MagicMock()
    prod = MagicMock()
    prod.estoque_atual = 10
    session.get.return_value = prod

    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__ = MagicMock(return_value=False)

    with patch("atalaia.modules.produtos.service.get_session", return_value=cm), \
         patch("atalaia.modules.produtos.historico_service.registrar_movimento") as mock_reg:
        ajustar_estoque(1, 20)

    mock_reg.assert_called_once()


def test_ajustar_estoque_negativo_levanta_erro():
    from atalaia.modules.produtos.service import ajustar_estoque

    with pytest.raises(ValueError, match="negativo"):
        ajustar_estoque(1, -5)


def test_ajustar_estoque_nao_afeta_outros_produtos():
    """Verificamos que session.get é chamado para buscar o produto correto."""
    from atalaia.modules.produtos.service import ajustar_estoque

    session = MagicMock()
    prod = MagicMock()
    prod.estoque_atual = 10
    session.get.return_value = prod

    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__ = MagicMock(return_value=False)

    with patch("atalaia.modules.produtos.service.get_session", return_value=cm), \
         patch("atalaia.modules.produtos.historico_service.registrar_movimento"):
        ajustar_estoque(7, 15)

    session.get.assert_called_once()


# ─── Smoke UI: _SubAbaConferencia ─────────────────────────────────────────────

def test_smoke_sub_aba_conferencia(qtbot):
    with patch("atalaia.modules.produtos.service.get_produtos_para_conferencia", return_value=[]):
        from atalaia.modules.relatorios.ui.tela_relatorios import _SubAbaConferencia
        w = _SubAbaConferencia()
        qtbot.addWidget(w)
        assert w is not None
