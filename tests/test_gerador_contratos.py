"""Testes do gerador de DOCX para contratos."""
from __future__ import annotations

import json
import tempfile
from datetime import date
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Utilitários do gerador
# ---------------------------------------------------------------------------

def test_numero_romano_basicos():
    from atalaia.modules.contratos.gerador import numero_romano
    assert numero_romano(1) == "I"
    assert numero_romano(2) == "II"
    assert numero_romano(3) == "III"
    assert numero_romano(4) == "IV"
    assert numero_romano(5) == "V"
    assert numero_romano(9) == "IX"
    assert numero_romano(10) == "X"
    assert numero_romano(14) == "XIV"
    assert numero_romano(20) == "XX"


def test_numero_romano_sequencia():
    from atalaia.modules.contratos.gerador import numero_romano
    esperados = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
                 "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"]
    for n, esp in enumerate(esperados, start=1):
        assert numero_romano(n) == esp, f"numero_romano({n}) = {numero_romano(n)!r}, esperado {esp!r}"


def test_numero_ordinal():
    from atalaia.modules.contratos.gerador import _numero_ordinal
    assert _numero_ordinal(1) == "1ª"
    assert _numero_ordinal(2) == "2ª"
    assert _numero_ordinal(10) == "10ª"
    assert _numero_ordinal(21) == "21ª"
    assert _numero_ordinal(25) == "25ª"


def test_data_por_extenso():
    from atalaia.modules.contratos.gerador import data_por_extenso
    assert data_por_extenso(date(2026, 6, 28)) == "28 de junho de 2026"
    assert data_por_extenso(date(2025, 1, 1)) == "1 de janeiro de 2025"
    assert data_por_extenso(date(2026, 12, 31)) == "31 de dezembro de 2026"
    assert data_por_extenso(date(2026, 3, 15)) == "15 de março de 2026"


def test_formatar_cpf_completo():
    from atalaia.modules.contratos.gerador import formatar_cpf
    assert formatar_cpf("12345678901") == "123.456.789-01"


def test_formatar_cpf_ja_formatado():
    from atalaia.modules.contratos.gerador import formatar_cpf
    assert formatar_cpf("123.456.789-01") == "123.456.789-01"


def test_formatar_cpf_vazio():
    from atalaia.modules.contratos.gerador import formatar_cpf
    assert formatar_cpf("") == ""


def test_formatar_moeda():
    from atalaia.modules.contratos.gerador import formatar_moeda
    assert formatar_moeda(1234.50) == "R$ 1.234,50"
    assert formatar_moeda(0) == "R$ 0,00"
    assert formatar_moeda(1000000) == "R$ 1.000.000,00"


# ---------------------------------------------------------------------------
# Inferência de gênero
# ---------------------------------------------------------------------------

def test_inferir_genero_feminino_nome_comum():
    from atalaia.modules.contratos.gerador import _inferir_genero_pelo_nome
    assert _inferir_genero_pelo_nome("Maria Silva") == "F"
    assert _inferir_genero_pelo_nome("Ana Lima") == "F"
    assert _inferir_genero_pelo_nome("Juliana") == "F"


def test_inferir_genero_masculino_nome_comum():
    from atalaia.modules.contratos.gerador import _inferir_genero_pelo_nome
    assert _inferir_genero_pelo_nome("João Pereira") == "M"
    assert _inferir_genero_pelo_nome("Carlos") == "M"
    assert _inferir_genero_pelo_nome("Pedro") == "M"


def test_inferir_genero_terminacao_a():
    from atalaia.modules.contratos.gerador import _inferir_genero_pelo_nome
    # Nomes terminados em 'a' tendem a ser femininos
    resultado = _inferir_genero_pelo_nome("Roberta Santos")
    assert resultado == "F"


def test_inferir_genero_inconclusivo():
    from atalaia.modules.contratos.gerador import _inferir_genero_pelo_nome
    resultado = _inferir_genero_pelo_nome("Xyz Foo")
    # Não deve lançar exceção; retorna None ou uma string
    assert resultado in ("F", "M", None)


# ---------------------------------------------------------------------------
# gerar_docx_contrato — testes com mock do contrato
# ---------------------------------------------------------------------------

def _mock_parte(papel, ordem, nome, rg="", cpf="", cidade="Campo Grande", uf="MS",
                estado_civil="Solteiro(a)", nacionalidade="Brasileira", profissao=""):
    class _P:
        pass
    p = _P()
    p.papel = papel
    p.ordem = ordem
    p.nome = nome
    p.rg = rg
    p.cpf = cpf
    p.orgao_emissor_rg = "SSP/MS"
    p.cidade = cidade
    p.uf = uf
    p.estado_civil = estado_civil
    p.nacionalidade = nacionalidade
    p.profissao = profissao
    p.endereco = "Rua das Flores"
    p.numero_end = "123"
    p.bairro = "Centro"
    p.cep = "79000-000"
    p.cliente_id = None
    return p


def _mock_clausula(titulo, conteudo, ordem=1):
    class _C:
        pass
    c = _C()
    c.titulo = titulo
    c.conteudo_final = conteudo
    c.ordem = ordem
    return c


def _mock_contrato(tipo="locacao_residencial", subtipo=None):
    class _C:
        pass
    c = _C()
    c.tipo = tipo
    c.subtipo = subtipo
    c.numero = "2026/001"
    c.data_contrato = date(2026, 6, 28)
    c.dados_objeto = json.dumps({
        "endereco": "Rua das Acácias",
        "numero": "500",
        "bairro": "Jardim",
        "cidade": "Campo Grande",
        "uf": "MS",
    })
    c.dados_negocio = json.dumps({
        "valor_total": 1500.00,
        "forma_pagamento": "avista",
    })
    c.partes = [
        _mock_parte("locador", 1, "João da Silva", rg="111111", cpf="12345678901"),
        _mock_parte("locatario", 1, "Maria Oliveira", rg="222222", cpf="98765432100"),
    ]
    c.clausulas = [
        _mock_clausula("OBJETO", "O imóvel objeto deste contrato está localizado na Rua das Acácias.", 1),
        _mock_clausula("PRAZO", "O prazo de locação é de 12 meses.", 2),
        _mock_clausula("PAGAMENTO", "O aluguel mensal é de R$ 1.500,00.", 3),
    ]
    c.testemunhas = []
    return c


def test_gerar_docx_locacao_residencial():
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document

    contrato = _mock_contrato("locacao_residencial")
    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "contrato_teste.docx"
        resultado = gerar_docx_contrato(contrato, caminho_destino=destino)

        assert resultado.exists()
        assert resultado.suffix == ".docx"

        # Verificar conteúdo
        doc = Document(str(resultado))
        texto_completo = "\n".join(p.text for p in doc.paragraphs)

        assert "LOCAÇÃO" in texto_completo.upper()
        assert "JOÃO DA SILVA" in texto_completo.upper()
        assert "MARIA OLIVEIRA" in texto_completo.upper()
        assert "OBJETO" in texto_completo.upper()
        assert "PRAZO" in texto_completo.upper()
        assert "junho de 2026" in texto_completo


def test_gerar_docx_com_dois_locadores():
    """Qualificação com 2 pessoas: verificar plural e conector."""
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document

    contrato = _mock_contrato("locacao_residencial")
    contrato.partes = [
        _mock_parte("locador", 1, "João da Silva", estado_civil="Casado(a)"),
        _mock_parte("locador", 2, "Maria da Silva", estado_civil="Casado(a)"),
        _mock_parte("locatario", 1, "Pedro Costa"),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "contrato_casal.docx"
        resultado = gerar_docx_contrato(contrato, caminho_destino=destino)

        doc = Document(str(resultado))
        texto = "\n".join(p.text for p in doc.paragraphs)

        assert "LOCADORES" in texto.upper()
        assert "JOÃO DA SILVA" in texto.upper()
        assert "MARIA DA SILVA" in texto.upper()


def test_gerar_docx_venda_imovel():
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document

    contrato = _mock_contrato("venda_imovel", "residencial")
    contrato.partes = [
        _mock_parte("vendedor", 1, "Carlos Mendes"),
        _mock_parte("comprador", 1, "Ana Souza"),
    ]
    contrato.clausulas = [
        _mock_clausula("OBJETO", "O imóvel objeto deste contrato.", 1),
        _mock_clausula("PREÇO", "O preço total é R$ 200.000,00.", 2),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "contrato_venda.docx"
        resultado = gerar_docx_contrato(contrato, caminho_destino=destino)

        doc = Document(str(resultado))
        texto = "\n".join(p.text for p in doc.paragraphs)

        assert "COMPRA E VENDA" in texto.upper()
        assert "VENDEDOR" in texto.upper()
        assert "COMPRADOR" in texto.upper()
        assert "CARLOS MENDES" in texto.upper()


def test_gerar_docx_com_testemunhas():
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document

    contrato = _mock_contrato()

    class _T:
        nome = "Testemunha Um"
        rg = "333333"
        cpf = "11111111111"
        ordem = 1

    contrato.testemunhas = [_T()]

    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "contrato_test.docx"
        resultado = gerar_docx_contrato(contrato, caminho_destino=destino)

        doc = Document(str(resultado))
        texto = "\n".join(p.text for p in doc.paragraphs)

        assert "TESTEMUNHAS" in texto.upper()
        assert "Testemunha Um" in texto


def test_gerar_docx_clausulas_numeradas():
    """Verifica que as cláusulas são numeradas sequencialmente."""
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document

    contrato = _mock_contrato()
    contrato.clausulas = [
        _mock_clausula("OBJETO", "Texto 1.", 1),
        _mock_clausula("PRAZO", "Texto 2.", 2),
        _mock_clausula("PAGAMENTO", "Texto 3.", 3),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "contrato_num.docx"
        resultado = gerar_docx_contrato(contrato, caminho_destino=destino)

        doc = Document(str(resultado))
        texto = "\n".join(p.text for p in doc.paragraphs)

        assert "1ª" in texto
        assert "2ª" in texto
        assert "3ª" in texto


def test_gerar_docx_prestacao_servico():
    from atalaia.modules.contratos.gerador import gerar_docx_contrato
    from docx import Document

    contrato = _mock_contrato("prestacao_servico", "obra")
    contrato.partes = [
        _mock_parte("contratante", 1, "Empresa ABC"),
        _mock_parte("contratado", 1, "Construções XYZ"),
    ]
    contrato.clausulas = [_mock_clausula("OBJETO", "Execução de obra.", 1)]

    with tempfile.TemporaryDirectory() as tmpdir:
        destino = Path(tmpdir) / "contrato_servico.docx"
        resultado = gerar_docx_contrato(contrato, caminho_destino=destino)

        doc = Document(str(resultado))
        texto = "\n".join(p.text for p in doc.paragraphs)

        assert "PRESTAÇÃO DE SERVIÇOS" in texto.upper()
        assert "CONTRATANTE" in texto.upper()
        assert "CONTRATADO" in texto.upper()


# ---------------------------------------------------------------------------
# Estrutura de diretórios
# ---------------------------------------------------------------------------

def test_estrutura_inclui_servicos():
    from atalaia.utils.diretorios import ESTRUTURA_DOCS
    assert "servicos" in ESTRUTURA_DOCS["contratos"]


def test_criar_estrutura_inclui_servicos():
    from atalaia.utils.diretorios import criar_estrutura, verificar_estrutura
    with tempfile.TemporaryDirectory() as tmpdir:
        ok, erros = criar_estrutura(tmpdir)
        assert ok, f"Erros: {erros}"
        status = verificar_estrutura(tmpdir)
        assert status.get("contratos/servicos") is True


# ---------------------------------------------------------------------------
# TelaContratos — smoke com botão Gerar Documento
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def qapp():
    import sys
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_tela_contratos_tem_botao_gerar(qapp):
    import atalaia.db.models  # noqa: F401
    from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
    tela = TelaContratos()
    assert hasattr(tela, "btn_gerar")
    assert not tela.btn_gerar.isEnabled()
