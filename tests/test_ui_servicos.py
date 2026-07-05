"""Smoke tests da UI do módulo Serviços."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture(autouse=True)
def patch_servicos(monkeypatch):
    """Isola chamadas ao banco e ao filesystem nos testes de UI."""
    import atalaia.modules.servicos.service as svc
    monkeypatch.setattr(svc, "listar_documentos", lambda limite=100: [])
    monkeypatch.setattr(svc, "proximo_numero_recibo", lambda: 1)


def test_smoke_tela_servicos(qtbot):
    from atalaia.modules.servicos.ui.tela_servicos import TelaServicos
    w = TelaServicos()
    qtbot.addWidget(w)
    assert w is not None


def test_smoke_wizard_curriculo_basico_tem_5_paginas(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import WizardCurriculo
    wiz = WizardCurriculo("basico")
    qtbot.addWidget(wiz)
    assert len(wiz.pageIds()) == 5


def test_smoke_wizard_curriculo_lattes_tem_10_paginas(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import WizardCurriculo
    wiz = WizardCurriculo("lattes")
    qtbot.addWidget(wiz)
    assert len(wiz.pageIds()) == 10


def test_smoke_dialogo_recibo_instancia(qtbot, monkeypatch):
    # Patch dos helpers que tentam acessar o banco
    import atalaia.modules.servicos.ui.dialogo_recibo as mod
    monkeypatch.setattr(mod, "_listar_clientes", lambda: [
        (1, "Cliente Teste A"),
        (2, "Cliente Teste B"),
    ])
    monkeypatch.setattr(mod, "_obter_nome_empresa", lambda: "Atalaia")
    monkeypatch.setattr(mod, "_obter_cnpj_empresa", lambda: "00.000.000/0001-00")
    monkeypatch.setattr(mod, "_obter_endereco_empresa", lambda: "Rua Teste, 1")

    from atalaia.modules.servicos.ui.dialogo_recibo import DialogoRecibo
    dlg = DialogoRecibo()
    qtbot.addWidget(dlg)
    assert dlg is not None
    # Combo deve ter: 1 item "manual" + 2 clientes = 3
    assert dlg._combo_cliente.count() == 3


# ── testes do botão "Abrir DOCX" ─────────────────────────────────────────────

def _doc_mock(caminho_docx: str):
    """Cria um DocumentoGerado fake com o caminho informado."""
    doc = MagicMock()
    doc.caminho_docx = caminho_docx
    doc.caminho_pdf  = None
    return doc


def test_abrir_docx_arquivo_existe(qtbot, monkeypatch, tmp_path):
    """Quando o .docx existe, abrir_arquivo deve ser chamado."""
    import atalaia.modules.servicos.ui.tela_servicos as mod

    fake_docx = tmp_path / "arquivo.docx"
    fake_docx.write_bytes(b"PK")
    doc = _doc_mock(str(fake_docx))
    monkeypatch.setattr(mod.service, "listar_documentos", lambda limite=100: [doc])

    chamadas = []
    monkeypatch.setattr(mod, "abrir_arquivo", lambda p: chamadas.append(str(p)))

    from atalaia.modules.servicos.ui.tela_servicos import TelaServicos
    w = TelaServicos()
    qtbot.addWidget(w)

    idx = w._modelo.index(0, 0)
    w._tabela.setCurrentIndex(idx)

    w._abrir_selecionado("docx")
    assert len(chamadas) == 1


def test_wizard_cidade_e_nacionalidade_padrao(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import PaginaDadosPessoais
    pg = PaginaDadosPessoais()
    qtbot.addWidget(pg)
    pg.initializePage()
    assert pg._cidade.text() == "Campo Grande – MS"
    assert pg._nacionalidade.text() == "Brasileira"


def test_wizard_initializePage_nao_sobrescreve_valores_existentes(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import PaginaDadosPessoais
    pg = PaginaDadosPessoais()
    qtbot.addWidget(pg)
    pg._cidade.setText("Outro Lugar – SP")
    pg._nacionalidade.setText("Estrangeiro")
    pg.initializePage()
    assert pg._cidade.text() == "Outro Lugar – SP"
    assert pg._nacionalidade.text() == "Estrangeiro"


def test_wizard_checkbox_padrao_marcada_retorna_texto_padrao(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import PaginaObjetivo
    pg = PaginaObjetivo()
    qtbot.addWidget(pg)
    assert pg._check_padrao.isChecked()
    dados = pg.dados()
    assert dados["objetivo"] == PaginaObjetivo.TEXTO_PADRAO


def test_wizard_checkbox_desmarcada_permite_texto_livre(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import PaginaObjetivo
    pg = PaginaObjetivo()
    qtbot.addWidget(pg)
    pg._check_padrao.setChecked(False)
    assert pg._objetivo.isEnabled()
    pg._objetivo.setPlainText("Meu objetivo personalizado")
    dados = pg.dados()
    assert dados["objetivo"] == "Meu objetivo personalizado"


def test_wizard_estado_civil_e_combobox(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import PaginaDadosPessoais
    from PySide6.QtWidgets import QComboBox
    pg = PaginaDadosPessoais()
    qtbot.addWidget(pg)
    assert isinstance(pg._estado_civil, QComboBox)
    assert pg._estado_civil.count() == 6
    assert pg._estado_civil.currentText() == "Solteiro(a)"


def test_wizard_preenche_nome_via_dados_iniciais(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import WizardCurriculo, PaginaDadosPessoais
    wiz = WizardCurriculo("basico", dados_iniciais={"nome": "MARIA SILVA"})
    qtbot.addWidget(wiz)
    pg = wiz.page(WizardCurriculo.PG_DADOS)
    pg.initializePage()
    assert pg._nome.text() == "MARIA SILVA"


def test_set_dados_grupo_experiencia(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import _GrupoExperiencia
    grp = _GrupoExperiencia(1)
    qtbot.addWidget(grp)
    grp.set_dados({
        "empresa": "ACME Ltda",
        "cargo": "Desenvolvedor",
        "periodo": "2020–2024",
        "cidade_empresa": "Campo Grande/MS",
        "descricao": "Desenvolvimento de sistemas.",
    })
    assert grp._empresa.text() == "ACME Ltda"
    assert grp._cargo.text() == "Desenvolvedor"
    assert grp._periodo.text() == "2020–2024"
    assert grp._descricao.toPlainText() == "Desenvolvimento de sistemas."


def test_set_dados_linha_formacao(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import _LinhaFormacao
    linha = _LinhaFormacao()
    qtbot.addWidget(linha)
    linha.set_dados({
        "grau": "Ensino Médio Completo",
        "curso": "Geral",
        "escola": "Escola Estadual",
        "ano_conclusao": "2015",
    })
    assert linha._grau.currentText() == "Ensino Médio Completo"
    assert linha._escola.text() == "Escola Estadual"
    assert linha._ano.date().year() == 2015


def test_wizard_com_experiencias_iniciais_preenche_blocos(qtbot):
    from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import WizardCurriculo, PaginaExperiencias, _GrupoExperiencia
    exps = [
        {"empresa": "Empresa A", "cargo": "Analista", "periodo": "2020–2022",
         "cidade_empresa": "", "descricao": "Análise de dados."},
        {"empresa": "Empresa B", "cargo": "Gerente", "periodo": "2022–2024",
         "cidade_empresa": "", "descricao": "Gestão de equipe."},
    ]
    wiz = WizardCurriculo("basico", dados_iniciais={"experiencias": exps})
    qtbot.addWidget(wiz)
    pg: PaginaExperiencias = wiz.page(WizardCurriculo.PG_EXPERIENCIA)
    pg.initializePage()
    grupos = [
        pg._lay.itemAt(i).widget()
        for i in range(pg._lay.count())
        if isinstance(pg._lay.itemAt(i).widget(), _GrupoExperiencia)
    ]
    assert len(grupos) == 2
    assert grupos[0]._empresa.text() == "Empresa A"
    assert grupos[1]._cargo.text() == "Gerente"


def test_abrir_docx_arquivo_ausente(qtbot, monkeypatch):
    """Quando o .docx não existe, deve exibir QMessageBox.warning."""
    import atalaia.modules.servicos.ui.tela_servicos as mod

    doc = _doc_mock("/fake/path/nao_existe.docx")
    monkeypatch.setattr(mod.service, "listar_documentos", lambda limite=100: [doc])

    avisos = []
    monkeypatch.setattr(
        "PySide6.QtWidgets.QMessageBox.warning",
        lambda *a, **kw: avisos.append(True) or 0,
    )

    from atalaia.modules.servicos.ui.tela_servicos import TelaServicos
    w = TelaServicos()
    qtbot.addWidget(w)

    idx = w._modelo.index(0, 0)
    w._tabela.setCurrentIndex(idx)

    w._abrir_selecionado("docx")
    assert len(avisos) == 1
