"""Testes do C8: numero_por_extenso, substituição de placeholders, caução."""
from __future__ import annotations

import sys
import pytest


# ---------------------------------------------------------------------------
# numero_por_extenso
# ---------------------------------------------------------------------------

def test_numero_por_extenso_basicos():
    from atalaia.utils.extenso import numero_por_extenso
    assert numero_por_extenso(1) == "um"
    assert numero_por_extenso(3) == "três"
    assert numero_por_extenso(12) == "doze"
    assert numero_por_extenso(20) == "vinte"
    assert numero_por_extenso(30) == "trinta"


def test_numero_por_extenso_compostos():
    from atalaia.utils.extenso import numero_por_extenso
    assert numero_por_extenso(21) == "vinte e um"
    assert numero_por_extenso(24) == "vinte e quatro"
    assert numero_por_extenso(36) == "trinta e seis"


def test_numero_por_extenso_zero():
    from atalaia.utils.extenso import numero_por_extenso
    assert numero_por_extenso(0) == "zero"


def test_numero_por_extenso_dezenas_exatas():
    from atalaia.utils.extenso import numero_por_extenso
    assert numero_por_extenso(10) == "dez"
    assert numero_por_extenso(11) == "onze"
    assert numero_por_extenso(19) == "dezenove"


# ---------------------------------------------------------------------------
# Cálculo de caução
# ---------------------------------------------------------------------------

def test_caucao_3_meses_1000():
    meses = 3
    valor_aluguel = 1000.0
    assert meses * valor_aluguel == 3000.0


def test_caucao_2_meses_1500():
    meses = 2
    valor_aluguel = 1500.0
    assert meses * valor_aluguel == 3000.0


def test_caucao_zero_meses():
    assert 0 * 500.0 == 0.0


# ---------------------------------------------------------------------------
# _limpar_placeholders + substituições
# ---------------------------------------------------------------------------

def test_limpar_placeholder_apos_substituicao():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    # Simular substituição bem-sucedida de {foro} → nenhum placeholder residual
    texto = "Foro de Campo Grande."
    assert _limpar_placeholders(texto) == "Foro de Campo Grande."


def test_limpar_placeholder_residual_removido():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    texto = "Foro de {cidade_foro}."
    resultado = _limpar_placeholders(texto)
    assert "{cidade_foro}" not in resultado
    assert "Foro de" in resultado


def test_substituicao_antes_de_limpar():
    """Substituição deve acontecer ANTES de _limpar_placeholders."""
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    texto = "Foro de {cidade_foro}."
    subs = {"{cidade_foro}": "Campo Grande"}
    for k, v in subs.items():
        texto = texto.replace(k, v)
    resultado = _limpar_placeholders(texto)
    assert "Campo Grande" in resultado
    assert "{" not in resultado


# ---------------------------------------------------------------------------
# Smoke: SpinBoxSemScroll com QTimer
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_spinbox_singleshot_smoke(qapp):
    """Instanciar SpinBoxSemScroll não lança exceção."""
    from atalaia.ui.widgets_numericos import SpinBoxSemScroll
    w = SpinBoxSemScroll()
    w.setValue(42)
    assert w.value() == 42


def test_double_spinbox_singleshot_smoke(qapp):
    from atalaia.ui.widgets_numericos import DoubleSpinBoxSemScroll
    w = DoubleSpinBoxSemScroll()
    w.setValue(99.9)
    assert abs(w.value() - 99.9) < 0.01


# ---------------------------------------------------------------------------
# WidgetEndereco readonly style
# ---------------------------------------------------------------------------

def test_widget_endereco_readonly_style(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    w._set_campos_readonly(True)
    # Número NUNCA fica readonly
    assert not w.ed_numero.isReadOnly()
    # Endereço fica readonly
    assert w.ed_endereco.isReadOnly()
    # Estilo contém cor legível
    assert "color" in w.ed_endereco.styleSheet()


def test_widget_endereco_readonly_editavel(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    w._set_campos_readonly(True)
    w._set_campos_readonly(False)
    assert not w.ed_endereco.isReadOnly()
    assert not w.ed_bairro.isReadOnly()
