from __future__ import annotations

import pytest


def _importar():
    from atalaia.utils.pdf_relatorio import (
        gerar_pdf_relatorio,
        matplotlib_para_bytes,
        _secao_tabela,
        _get_styles,
    )
    return gerar_pdf_relatorio, matplotlib_para_bytes, _secao_tabela, _get_styles


def test_gerar_pdf_tabela_bytes_validos():
    gerar_pdf_relatorio, _, _, _ = _importar()
    secoes = [{
        "tipo": "tabela",
        "titulo": "Teste",
        "colunas": ["A", "B"],
        "dados": [["x", "y"], ["1", "2"]],
    }]
    pdf = gerar_pdf_relatorio("Título", "01/01/2026 a 31/01/2026", secoes)
    assert isinstance(pdf, bytes)
    assert pdf[:4] == b"%PDF"


def test_gerar_pdf_nao_vazio():
    gerar_pdf_relatorio, _, _, _ = _importar()
    pdf = gerar_pdf_relatorio("Relatório Vazio", "2026", [])
    assert len(pdf) > 1000


def test_gerar_pdf_kpis():
    gerar_pdf_relatorio, _, _, _ = _importar()
    secoes = [{
        "tipo": "kpis",
        "itens": [
            {"label": "Total", "valor": "42"},
            {"label": "Valor", "valor": "R$ 100,00"},
        ],
    }]
    pdf = gerar_pdf_relatorio("KPIs", "2026", secoes)
    assert pdf[:4] == b"%PDF"


def test_secao_tabela_dados_vazios():
    _, _, _secao_tabela, _get_styles = _importar()
    styles = _get_styles()
    resultado = _secao_tabela(
        {"titulo": "Vazio", "colunas": ["A", "B"], "dados": []},
        styles,
    )
    # Deve retornar lista com título + mensagem "Sem dados"
    assert len(resultado) >= 1
    textos = [str(e) for e in resultado]
    assert any("Sem dados" in t for t in textos)


def test_matplotlib_para_bytes():
    _, matplotlib_para_bytes, _, _ = _importar()
    try:
        from matplotlib.figure import Figure
    except ImportError:
        pytest.skip("matplotlib não instalado")

    fig = Figure()
    ax = fig.add_subplot(111)
    ax.plot([1, 2, 3], [4, 5, 6])
    resultado = matplotlib_para_bytes(fig)
    assert isinstance(resultado, bytes)
    # PNG começa com assinatura \x89PNG
    assert resultado[:4] == b"\x89PNG"


def test_gerar_pdf_salva_em_disco(tmp_path):
    gerar_pdf_relatorio, _, _, _ = _importar()
    dest = tmp_path / "relatorio.pdf"
    pdf = gerar_pdf_relatorio("Disco", "2026", [], caminho_saida=dest)
    assert dest.exists()
    assert dest.read_bytes() == pdf
    assert pdf[:4] == b"%PDF"
