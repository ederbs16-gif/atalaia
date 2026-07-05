"""Testes do C3: TelaContratos, WizardContrato, valor_por_extenso."""
from __future__ import annotations

import pytest
from datetime import date

# ---------------------------------------------------------------------------
# valor_por_extenso
# ---------------------------------------------------------------------------

def test_extenso_zero():
    from atalaia.utils.extenso import valor_por_extenso
    assert valor_por_extenso(0) == "zero reais"


def test_extenso_um_real():
    from atalaia.utils.extenso import valor_por_extenso
    assert valor_por_extenso(1.00) == "um real"


def test_extenso_um_centavo():
    from atalaia.utils.extenso import valor_por_extenso
    assert valor_por_extenso(0.01) == "um centavo"


def test_extenso_mil_reais():
    from atalaia.utils.extenso import valor_por_extenso
    assert valor_por_extenso(1000) == "mil reais"


def test_extenso_valor_composto():
    from atalaia.utils.extenso import valor_por_extenso
    result = valor_por_extenso(1500.50)
    assert "mil" in result
    assert "quinhentos" in result
    assert "cinquenta" in result


def test_extenso_valor_grande():
    from atalaia.utils.extenso import valor_por_extenso
    result = valor_por_extenso(23500.50)
    assert "vinte" in result
    assert "três" in result or "tres" in result.lower()
    assert "mil" in result
    assert "quinhentos" in result


def test_extenso_um_milhao():
    from atalaia.utils.extenso import valor_por_extenso
    result = valor_por_extenso(1_000_000)
    assert "milhão" in result or "milhao" in result.lower()


def test_extenso_centavos_singulares():
    from atalaia.utils.extenso import valor_por_extenso
    result = valor_por_extenso(1.01)
    assert "centavo" in result


def test_extenso_sem_centavos_quando_exato():
    from atalaia.utils.extenso import valor_por_extenso
    result = valor_por_extenso(100.00)
    assert "centavo" not in result


# ---------------------------------------------------------------------------
# Smoke: DialogoSelecionarTipoContrato
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    return app


def test_smoke_dialogo_tipo(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import DialogoSelecionarTipoContrato
    dlg = DialogoSelecionarTipoContrato()
    assert dlg is not None


def test_dialogo_tipo_radios_presentes(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import DialogoSelecionarTipoContrato
    dlg = DialogoSelecionarTipoContrato()
    tipos = [tipo for rb, tipo, subtipo in dlg._radios]
    assert "locacao_residencial" in tipos
    assert "venda_imovel" in tipos
    assert "prestacao_servico" in tipos
    assert "permuta" in tipos


def test_dialogo_tipo_subtipo_presentes(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import DialogoSelecionarTipoContrato
    dlg = DialogoSelecionarTipoContrato()
    subtipos = [subtipo for rb, tipo, subtipo in dlg._radios]
    assert "residencial" in subtipos
    assert "terreno" in subtipos
    assert "area_posse" in subtipos
    assert "imovel" in subtipos
    assert "veiculo" in subtipos


def test_dialogo_tipo_selecionado_inicial(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import DialogoSelecionarTipoContrato
    dlg = DialogoSelecionarTipoContrato()
    # Primeiro radio deve estar selecionado
    primeiro_rb = dlg._radios[0][0]
    assert primeiro_rb.isChecked()


# ---------------------------------------------------------------------------
# Smoke: WizardContrato instanciação por tipo
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("tipo,subtipo", [
    ("locacao_residencial", None),
    ("locacao_comercial", None),
    ("venda_imovel", "residencial"),
    ("venda_imovel", "terreno"),
    ("venda_imovel", "area_posse"),
    ("venda_veiculo", None),
    ("cessao_direitos", "imovel"),
    ("cessao_direitos", "veiculo"),
    ("cessao_direitos", "outro"),
    ("permuta", None),
    ("prestacao_servico", "obra"),
])
def test_smoke_wizard(qapp, tipo, subtipo):
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    w = WizardContrato(tipo=tipo, subtipo=subtipo)
    assert w is not None


# ---------------------------------------------------------------------------
# nextId() routing
# ---------------------------------------------------------------------------

def _wizard(tipo, subtipo=None):
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    return WizardContrato(tipo=tipo, subtipo=subtipo)


def _pages_for(tipo, subtipo=None):
    """Percorre o wizard e retorna sequência de IDs de página."""
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_GERAL, _PG_PARTE_A, _PG_PARTE_B, _PG_FIADOR, _PG_IMOVEL,
        _PG_VEICULO, _PG_NEGOCIO, _PG_VISTORIA, _PG_BEM1, _PG_BEM2, _PG_TESTEMUNHAS,
    )
    w = _wizard(tipo, subtipo)
    visited = []
    pg_id = _PG_GERAL
    MAX = 20
    while pg_id != -1 and len(visited) < MAX:
        visited.append(pg_id)
        pg = w.page(pg_id)
        if pg is None:
            break
        pg_id = pg.nextId()
    return visited


def test_routing_locacao_residencial(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_GERAL, _PG_PARTE_A, _PG_PARTE_B, _PG_FIADOR,
        _PG_IMOVEL, _PG_NEGOCIO, _PG_VISTORIA, _PG_TESTEMUNHAS,
    )
    pages = _pages_for("locacao_residencial")
    assert _PG_GERAL in pages
    assert _PG_PARTE_A in pages
    assert _PG_PARTE_B in pages
    assert _PG_FIADOR in pages
    assert _PG_IMOVEL in pages
    assert _PG_NEGOCIO in pages
    assert _PG_VISTORIA in pages
    assert _PG_TESTEMUNHAS in pages


def test_routing_venda_imovel(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_GERAL, _PG_PARTE_A, _PG_PARTE_B, _PG_IMOVEL,
        _PG_NEGOCIO, _PG_TESTEMUNHAS, _PG_FIADOR, _PG_VISTORIA,
    )
    pages = _pages_for("venda_imovel", "residencial")
    assert _PG_IMOVEL in pages
    assert _PG_NEGOCIO in pages
    assert _PG_FIADOR not in pages
    assert _PG_VISTORIA not in pages


def test_routing_venda_veiculo(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_VEICULO, _PG_NEGOCIO, _PG_IMOVEL, _PG_FIADOR,
    )
    pages = _pages_for("venda_veiculo")
    assert _PG_VEICULO in pages
    assert _PG_NEGOCIO in pages
    assert _PG_IMOVEL not in pages
    assert _PG_FIADOR not in pages


def test_routing_permuta(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_BEM1, _PG_BEM2, _PG_NEGOCIO, _PG_IMOVEL, _PG_VEICULO,
    )
    pages = _pages_for("permuta")
    assert _PG_BEM1 in pages
    assert _PG_BEM2 in pages
    assert _PG_NEGOCIO in pages
    assert _PG_IMOVEL not in pages
    assert _PG_VEICULO not in pages


def test_routing_cessao_imovel(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import _PG_IMOVEL, _PG_VEICULO
    pages = _pages_for("cessao_direitos", "imovel")
    assert _PG_IMOVEL in pages
    assert _PG_VEICULO not in pages


def test_routing_cessao_veiculo(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import _PG_VEICULO, _PG_IMOVEL
    pages = _pages_for("cessao_direitos", "veiculo")
    assert _PG_VEICULO in pages
    assert _PG_IMOVEL not in pages


def test_routing_cessao_outro(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_IMOVEL, _PG_VEICULO, _PG_NEGOCIO,
    )
    pages = _pages_for("cessao_direitos", "outro")
    assert _PG_IMOVEL not in pages
    assert _PG_VEICULO not in pages
    assert _PG_NEGOCIO in pages


def test_routing_prestacao_servico(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import (
        _PG_IMOVEL, _PG_VEICULO, _PG_FIADOR, _PG_VISTORIA, _PG_NEGOCIO,
    )
    pages = _pages_for("prestacao_servico", "obra")
    assert _PG_NEGOCIO in pages
    assert _PG_IMOVEL not in pages
    assert _PG_VEICULO not in pages
    assert _PG_FIADOR not in pages
    assert _PG_VISTORIA not in pages


# ---------------------------------------------------------------------------
# Cálculo de prazo (locação)
# ---------------------------------------------------------------------------

def test_calcular_termino_locacao(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    from PySide6.QtCore import QDate

    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(6)  # PaginaDadosNegocio

    assert hasattr(pg, "dt_inicio"), "PaginaDadosNegocio deve ter dt_inicio para locação"
    pg.dt_inicio.setDate(QDate(2026, 1, 1))
    pg.spin_prazo_meses.setValue(12)
    pg._calcular_termino()

    termino = pg.dt_termino.date()
    assert termino.year() == 2027
    assert termino.month() == 1


def test_calcular_prazo_inverso(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    from PySide6.QtCore import QDate

    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(6)

    pg.dt_inicio.setDate(QDate(2026, 1, 1))
    pg.dt_termino.setDate(QDate(2027, 1, 1))
    pg._calcular_prazo()

    assert pg.spin_prazo_meses.value() == 12


# ---------------------------------------------------------------------------
# Smoke: TelaContratos
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=False)
def _register_models():
    import atalaia.db.models  # noqa: F401


def test_smoke_tela_contratos(qapp, _register_models):
    from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
    tela = TelaContratos()
    assert tela is not None
    assert tela.tabela is not None


def test_tela_contratos_botoes_desabilitados_inicial(qapp, _register_models):
    from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
    tela = TelaContratos()
    assert not tela.btn_abrir_docx.isEnabled()
    assert not tela.btn_abrir_pdf.isEnabled()
    assert not tela.btn_desativar.isEnabled()


def test_tela_contratos_filtros_existem(qapp, _register_models):
    from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
    tela = TelaContratos()
    assert tela.ed_busca is not None
    assert tela.combo_tipo is not None
    assert tela.combo_periodo is not None


def test_tela_contratos_combo_tipo_itens(qapp, _register_models):
    from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
    tela = TelaContratos()
    textos = [tela.combo_tipo.itemText(i) for i in range(tela.combo_tipo.count())]
    assert "Todos" in textos
    assert "Locação Residencial" in textos
    assert "Venda de Imóvel" in textos


def test_tela_contratos_periodo_itens(qapp, _register_models):
    from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
    tela = TelaContratos()
    textos = [tela.combo_periodo.itemText(i) for i in range(tela.combo_periodo.count())]
    assert any("período" in t.lower() for t in textos)
    assert any("7 dias" in t for t in textos)
    assert any("ano" in t.lower() for t in textos)
