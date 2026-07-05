"""Testes do C10: recuperação completa de dados na edição + alinhamento justificado."""
from __future__ import annotations

import json
import sys
import tempfile
from datetime import date
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture(autouse=False)
def _models():
    import atalaia.db.models  # noqa: F401


def _seed():
    from atalaia.modules.contratos.seed_clausulas import _seed as _seed_clausulas
    _seed_clausulas()


# ---------------------------------------------------------------------------
# CORREÇÃO 1 — WidgetEndereco.preencher mapeia numero_end → numero
# ---------------------------------------------------------------------------

def test_widget_endereco_preencher_aceita_numero_end(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    # CEP omitido de propósito: 8 dígitos no campo de CEP disparam busca real
    # via rede (QThread) em _on_cep_digitado, o que não deve rodar em teste.
    w.preencher({
        "endereco": "Rua das Flores", "numero_end": "321",
        "bairro": "Centro", "cidade": "Campo Grande", "uf": "MS",
    })
    assert w.ed_numero.text() == "321"


def test_widget_endereco_preencher_prioriza_numero_sobre_numero_end(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    w.preencher({"endereco": "Rua X", "numero": "10", "numero_end": "99"})
    assert w.ed_numero.text() == "10"


# ---------------------------------------------------------------------------
# CORREÇÃO 2 — PaginaDadosImovel.preencher restaura cômodos e áreas
# ---------------------------------------------------------------------------

def test_pagina_dados_imovel_preencher_comodos_round_trip(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import PaginaDadosImovel
    pg = PaginaDadosImovel(tipo="locacao_residencial", subtipo=None)
    original = {
        # CEP omitido: 8 dígitos disparam busca real via rede (QThread) em
        # WidgetEndereco, indesejado em teste.
        "endereco": "Rua das Acácias", "numero": "500", "bairro": "Jardim",
        "cidade": "Campo Grande", "uf": "MS",
        "tipo_imovel": "Apartamento",
        "quartos": 3, "salas": 2, "cozinha": False, "banheiros": 2,
        "area_servico": True, "area_gourmet": True, "garagem": True,
        "quintal": False, "comodos_desc": "varanda gourmet",
    }
    pg.preencher(original)
    resultado = pg.dados()
    for chave in ("endereco", "numero", "bairro", "cidade", "uf", "tipo_imovel",
                  "quartos", "salas", "cozinha", "banheiros", "area_servico",
                  "area_gourmet", "garagem", "quintal", "comodos_desc"):
        assert resultado[chave] == original[chave], f"{chave}: {resultado[chave]!r} != {original[chave]!r}"


def test_pagina_dados_imovel_preencher_areas_venda(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import PaginaDadosImovel
    pg = PaginaDadosImovel(tipo="venda_imovel", subtipo="residencial")
    original = {
        "endereco": "Rua Y", "numero": "1", "bairro": "B", "cidade": "Campo Grande", "uf": "MS",
        "tipo_imovel": "Casa", "matricula": "12345", "cartorio": "1º Cartório",
        "inscricao_municipal": "999", "area_construida": 120.5, "area_terreno": 300.0,
        "debitos": "IPTU em aberto",
    }
    pg.preencher(original)
    resultado = pg.dados()
    assert resultado["matricula"] == "12345"
    assert resultado["cartorio"] == "1º Cartório"
    assert resultado["inscricao_municipal"] == "999"
    assert resultado["area_construida"] == 120.5
    assert resultado["area_terreno"] == 300.0
    assert resultado["debitos"] == "IPTU em aberto"


# ---------------------------------------------------------------------------
# CORREÇÃO 3 — PaginaDadosNegocio.preencher restaura valor/caução/multa/datas
# ---------------------------------------------------------------------------

def test_pagina_dados_negocio_preencher_locacao_round_trip(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import PaginaDadosNegocio
    pg = PaginaDadosNegocio(tipo="locacao_residencial")
    original = {
        "valor_total": 2500.0,
        "dia_venc_aluguel": 15,
        "data_inicio": "01/03/2026",
        "data_termino": "01/03/2027",
        "prazo_meses": 12,
        "indice_reajuste": "IPCA",
        "instrumento": "Boleto",
        "caucao_meses": 3,
        "multa_meses": 2,
    }
    pg.preencher(original)
    resultado = pg.dados()

    assert resultado["valor_total"] == 2500.0
    assert resultado["dia_venc_aluguel"] == 15
    assert resultado["data_inicio"] == "01/03/2026"
    assert resultado["prazo_meses"] == 12
    assert resultado["indice_reajuste"] == "IPCA"
    assert resultado["instrumento"] == "Boleto"
    assert resultado["caucao_meses"] == 3
    assert resultado["multa_meses"] == 2
    # Caução recalculada com base no valor restaurado, não no padrão
    assert resultado["caucao"] == 3 * 2500.0


def test_pagina_dados_negocio_preencher_nao_sobrescreve_data_termino(qapp):
    """data_termino salva deve prevalecer sobre o recálculo automático via prazo."""
    from atalaia.modules.contratos.ui.wizard_contrato import PaginaDadosNegocio
    pg = PaginaDadosNegocio(tipo="locacao_residencial")
    # data_termino "torta" que NÃO bateria com o recálculo automático
    # (início + prazo normalmente cairia em 01/03/2027, aqui salvamos outra data)
    pg.preencher({
        "valor_total": 1000.0,
        "data_inicio": "01/03/2026",
        "prazo_meses": 12,
        "data_termino": "15/03/2027",
        "caucao_meses": 0,
        "multa_meses": 3,
    })
    resultado = pg.dados()
    assert resultado["data_termino"] == "15/03/2027"
    # Prazo também deve permanecer o salvo, não recalculado a partir do término
    assert resultado["prazo_meses"] == 12


def test_pagina_dados_negocio_preencher_venda_avista(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import PaginaDadosNegocio
    pg = PaginaDadosNegocio(tipo="venda_imovel")
    pg.preencher({"valor_total": 300000.0, "forma_pagamento": "avista", "instrumento": "TED/DOC"})
    resultado = pg.dados()
    assert resultado["valor_total"] == 300000.0
    assert resultado["forma_pagamento"] == "avista"
    assert resultado["instrumento"] == "TED/DOC"


def test_pagina_dados_negocio_preencher_venda_parcelado(qapp):
    from atalaia.modules.contratos.ui.wizard_contrato import PaginaDadosNegocio
    pg = PaginaDadosNegocio(tipo="venda_imovel")
    pg.preencher({
        "valor_total": 50000.0, "forma_pagamento": "parcelado",
        "valor_parcela": 1000.0, "qtd_parcelas": 50, "dia_vencimento": 5,
        "instrumento_parcela": "PIX",
    })
    resultado = pg.dados()
    assert resultado["forma_pagamento"] == "parcelado"
    assert resultado["valor_parcela"] == 1000.0
    assert resultado["qtd_parcelas"] == 50
    assert resultado["dia_vencimento"] == 5
    assert resultado["instrumento_parcela"] == "PIX"


# ---------------------------------------------------------------------------
# CORREÇÃO 4/5 — PaginaClausulas.preencher restaura seleção e parâmetros
# ---------------------------------------------------------------------------

def test_pagina_clausulas_aplicar_restauracao_marca_opcionais(qapp, _models):
    """Cláusulas opcionais salvas devem voltar marcadas; as não salvas, desmarcadas."""
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    _seed()
    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(11)  # _PG_CLAUSULAS
    pg._substituicoes = {}
    pg._carregar_clausulas()

    opcionais = [wc for wc in pg._widgets if not wc.eh_obrigatoria()]
    assert opcionais, "Esperava ao menos uma cláusula opcional para testar"
    titulo_marcar = opcionais[0].titulo()

    class _CC:
        pass
    cc = _CC()
    cc.titulo = titulo_marcar
    cc.conteudo_final = "Texto customizado salvo no contrato."
    cc.parametros_valores = None

    class _Contrato:
        pass
    contrato = _Contrato()
    contrato.clausulas = [cc]

    pg._aplicar_restauracao(contrato)

    widget = pg._widgets_por_titulo[titulo_marcar.upper()]
    assert widget.marcada()
    assert widget.texto_final() == "Texto customizado salvo no contrato."
    # As demais opcionais não salvas devem ficar desmarcadas
    for wc in opcionais[1:]:
        assert not wc.marcada()


def test_pagina_clausulas_restaura_parametros_via_json(qapp, _models):
    """Com parametros_valores salvo, os campos de parâmetro são repopulados
    e o texto final é recalculado a partir deles (não do texto salvo bruto)."""
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    _seed()
    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(11)
    pg._substituicoes = {}
    pg._carregar_clausulas()

    from PySide6.QtWidgets import QLineEdit, QComboBox

    # Procurar um campo de parâmetro do tipo texto (QLineEdit), que é o caso
    # mais simples de validar via setText/text() round-trip.
    widget = None
    chave = field = None
    for wc in pg._widgets:
        for c, f in getattr(wc, "_params_fields", []):
            if isinstance(f, QLineEdit):
                widget, chave, field = wc, c, f
                break
        if widget:
            break
    if widget is None:
        pytest.skip("Nenhuma cláusula seed com parâmetro de texto para testar este cenário")

    class _CC:
        pass
    cc = _CC()
    cc.titulo = widget.titulo()
    cc.conteudo_final = "texto antigo irrelevante"
    valor_teste = "ValorDeTeste"
    cc.parametros_valores = json.dumps({chave: valor_teste})

    class _Contrato:
        pass
    contrato = _Contrato()
    contrato.clausulas = [cc]

    pg._aplicar_restauracao(contrato)

    assert widget.marcada()
    assert field.text() == valor_teste


def test_pagina_clausulas_recria_clausula_personalizada(qapp, _models):
    """Cláusula custom (clausula_id None) sem widget correspondente deve ser recriada."""
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    _seed()
    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(11)
    pg._substituicoes = {}
    pg._carregar_clausulas()

    class _CC:
        pass
    cc = _CC()
    cc.titulo = "CLÁUSULA EXTRA DO OPERADOR"
    cc.conteudo_final = "Texto livre adicionado pelo operador."
    cc.parametros_valores = None

    class _Contrato:
        pass
    contrato = _Contrato()
    contrato.clausulas = [cc]

    qtd_antes = len(pg._widgets)
    pg._aplicar_restauracao(contrato)
    assert len(pg._widgets) == qtd_antes + 1
    widget = pg._widgets_por_titulo["CLÁUSULA EXTRA DO OPERADOR"]
    assert widget.marcada()
    assert widget.texto_final() == "Texto livre adicionado pelo operador."


def test_pagina_clausulas_dados_inclui_parametros_valores(qapp, _models):
    from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
    _seed()
    w = WizardContrato(tipo="locacao_residencial", subtipo=None)
    pg = w.page(11)
    pg._substituicoes = {}
    pg._carregar_clausulas()

    com_parametros = [wc for wc in pg._widgets if getattr(wc, "_params_fields", None)]
    if not com_parametros:
        pytest.skip("Nenhuma cláusula seed com parâmetros para testar este cenário")
    widget = com_parametros[0]
    widget._selector.setChecked(True)
    chave, field = widget._params_fields[0]
    if hasattr(field, "setText"):
        field.setText("abc123")

    dados = pg.dados()
    item = next(d for d in dados if d["titulo"] == widget.titulo())
    assert item["parametros_valores"] is not None
    valores = json.loads(item["parametros_valores"])
    assert chave in valores


# ---------------------------------------------------------------------------
# CORREÇÃO 6 — Alinhamento justificado no documento gerado
# ---------------------------------------------------------------------------

def _mock_parte(papel, ordem, nome):
    class _P:
        pass
    p = _P()
    p.papel, p.ordem, p.nome = papel, ordem, nome
    p.rg = p.cpf = ""
    p.orgao_emissor_rg = "SSP/MS"
    p.cidade, p.uf = "Campo Grande", "MS"
    p.estado_civil, p.nacionalidade, p.profissao = "Solteiro(a)", "Brasileira", ""
    p.endereco, p.numero_end, p.bairro = "Rua das Flores", "123", "Centro"
    p.cep, p.cliente_id = "79000-000", None
    return p


def _mock_clausula(titulo, conteudo, ordem=1):
    class _C:
        pass
    c = _C()
    c.titulo, c.conteudo_final, c.ordem = titulo, conteudo, ordem
    return c


def _mock_contrato():
    class _C:
        pass
    c = _C()
    c.tipo, c.subtipo = "locacao_residencial", None
    c.numero = "2026/099"
    c.data_contrato = date(2026, 6, 30)
    c.dados_objeto = json.dumps({"endereco": "Rua Y", "numero": "1"})
    c.dados_negocio = json.dumps({"valor_total": 1000.0})
    c.partes = [_mock_parte("locador", 1, "João"), _mock_parte("locatario", 1, "Maria")]
    c.clausulas = [_mock_clausula("OBJETO", "Texto da cláusula de objeto do contrato.", 1)]
    c.testemunhas = []
    return c


def test_qualificacao_e_clausula_justificadas():
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    contrato = _mock_contrato()
    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "c10.docx"
        gerar_docx_contrato(contrato, caminho_destino=destino)
        doc = Document(str(destino))

        p_qual = next(p for p in doc.paragraphs if "JOÃO" in p.text.upper())
        assert p_qual.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY

        p_clausula = next(p for p in doc.paragraphs if "Texto da cláusula de objeto" in p.text)
        assert p_clausula.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY


def test_titulo_permanece_centralizado():
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    contrato = _mock_contrato()
    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "c10_titulo.docx"
        gerar_docx_contrato(contrato, caminho_destino=destino)
        doc = Document(str(destino))
        titulo = doc.paragraphs[0]
        assert titulo.alignment == WD_ALIGN_PARAGRAPH.CENTER
