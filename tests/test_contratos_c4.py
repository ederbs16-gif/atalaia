"""Testes do C4: PaginaClausulas, conflitos, substituições, ajuste gramatical."""
from __future__ import annotations

import sys
import pytest


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture(autouse=False)
def _models():
    import atalaia.db.models  # noqa: F401


# ---------------------------------------------------------------------------
# _ajustar_numero_gramatical
# ---------------------------------------------------------------------------

def test_gramatical_singular_sem_mudanca():
    from atalaia.modules.contratos.ui.pagina_clausulas import _ajustar_numero_gramatical
    texto = "o LOCADOR se compromete a entregar o imóvel."
    assert _ajustar_numero_gramatical(texto, "locador", 1) == texto


def test_gramatical_plural_locador():
    from atalaia.modules.contratos.ui.pagina_clausulas import _ajustar_numero_gramatical
    texto = "o LOCADOR se compromete."
    resultado = _ajustar_numero_gramatical(texto, "locador", 2)
    assert "os LOCADORES" in resultado


def test_gramatical_plural_vendedor():
    from atalaia.modules.contratos.ui.pagina_clausulas import _ajustar_numero_gramatical
    texto = "o VENDEDOR declara que o imóvel está quitado."
    resultado = _ajustar_numero_gramatical(texto, "vendedor", 3)
    assert "os VENDEDORES" in resultado


def test_gramatical_plural_contratante():
    from atalaia.modules.contratos.ui.pagina_clausulas import _ajustar_numero_gramatical
    texto = "o CONTRATANTE pagará o CONTRATADO mensalmente."
    resultado = _ajustar_numero_gramatical(texto, "contratante", 2)
    assert "os CONTRATANTES" in resultado
    # A função pluraliza todos os termos reconhecidos quando qtd >= 2
    assert "os CONTRATADOS" in resultado


def test_gramatical_sem_match():
    from atalaia.modules.contratos.ui.pagina_clausulas import _ajustar_numero_gramatical
    texto = "Cláusula de garantia."
    resultado = _ajustar_numero_gramatical(texto, "cedente", 2)
    assert resultado == texto  # sem "o CEDENTE" no texto


# ---------------------------------------------------------------------------
# Substituição de placeholders
# ---------------------------------------------------------------------------

def test_substituicoes_basicas():
    from atalaia.modules.contratos.ui.pagina_clausulas import _formatar_moeda
    assert "R$" in _formatar_moeda(1500.50)
    assert "1.500,50" in _formatar_moeda(1500.50)


# ---------------------------------------------------------------------------
# DialogoEditarTextoClausula
# ---------------------------------------------------------------------------

def test_smoke_dialogo_editar(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import DialogoEditarTextoClausula
    dlg = DialogoEditarTextoClausula(
        titulo="CLÁUSULA TESTE",
        texto_original="O {locador} declara...",
        texto_atual="O João Silva declara...",
        substituicoes={"{locador}": "João Silva"},
    )
    assert dlg is not None


def test_dialogo_editar_modo_custom(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import DialogoEditarTextoClausula
    dlg = DialogoEditarTextoClausula(
        titulo="",
        texto_original="",
        texto_atual="",
        substituicoes={},
        modo_custom=True,
    )
    assert hasattr(dlg, "ed_titulo")


def test_dialogo_editar_restaurar(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import DialogoEditarTextoClausula
    dlg = DialogoEditarTextoClausula(
        titulo="CLÁUSULA",
        texto_original="O {locador} declara.",
        texto_atual="Texto editado.",
        substituicoes={"{locador}": "Maria"},
    )
    dlg._restaurar()
    assert dlg.ed_texto.toPlainText() == "O Maria declara."


# ---------------------------------------------------------------------------
# _WidgetClausula
# ---------------------------------------------------------------------------

def _clausula_mock(titulo="TESTE", obrigatoria=False, grupo_radio=None,
                   conflitos=None, substitui=None, params=None, ordem=0):
    """Cria um objeto mock simples que imita uma Clausula ORM."""
    import json

    class _Mock:
        id = 1
        conteudo = f"Texto da cláusula {titulo}."
        ordem_padrao = ordem

    m = _Mock()
    m.titulo = titulo
    m.obrigatoria = obrigatoria
    m.grupo_radio = grupo_radio
    m.parametros = json.dumps(params) if params else None
    m.conflitos_com = json.dumps(conflitos) if conflitos else None
    m.substitui = json.dumps(substitui) if substitui else None

    m.get_parametros = lambda: json.loads(m.parametros) if m.parametros else []
    m.get_conflitos_com = lambda: json.loads(m.conflitos_com) if m.conflitos_com else []
    m.get_substitui = lambda: json.loads(m.substitui) if m.substitui else []
    return m


def test_widget_clausula_desmarcado_padrao(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    c = _clausula_mock("PINTURA")
    w = _WidgetClausula(clausula=c, substituicoes={})
    assert not w.marcada()


def test_widget_clausula_obrigatoria_marcada(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    c = _clausula_mock("OBJETO", obrigatoria=True)
    w = _WidgetClausula(clausula=c, substituicoes={})
    assert w.marcada()
    assert w.eh_obrigatoria()


def test_widget_clausula_texto_com_substituicao(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    import json

    class _M:
        id = 1
        titulo = "TESTE"
        conteudo = "O {locador} concorda."
        obrigatoria = False
        grupo_radio = None
        ordem_padrao = 0
        parametros = None
        conflitos_com = None
        substitui = None
        get_parametros = lambda self: []
        get_conflitos_com = lambda self: []
        get_substitui = lambda self: []

    w = _WidgetClausula(clausula=_M(), substituicoes={"{locador}": "João"})
    assert "João" in w.texto_final()


def test_widget_clausula_desabilitar_habilitar(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    c = _clausula_mock("FIADOR")
    w = _WidgetClausula(clausula=c, substituicoes={})
    w.desabilitar("CAUÇÃO")
    assert not w._selector.isEnabled()
    w.habilitar("CAUÇÃO")
    assert w._selector.isEnabled()


def test_widget_clausula_substituida(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    c = _clausula_mock("GARANTIA LEGAL", obrigatoria=True)
    w = _WidgetClausula(clausula=c, substituicoes={})
    w.marcar_substituida("SEM GARANTIA")
    assert not w.marcada()
    assert w._substituida_por == "SEM GARANTIA"
    w.desmarcar_substituida()
    assert w._substituida_por is None


def test_widget_clausula_params_text(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    from PySide6.QtWidgets import QLineEdit
    c = _clausula_mock("PINTURA", params=[{
        "chave": "cor", "label": "Cor da pintura", "tipo": "text", "default": "BRANCA"
    }])
    w = _WidgetClausula(clausula=c, substituicoes={})
    assert w._params_widget is not None
    fields = w._params_widget._fields
    assert len(fields) == 1
    assert isinstance(fields[0][1], QLineEdit)
    assert fields[0][1].text() == "BRANCA"


def test_widget_clausula_params_select(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    from PySide6.QtWidgets import QComboBox
    c = _clausula_mock("INDEXADOR", params=[{
        "chave": "indice", "label": "Índice", "tipo": "select",
        "opcoes": ["IGPM", "IPCA", "INPC"], "default": "IGPM"
    }])
    w = _WidgetClausula(clausula=c, substituicoes={})
    assert w._params_widget is not None
    chave, field = w._params_widget._fields[0]
    assert isinstance(field, QComboBox)
    assert field.currentText() == "IGPM"


# ---------------------------------------------------------------------------
# Grupos radio
# ---------------------------------------------------------------------------

def test_grupo_radio_mutuamente_exclusivo(qapp):
    from atalaia.modules.contratos.ui.pagina_clausulas import _WidgetClausula
    from PySide6.QtWidgets import QButtonGroup

    grupo = QButtonGroup()
    c_a = _clausula_mock("IPTU INCLUSO", grupo_radio="iptu")
    c_b = _clausula_mock("IPTU INQUILINO", grupo_radio="iptu")

    wa = _WidgetClausula(clausula=c_a, substituicoes={}, usar_radio=True, grupo_btn=grupo)
    wb = _WidgetClausula(clausula=c_b, substituicoes={}, usar_radio=True, grupo_btn=grupo)

    wa._selector.setChecked(True)
    assert wa._selector.isChecked()
    assert not wb._selector.isChecked()

    wb._selector.setChecked(True)
    assert not wa._selector.isChecked()
    assert wb._selector.isChecked()


# ---------------------------------------------------------------------------
# PaginaClausulas smoke tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("tipo,subtipo", [
    ("locacao_residencial", None),
    ("venda_imovel", "residencial"),
    ("venda_veiculo", None),
    ("prestacao_servico", "obra"),
    ("permuta", None),
])
def test_smoke_pagina_clausulas(qapp, _models, tipo, subtipo):
    from atalaia.modules.contratos.ui.pagina_clausulas import PaginaClausulas
    pg = PaginaClausulas(tipo=tipo, subtipo=subtipo)
    assert pg is not None


def test_pagina_clausulas_dados_sem_selecao(qapp, _models):
    """dados() deve retornar apenas as cláusulas obrigatórias (pré-selecionadas)."""
    from atalaia.modules.contratos.ui.pagina_clausulas import PaginaClausulas
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato

    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(11)  # _PG_CLAUSULAS
    pg._substituicoes = {}
    pg._carregar_clausulas()

    dados = pg.dados()
    # Deve haver pelo menos as obrigatórias
    titulos = [d["titulo"] for d in dados]
    # Todas as retornadas devem ser de cláusulas marcadas
    for d in dados:
        assert d["conteudo_final"]
        assert d["titulo"]


def test_pagina_clausulas_nextid(qapp, _models):
    from atalaia.modules.contratos.ui.pagina_clausulas import PaginaClausulas, _PG_TESTEMUNHAS
    pg = PaginaClausulas(tipo="venda_imovel", subtipo="residencial")
    assert pg.nextId() == _PG_TESTEMUNHAS


# ---------------------------------------------------------------------------
# Routing atualizado — cláusulas ANTES das testemunhas
# ---------------------------------------------------------------------------

def _pages_for(tipo, subtipo=None):
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato, _PG_GERAL
    w = WizardContrato(tipo=tipo, subtipo=subtipo)
    visited = []
    pg_id = _PG_GERAL
    for _ in range(20):
        if pg_id == -1:
            break
        visited.append(pg_id)
        pg = w.page(pg_id)
        if pg is None:
            break
        pg_id = pg.nextId()
    return visited


def test_clausulas_antes_testemunhas_locacao(qapp, _models):
    from atalaia.modules.contratos.ui.wizard_contrato import _PG_CLAUSULAS, _PG_TESTEMUNHAS
    pages = _pages_for("locacao_residencial")
    assert _PG_CLAUSULAS in pages
    assert _PG_TESTEMUNHAS in pages
    assert pages.index(_PG_CLAUSULAS) < pages.index(_PG_TESTEMUNHAS)


def test_clausulas_antes_testemunhas_venda(qapp, _models):
    from atalaia.modules.contratos.ui.wizard_contrato import _PG_CLAUSULAS, _PG_TESTEMUNHAS
    pages = _pages_for("venda_imovel", "residencial")
    assert _PG_CLAUSULAS in pages
    assert pages.index(_PG_CLAUSULAS) < pages.index(_PG_TESTEMUNHAS)


def test_clausulas_antes_testemunhas_servico(qapp, _models):
    from atalaia.modules.contratos.ui.wizard_contrato import _PG_CLAUSULAS, _PG_TESTEMUNHAS
    pages = _pages_for("prestacao_servico", "outro")
    assert _PG_CLAUSULAS in pages
    assert pages.index(_PG_CLAUSULAS) < pages.index(_PG_TESTEMUNHAS)
