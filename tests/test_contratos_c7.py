"""Testes do C7: CNPJ, data de término, SpinBox sem scroll, WidgetEndereco readonly."""
from __future__ import annotations

import sys
import calendar
from datetime import date

import pytest


# ---------------------------------------------------------------------------
# validar_cnpj
# ---------------------------------------------------------------------------

def test_cnpj_valido():
    from atalaia.ui.widget_parte import validar_cnpj
    # CNPJ da Receita Federal (válido público)
    assert validar_cnpj("11.222.333/0001-81") is True


def test_cnpj_invalido():
    from atalaia.ui.widget_parte import validar_cnpj
    assert validar_cnpj("00.000.000/0000-00") is False
    assert validar_cnpj("11.111.111/1111-11") is False
    assert validar_cnpj("12.345.678/0001-00") is False


def test_cnpj_sequencia_repetida():
    from atalaia.ui.widget_parte import validar_cnpj
    for d in "0123456789":
        assert validar_cnpj(d * 14) is False


def test_cnpj_menos_14_digitos():
    from atalaia.ui.widget_parte import validar_cnpj
    assert validar_cnpj("11.222.333") is False


# ---------------------------------------------------------------------------
# Cálculo de data de término (sem dateutil — calendar stdlib)
# ---------------------------------------------------------------------------

def _calcular_termino(inicio: date, prazo_meses: int) -> date:
    """Mesmo algoritmo usado em PaginaDadosNegocio._calcular_termino()."""
    mes = inicio.month - 1 + prazo_meses
    ano = inicio.year + mes // 12
    mes = mes % 12 + 1
    dia = min(inicio.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia)


def test_termino_12_meses():
    inicio = date(2026, 1, 1)
    termino = _calcular_termino(inicio, 12)
    assert termino == date(2027, 1, 1)


def test_termino_1_mes_dia_31():
    """31/01/2026 + 1 mês → 28/02/2026 (fevereiro tem 28 dias)."""
    inicio = date(2026, 1, 31)
    termino = _calcular_termino(inicio, 1)
    assert termino == date(2026, 2, 28)


def test_termino_6_meses():
    inicio = date(2026, 3, 15)
    termino = _calcular_termino(inicio, 6)
    assert termino == date(2026, 9, 15)


def test_termino_24_meses():
    inicio = date(2025, 6, 1)
    termino = _calcular_termino(inicio, 24)
    assert termino == date(2027, 6, 1)


# ---------------------------------------------------------------------------
# SpinBoxSemScroll e DoubleSpinBoxSemScroll
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_spinbox_sem_scroll_existe(qapp):
    from atalaia.ui.widgets_numericos import SpinBoxSemScroll
    w = SpinBoxSemScroll()
    assert w is not None
    w.setRange(0, 100)
    w.setValue(42)
    assert w.value() == 42


def test_double_spinbox_sem_scroll_existe(qapp):
    from atalaia.ui.widgets_numericos import DoubleSpinBoxSemScroll
    w = DoubleSpinBoxSemScroll()
    assert w is not None
    w.setRange(0, 9999)
    w.setValue(3.14)
    assert abs(w.value() - 3.14) < 0.001


def test_spinbox_ignora_wheel(qapp):
    """wheelEvent não deve alterar o valor."""
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from atalaia.ui.widgets_numericos import SpinBoxSemScroll
    w = SpinBoxSemScroll()
    w.setRange(0, 100)
    w.setValue(50)
    # Simular evento de scroll
    event = QWheelEvent(
        QPointF(0, 0), QPointF(0, 0),
        QPoint(0, 120), QPoint(0, 120),
        Qt.NoButton, Qt.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
    )
    w.wheelEvent(event)
    assert w.value() == 50  # valor não deve mudar


# ---------------------------------------------------------------------------
# WidgetEndereco — campo número sempre editável
# ---------------------------------------------------------------------------

def test_widget_endereco_numero_sempre_editavel(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    # Simular campos readonly (após busca)
    w._set_campos_readonly(True)
    assert w.ed_numero.isReadOnly() is False  # número NUNCA fica readonly


def test_widget_endereco_campos_liberados_sem_cep(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    w._set_campos_readonly(True)  # simular após busca
    w.chk_sem_cep.setChecked(True)
    assert w.ed_endereco.isReadOnly() is False
    assert w.ed_bairro.isReadOnly() is False


# ---------------------------------------------------------------------------
# WidgetParte PF/PJ
# ---------------------------------------------------------------------------

def test_widget_parte_pj_smoke(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte("locador", 1)
    w.rb_pj.setChecked(True)
    # isVisible() requer show(); verificamos o estado interno via isHidden()
    assert not w._form_pj.isHidden()
    assert w._form_pf.isHidden()


def test_widget_parte_pj_dados(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte("contratante", 1, endereco_opcional=True)
    w.rb_pj.setChecked(True)
    w.ed_razao_social.setText("Empresa Teste LTDA")
    w.ed_cnpj.setText("11.222.333/0001-81")
    d = w.dados()
    assert d["tipo_pessoa"] == "juridica"
    assert "EMPRESA TESTE" in d["nome"]


def test_widget_parte_pf_volta(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte("locatario", 1)
    w.rb_pj.setChecked(True)
    w.rb_pf.setChecked(True)
    assert not w._form_pf.isHidden()
    assert w._form_pj.isHidden()
    d = w.dados()
    assert d["tipo_pessoa"] == "fisica"
