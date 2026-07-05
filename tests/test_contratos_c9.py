"""Testes do C9: cláusulas locacao_todos/todos, _formatar_comodos,
_qualificar_papel (singular/plural/ambos residentes) e _endereco_resumido."""
from __future__ import annotations

from types import SimpleNamespace

import pytest


# ---------------------------------------------------------------------------
# listar_clausulas — locacao_todos / todos
# ---------------------------------------------------------------------------

def _seed():
    from atalaia.modules.contratos.seed_clausulas import _seed as _seed_clausulas
    _seed_clausulas()


class TestListarClausulasAbrangentes:
    @pytest.fixture(autouse=True)
    def rodar_seed(self):
        _seed()

    def test_locacao_residencial_inclui_locacao_todos_e_todos(self):
        from atalaia.modules.contratos import service
        resultado_residencial = service.listar_clausulas("locacao_residencial")
        resultado_locacao_todos = service.listar_clausulas("locacao_todos")
        resultado_todos = service.listar_clausulas("todos")

        titulos_residencial = {c.titulo for c in resultado_residencial}
        for c in resultado_locacao_todos:
            assert c.titulo in titulos_residencial
        for c in resultado_todos:
            assert c.titulo in titulos_residencial

    def test_locacao_comercial_inclui_locacao_todos(self):
        from atalaia.modules.contratos import service
        resultado = service.listar_clausulas("locacao_comercial")
        resultado_locacao_todos = service.listar_clausulas("locacao_todos")
        titulos = {c.titulo for c in resultado}
        for c in resultado_locacao_todos:
            assert c.titulo in titulos

    def test_venda_imovel_nao_inclui_locacao_todos(self):
        from atalaia.modules.contratos import service
        resultado = service.listar_clausulas("venda_imovel")
        tipos = {c.tipo_contrato for c in resultado}
        assert "locacao_todos" not in tipos


# ---------------------------------------------------------------------------
# _formatar_comodos
# ---------------------------------------------------------------------------

def test_formatar_comodos_completo():
    from atalaia.modules.contratos.ui.pagina_clausulas import _formatar_comodos
    comodos = {
        "quartos": 2, "salas": 1, "cozinha": True, "banheiros": 2,
        "area_servico": True, "area_gourmet": False, "garagem": True,
        "quintal": True, "comodos_desc": "varanda gourmet",
    }
    resultado = _formatar_comodos(comodos)
    assert "2 quartos" in resultado
    assert "1 sala" in resultado
    assert "cozinha" in resultado
    assert "2 banheiros" in resultado
    assert "área de serviço" in resultado
    assert "garagem" in resultado
    assert "quintal" in resultado
    assert "varanda gourmet" in resultado
    assert "área gourmet" not in resultado


def test_formatar_comodos_parcial():
    from atalaia.modules.contratos.ui.pagina_clausulas import _formatar_comodos
    comodos = {"quartos": 1, "cozinha": True}
    resultado = _formatar_comodos(comodos)
    assert resultado == "1 quarto, cozinha"


def test_formatar_comodos_vazio():
    from atalaia.modules.contratos.ui.pagina_clausulas import _formatar_comodos
    assert _formatar_comodos({}) == ""


def test_formatar_comodos_singular_plural():
    from atalaia.modules.contratos.ui.pagina_clausulas import _formatar_comodos
    assert "1 quarto" in _formatar_comodos({"quartos": 1})
    assert "3 quartos" in _formatar_comodos({"quartos": 3})
    assert "1 banheiro" in _formatar_comodos({"banheiros": 1})
    assert "2 banheiros" in _formatar_comodos({"banheiros": 2})


# ---------------------------------------------------------------------------
# _qualificar_papel / _qualificar_pessoa
# ---------------------------------------------------------------------------

def _pessoa(**kwargs) -> SimpleNamespace:
    base = dict(
        nome="João da Silva", nacionalidade="Brasileira", estado_civil="Solteiro(a)",
        profissao="Comerciante", rg="123456", orgao_emissor_rg="SSP/MS",
        cpf="12345678901", endereco="Rua das Flores", numero_end="100",
        bairro="Centro", cidade="Campo Grande", uf="MS",
    )
    base.update(kwargs)
    return SimpleNamespace(**base)


def test_qualificar_papel_uma_pessoa_singular():
    from atalaia.modules.contratos.gerador import _qualificar_papel
    texto = _qualificar_papel("locador", [_pessoa()])
    assert texto.startswith("LOCADOR:")
    assert "JOÃO DA SILVA" in texto


def test_qualificar_papel_duas_pessoas_plural():
    from atalaia.modules.contratos.gerador import _qualificar_papel
    p1 = _pessoa(nome="João da Silva", endereco="Rua A", bairro="Bairro1")
    p2 = _pessoa(nome="Maria Souza", endereco="Rua B", bairro="Bairro2")
    texto = _qualificar_papel("locador", [p1, p2])
    assert texto.startswith("LOCADORES:")
    assert "JOÃO DA SILVA" in texto
    assert "MARIA SOUZA" in texto


def test_qualificar_papel_ambos_residentes_endereco_igual():
    from atalaia.modules.contratos.gerador import _qualificar_papel
    p1 = _pessoa(nome="João da Silva")
    p2 = _pessoa(nome="Maria Souza")
    texto = _qualificar_papel("locatario", [p1, p2])
    assert "ambos residentes e domiciliados em" in texto
    # Endereço não deve aparecer duplicado por pessoa quando comum
    assert texto.count("Rua das Flores") == 1


def test_qualificar_papel_enderecos_diferentes_sem_ambos_residentes():
    from atalaia.modules.contratos.gerador import _qualificar_papel
    p1 = _pessoa(nome="João da Silva", endereco="Rua A")
    p2 = _pessoa(nome="Maria Souza", endereco="Rua B")
    texto = _qualificar_papel("locatario", [p1, p2])
    assert "ambos residentes" not in texto


# ---------------------------------------------------------------------------
# _endereco_resumido
# ---------------------------------------------------------------------------

def test_endereco_resumido_com_objeto_mockado():
    from atalaia.modules.contratos.gerador import _endereco_resumido
    p = _pessoa()
    resumo = _endereco_resumido(p)
    assert "Rua das Flores" in resumo
    assert "nº 100" in resumo
    assert "Centro" in resumo
    assert "Campo Grande" in resumo
    assert "MS" in resumo


def test_endereco_resumido_sem_endereco():
    from atalaia.modules.contratos.gerador import _endereco_resumido
    p = _pessoa(endereco="")
    assert _endereco_resumido(p) == ""


# ---------------------------------------------------------------------------
# _ordem_papeis
# ---------------------------------------------------------------------------

def test_ordem_papeis_locacao():
    from atalaia.modules.contratos.gerador import _ordem_papeis
    assert _ordem_papeis("locacao_residencial") == ["locador", "locatario", "fiador"]


def test_ordem_papeis_venda():
    from atalaia.modules.contratos.gerador import _ordem_papeis
    assert _ordem_papeis("venda_imovel") == ["vendedor", "comprador"]


def test_ordem_papeis_tipo_desconhecido():
    from atalaia.modules.contratos.gerador import _ordem_papeis
    assert _ordem_papeis("tipo_inexistente") == []


# ---------------------------------------------------------------------------
# WidgetParte.dados_endereco
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def qapp():
    import sys
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_widget_parte_dados_endereco(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte(papel="locador", ordem=1)
    # CEP omitido de propósito: 8 dígitos no campo de CEP disparam busca real
    # via rede (QThread) em WidgetEndereco._on_cep_digitado, indesejado em teste.
    w.wgt_endereco.preencher({
        "endereco": "Rua X", "numero": "10", "bairro": "Bairro Y",
        "cidade": "Campo Grande", "uf": "MS",
    })
    d = w.dados_endereco()
    assert d["endereco"] == "Rua X"
    assert d["numero_end"] == "10"
    assert d["bairro"] == "Bairro Y"
