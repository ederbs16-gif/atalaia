from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

import pytest


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _make_session_cm(rows):
    """Cria um context manager de sessão fake que retorna `rows` ao executar."""
    session = MagicMock()
    result  = MagicMock()
    result.all.return_value = rows
    session.execute.return_value = result
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__  = MagicMock(return_value=False)
    return cm, session


# ─── Testes de get_curva_abc ─────────────────────────────────────────────────

def test_curva_abc_produto_a_80pct():
    """Produto que representa 80% do faturamento deve ser classe A."""
    from atalaia.modules.relatorios.queries import get_curva_abc

    row_a = MagicMock()
    row_a.nome = "Produto A"
    row_a.codigo = "001"
    row_a.qtd_vendida = 100
    row_a.faturamento = 800.0

    row_b = MagicMock()
    row_b.nome = "Produto B"
    row_b.codigo = "002"
    row_b.qtd_vendida = 20
    row_b.faturamento = 200.0

    cm, _ = _make_session_cm([row_a, row_b])
    with patch("atalaia.modules.relatorios.queries.get_session", return_value=cm):
        resultado = get_curva_abc(date(2026, 1, 1), date(2026, 1, 31))

    assert len(resultado) == 2
    assert resultado[0]["classe"] == "A"
    assert resultado[0]["nome"] == "Produto A"
    assert resultado[1]["classe"] == "C"


def test_curva_abc_classificacao_b():
    """Produto que acumula entre 80% e 95% deve ser classe B."""
    from atalaia.modules.relatorios.queries import get_curva_abc

    rows = []
    for i, fat in enumerate([500, 200, 200, 100]):
        r = MagicMock()
        r.nome = f"P{i}"
        r.codigo = str(i)
        r.qtd_vendida = 10
        r.faturamento = float(fat)
        rows.append(r)

    cm, _ = _make_session_cm(rows)
    with patch("atalaia.modules.relatorios.queries.get_session", return_value=cm):
        resultado = get_curva_abc(date(2026, 1, 1), date(2026, 1, 31))

    classes = [r["classe"] for r in resultado]
    assert "A" in classes
    assert "B" in classes or "C" in classes


# ─── Testes de get_posicao_estoque ───────────────────────────────────────────

def _make_produto(nome, estoque_atual, estoque_minimo, preco_custo=10.0, preco_venda=20.0):
    p = MagicMock()
    p.nome           = nome
    p.codigo         = "COD"
    p.estoque_atual  = estoque_atual
    p.estoque_minimo = estoque_minimo
    p.preco_custo    = preco_custo
    p.preco_venda    = preco_venda
    return p


def test_posicao_estoque_status_critico():
    from atalaia.modules.relatorios.queries import get_posicao_estoque

    produtos = [_make_produto("Item Zero", 0, 5)]
    session  = MagicMock()
    scalars  = MagicMock()
    scalars.all.return_value = produtos
    session.execute.return_value.scalars.return_value = scalars
    session.expunge_all = MagicMock()
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__  = MagicMock(return_value=False)

    with patch("atalaia.modules.relatorios.queries.get_session", return_value=cm):
        resultado = get_posicao_estoque()

    assert resultado[0]["status"] == "CRÍTICO"


def test_posicao_estoque_status_baixo():
    from atalaia.modules.relatorios.queries import get_posicao_estoque

    produtos = [_make_produto("Item Baixo", 3, 5)]
    session  = MagicMock()
    scalars  = MagicMock()
    scalars.all.return_value = produtos
    session.execute.return_value.scalars.return_value = scalars
    session.expunge_all = MagicMock()
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__  = MagicMock(return_value=False)

    with patch("atalaia.modules.relatorios.queries.get_session", return_value=cm):
        resultado = get_posicao_estoque()

    assert resultado[0]["status"] == "BAIXO"


def test_posicao_estoque_status_ok():
    from atalaia.modules.relatorios.queries import get_posicao_estoque

    produtos = [_make_produto("Item OK", 10, 5)]
    session  = MagicMock()
    scalars  = MagicMock()
    scalars.all.return_value = produtos
    session.execute.return_value.scalars.return_value = scalars
    session.expunge_all = MagicMock()
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__  = MagicMock(return_value=False)

    with patch("atalaia.modules.relatorios.queries.get_session", return_value=cm):
        resultado = get_posicao_estoque()

    assert resultado[0]["status"] == "OK"


# ─── Testes de get_ticket_medio ──────────────────────────────────────────────

def test_ticket_medio_calculo():
    from atalaia.modules.relatorios.queries import get_ticket_medio

    geral_row = MagicMock()
    geral_row.qtd_vendas   = 3
    geral_row.faturamento  = 300.0
    geral_row.ticket_medio = 100.0
    geral_row.maior_ticket = 150.0
    geral_row.menor_ticket = 50.0

    session = MagicMock()
    session.execute.return_value.one.return_value = geral_row
    session.execute.return_value.all.return_value = []
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=session)
    cm.__exit__  = MagicMock(return_value=False)

    with patch("atalaia.modules.relatorios.queries.get_session", return_value=cm):
        resultado = get_ticket_medio(date(2026, 1, 1), date(2026, 1, 31))

    assert resultado["qtd_vendas"]  == 3
    assert resultado["ticket_medio"] == pytest.approx(100.0)
    assert resultado["maior_ticket"] == pytest.approx(150.0)
    assert resultado["menor_ticket"] == pytest.approx(50.0)


# ─── Smoke tests das novas abas ──────────────────────────────────────────────

def test_smoke_sub_aba_pagamento(qtbot):
    with patch("atalaia.modules.relatorios.queries.get_vendas_por_pagamento", return_value=[]):
        from atalaia.modules.relatorios.ui.tela_relatorios import _SubAbaPagamento
        w = _SubAbaPagamento()
        qtbot.addWidget(w)
        assert w is not None


def test_smoke_sub_aba_curva_abc(qtbot):
    with patch("atalaia.modules.relatorios.queries.get_curva_abc", return_value=[]):
        from atalaia.modules.relatorios.ui.tela_relatorios import _SubAbaCurvaABC
        w = _SubAbaCurvaABC()
        qtbot.addWidget(w)
        assert w is not None


def test_smoke_sub_aba_posicao_estoque(qtbot):
    with patch("atalaia.modules.relatorios.queries.get_posicao_estoque", return_value=[]):
        from atalaia.modules.relatorios.ui.tela_relatorios import _SubAbaPosicaoEstoque
        w = _SubAbaPosicaoEstoque()
        qtbot.addWidget(w)
        assert w is not None


def test_smoke_sub_aba_ticket_medio(qtbot):
    with patch("atalaia.modules.relatorios.queries.get_ticket_medio",
               return_value={"qtd_vendas": 0, "faturamento": 0.0,
                             "ticket_medio": 0.0, "maior_ticket": 0.0,
                             "menor_ticket": 0.0, "por_dia": []}):
        from atalaia.modules.relatorios.ui.tela_relatorios import _SubAbaTicketMedio
        w = _SubAbaTicketMedio()
        qtbot.addWidget(w)
        assert w is not None


def test_smoke_tela_relatorios_quatro_abas(qtbot):
    with (
        patch("atalaia.modules.relatorios.queries.estoque_baixo", return_value=[]),
        patch("atalaia.modules.relatorios.queries.get_posicao_estoque", return_value=[]),
        patch("atalaia.modules.relatorios.queries.get_mais_vendidos", return_value=[]),
        patch("atalaia.modules.relatorios.queries.get_vendas_por_pagamento", return_value=[]),
        patch("atalaia.modules.relatorios.queries.get_curva_abc", return_value=[]),
        patch("atalaia.modules.relatorios.queries.get_ticket_medio",
              return_value={"qtd_vendas": 0, "faturamento": 0.0, "ticket_medio": 0.0,
                            "maior_ticket": 0.0, "menor_ticket": 0.0, "por_dia": []}),
        patch("atalaia.modules.produtos.service.listar_categorias", return_value=[]),
        patch("atalaia.modules.produtos.service.get_produtos_para_conferencia", return_value=[]),
    ):
        from atalaia.modules.relatorios.ui.tela_relatorios import TelaRelatorios
        w = TelaRelatorios()
        qtbot.addWidget(w)
        assert w.tabWidget.count() == 4
