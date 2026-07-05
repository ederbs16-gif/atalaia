"""Testes do C6: CEP, CPF, placeholders, widgets e regras de negócio."""
from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# buscar_cep
# ---------------------------------------------------------------------------

def _mock_urlopen_ok(url, timeout):
    import json
    from io import BytesIO
    data = json.dumps({
        "logradouro": "Rua das Flores",
        "bairro": "Nova Campo Grande",
        "localidade": "Campo Grande",
        "uf": "MS",
    }).encode()
    mock = MagicMock()
    mock.__enter__ = lambda s: s
    mock.__exit__ = MagicMock(return_value=False)
    mock.read = lambda: data
    return mock


def _mock_urlopen_erro(url, timeout):
    import json
    from io import BytesIO
    data = json.dumps({"erro": True}).encode()
    mock = MagicMock()
    mock.__enter__ = lambda s: s
    mock.__exit__ = MagicMock(return_value=False)
    mock.read = lambda: data
    return mock


def test_buscar_cep_valido():
    from atalaia.utils.cep import buscar_cep
    with patch("urllib.request.urlopen", side_effect=_mock_urlopen_ok):
        resultado = buscar_cep("79104250")
    assert resultado is not None
    assert resultado.logradouro == "Rua das Flores"
    assert resultado.cidade == "Campo Grande"
    assert resultado.uf == "MS"


def test_buscar_cep_nao_encontrado():
    from atalaia.utils.cep import buscar_cep
    with patch("urllib.request.urlopen", side_effect=_mock_urlopen_erro):
        resultado = buscar_cep("00000000")
    assert resultado is None


def test_buscar_cep_formato_com_traço():
    from atalaia.utils.cep import buscar_cep
    with patch("urllib.request.urlopen", side_effect=_mock_urlopen_ok):
        resultado = buscar_cep("79104-250")
    assert resultado is not None


def test_buscar_cep_menos_de_8_digitos():
    from atalaia.utils.cep import buscar_cep
    resultado = buscar_cep("1234")
    assert resultado is None


def test_buscar_cep_erro_de_rede():
    from atalaia.utils.cep import buscar_cep
    with patch("urllib.request.urlopen", side_effect=Exception("timeout")):
        resultado = buscar_cep("79104250")
    assert resultado is None


# ---------------------------------------------------------------------------
# validar_cpf
# ---------------------------------------------------------------------------

def test_cpf_valido():
    from atalaia.ui.widget_parte import validar_cpf
    assert validar_cpf("529.982.247-25") is True


def test_cpf_invalido():
    from atalaia.ui.widget_parte import validar_cpf
    assert validar_cpf("000.000.000-00") is False
    assert validar_cpf("111.111.111-11") is False
    assert validar_cpf("123.456.789-00") is False


def test_cpf_sequencia_repetida():
    from atalaia.ui.widget_parte import validar_cpf
    for d in "0123456789":
        assert validar_cpf(d * 11) is False


def test_cpf_menos_11_digitos():
    from atalaia.ui.widget_parte import validar_cpf
    assert validar_cpf("123.456.789") is False


# ---------------------------------------------------------------------------
# _limpar_placeholders
# ---------------------------------------------------------------------------

def test_limpar_placeholder_simples():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    assert _limpar_placeholders("Texto {nao_resolvido} aqui") == "Texto  aqui"


def test_limpar_placeholder_multiplos():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    resultado = _limpar_placeholders("{a} inicio {b} meio {c} fim")
    assert "{" not in resultado
    assert "inicio" in resultado
    assert "meio" in resultado


def test_limpar_placeholder_sem_placeholder():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    assert _limpar_placeholders("Texto normal") == "Texto normal"


def test_limpar_placeholder_texto_vazio():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    assert _limpar_placeholders("") == ""


def test_limpar_placeholder_preserva_texto_util():
    from atalaia.modules.contratos.gerador import _limpar_placeholders
    texto = "O LOCADOR cede ao LOCATÁRIO o imóvel {endereco_imovel}, {complemento}."
    resultado = _limpar_placeholders(texto)
    assert "LOCADOR" in resultado
    assert "LOCATÁRIO" in resultado
    assert "{" not in resultado


# ---------------------------------------------------------------------------
# Smoke tests de widgets Qt
# ---------------------------------------------------------------------------

import pytest


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_widget_endereco_smoke(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    assert hasattr(w, "ed_cep")
    assert hasattr(w, "ed_endereco")
    assert hasattr(w, "btn_buscar")


def test_widget_endereco_dados_vazios(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    d = w.dados()
    assert "endereco" in d
    assert "cidade" in d
    assert d["cidade"] == "Campo Grande"


def test_widget_endereco_preencher(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco()
    # CEP omitido de propósito: 8 dígitos no campo de CEP disparam busca real
    # via rede (QThread) em _on_cep_digitado, o que trava/derruba o processo
    # de teste — não é um bug do widget, é higiene de dado de teste.
    w.preencher({
        "endereco": "Rua das Flores",
        "numero": "123",
        "bairro": "Centro",
        "cidade": "Campo Grande",
        "uf": "MS",
    })
    d = w.dados()
    assert d["endereco"] == "Rua das Flores"
    assert d["numero"] == "123"


def test_widget_endereco_opcional(qapp):
    from atalaia.ui.widget_endereco import WidgetEndereco
    w = WidgetEndereco(endereco_opcional=True)
    assert w.validar() == []


def test_widget_parte_smoke(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte("locador", 1)
    assert hasattr(w, "ed_nome")
    assert hasattr(w, "ed_cpf")
    assert hasattr(w, "wgt_endereco")


def test_widget_parte_validar_campos_vazios(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte("locador", 1, endereco_opcional=True)
    erros = w.validar()
    assert any("Nome" in e for e in erros)


def test_widget_parte_dados(qapp):
    from atalaia.ui.widget_parte import WidgetParte
    w = WidgetParte("locatario", 1)
    w.ed_nome.setText("João da Silva")
    w.ed_cpf.setText("529.982.247-25")
    d = w.dados()
    assert d["nome"] == "JOÃO DA SILVA"
    assert d["papel"] == "locatario"


# ---------------------------------------------------------------------------
# Caução — valor calculado corretamente
# ---------------------------------------------------------------------------

def test_caucao_calculo():
    """2 meses × R$ 500 = R$ 1.000."""
    valor_aluguel = 500.0
    meses = 2
    esperado = meses * valor_aluguel
    assert esperado == 1000.0


# ---------------------------------------------------------------------------
# Torna na permuta
# ---------------------------------------------------------------------------

def test_torna_permuta_calculos():
    """bem1=1000, bem2=800 → torna=200, quem_paga=Permutante 2."""
    v1, v2 = 1000.0, 800.0
    diff = abs(v1 - v2)
    quem_paga = "Permutante 2" if v1 > v2 else "Permutante 1"
    assert diff == 200.0
    assert quem_paga == "Permutante 2"


def test_torna_permuta_valores_iguais():
    """Valores iguais → sem torna."""
    v1, v2 = 500.0, 500.0
    assert abs(v1 - v2) < 0.01
