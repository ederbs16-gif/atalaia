"""Testes do módulo de fechamento de caixa."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from atalaia.db.base import Base
import atalaia.db.models  # noqa: F401 — registra todos os models

from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
from atalaia.modules.financeiro import caixa_service


# ── Infra SQLite ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    e = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(e)
    yield e
    Base.metadata.drop_all(e)
    e.dispose()


@pytest.fixture()
def SM(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(autouse=True)
def patch_session(SM, monkeypatch):
    @contextmanager
    def _session():
        s = SM()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    monkeypatch.setattr(caixa_service, "get_session", _session)
    yield
    with SM() as s:
        s.execute(text("DELETE FROM caixas"))
        s.commit()


def _criar_caixa(SM, aberto_em: datetime, **kwargs) -> Caixa:
    defaults = dict(
        hostname="test-pc",
        saldo_inicial=Decimal("200"),
        total_dinheiro=Decimal("500"),
        total_pix=Decimal("300"),
        total_debito=Decimal("200"),
        total_credito=Decimal("100"),
        status=StatusCaixaEnum.aberto,
    )
    defaults.update(kwargs)
    with SM() as s:
        c = Caixa(aberto_em=aberto_em, **defaults)
        s.add(c)
        s.commit()
        s.refresh(c)
        s.expunge(c)
        return c


# ── get_caixa_aberto_dia_anterior ─────────────────────────────────────────────

def test_caixa_de_ontem_retornado(SM):
    ontem = datetime.now() - timedelta(days=1)
    c = _criar_caixa(SM, aberto_em=ontem)
    resultado = caixa_service.get_caixa_aberto_dia_anterior()
    assert resultado is not None
    assert resultado.id == c.id


def test_caixa_de_hoje_nao_retornado(SM):
    _criar_caixa(SM, aberto_em=datetime.now())
    resultado = caixa_service.get_caixa_aberto_dia_anterior()
    assert resultado is None


# ── calcular_totais_caixa ─────────────────────────────────────────────────────

def test_calcular_totais_soma_corretamente(SM):
    c = _criar_caixa(SM, aberto_em=datetime.now())
    totais = caixa_service.calcular_totais_caixa(c.id)
    assert totais["dinheiro"] == pytest.approx(500.0)
    assert totais["pix"] == pytest.approx(300.0)
    assert totais["cartao"] == pytest.approx(300.0)   # 200 debito + 100 credito
    assert totais["total"] == pytest.approx(1100.0)


# ── fechar_caixa_com_conferencia ──────────────────────────────────────────────

def test_fechar_preenche_data_fechamento_e_status(SM):
    c = _criar_caixa(SM, aberto_em=datetime.now())
    caixa_service.fechar_caixa_com_conferencia(c.id, 500.0, 300.0, 300.0, "ok")
    with SM() as s:
        atualizado = s.get(Caixa, c.id)
        assert atualizado.status == StatusCaixaEnum.fechado
        assert atualizado.fechado_em is not None
        assert atualizado.observacao_fechamento == "ok"


def test_fechar_diferenca_calculada_corretamente(SM):
    c = _criar_caixa(SM, aberto_em=datetime.now())
    # Sistema = 1100; conferido = 1050 → diferença = -50
    resultado = caixa_service.fechar_caixa_com_conferencia(c.id, 500.0, 250.0, 300.0)
    assert resultado["total_sistema"] == pytest.approx(1100.0)
    assert resultado["total_conferido"] == pytest.approx(1050.0)
    assert resultado["diferenca"] == pytest.approx(-50.0)


# ── Smoke tests da UI ──────────────────────────────────────────────────────────

def test_smoke_tela_fechamento_caixa(qtbot, SM):
    from atalaia.modules.financeiro.ui.tela_fechamento_caixa import TelaFechamentoCaixa
    c = _criar_caixa(SM, aberto_em=datetime.now())
    _totais = {"dinheiro": 500.0, "pix": 300.0, "cartao": 300.0,
               "debito": 200.0, "credito": 100.0, "total": 1100.0}
    with patch.object(caixa_service, "calcular_totais_caixa", return_value=_totais):
        dlg = TelaFechamentoCaixa(caixa=c, forcado=False)
        qtbot.addWidget(dlg)
    assert dlg._btn_cancelar.isEnabled()
    assert dlg._btn_confirmar.isEnabled()


def test_smoke_fechamento_forcado_desabilita_cancelar(qtbot, SM):
    from atalaia.modules.financeiro.ui.tela_fechamento_caixa import TelaFechamentoCaixa
    c = _criar_caixa(SM, aberto_em=datetime.now())
    _totais = {"dinheiro": 0.0, "pix": 0.0, "cartao": 0.0,
               "debito": 0.0, "credito": 0.0, "total": 0.0}
    with patch.object(caixa_service, "calcular_totais_caixa", return_value=_totais):
        dlg = TelaFechamentoCaixa(caixa=c, forcado=True)
        qtbot.addWidget(dlg)
    assert not dlg._btn_cancelar.isEnabled()
