"""Testes para src/atalaia/utils/documentos.py e renderização de templates."""
from __future__ import annotations

import sys
import types
import zipfile
from pathlib import Path

import pytest


# ── Helpers de mock ───────────────────────────────────────────────────────────

def _fake_pythoncom(calls: list) -> types.ModuleType:
    m = types.ModuleType("pythoncom")
    m.CoInitialize   = lambda: calls.append("init")
    m.CoUninitialize = lambda: calls.append("uninit")
    return m


def _fake_docx2pdf_ok() -> types.ModuleType:
    m = types.ModuleType("docx2pdf")
    def _convert(src, dst):
        Path(dst).write_bytes(b"%PDF-1.4")
    m.convert = _convert
    return m


def _fake_docx2pdf_fail() -> types.ModuleType:
    m = types.ModuleType("docx2pdf")
    def _convert(src, dst):
        raise OSError("Word não disponível")
    m.convert = _convert
    return m


# ── Testes de docx_para_pdf ───────────────────────────────────────────────────

def test_arquivo_inexistente_lanca_file_not_found(tmp_path):
    from atalaia.utils.documentos import docx_para_pdf
    with pytest.raises(FileNotFoundError):
        docx_para_pdf(tmp_path / "nao_existe.docx")


def test_conversao_bem_sucedida_retorna_path_pdf(tmp_path, monkeypatch):
    calls: list = []
    monkeypatch.setitem(sys.modules, "pythoncom", _fake_pythoncom(calls))
    monkeypatch.setitem(sys.modules, "docx2pdf", _fake_docx2pdf_ok())

    docx = tmp_path / "doc.docx"
    docx.write_bytes(b"PK fake")

    from atalaia.utils.documentos import docx_para_pdf
    resultado = docx_para_pdf(docx)

    assert resultado == docx.with_suffix(".pdf")
    assert resultado.exists()


def test_conversao_lanca_runtime_error_em_falha(tmp_path, monkeypatch):
    calls: list = []
    monkeypatch.setitem(sys.modules, "pythoncom", _fake_pythoncom(calls))
    monkeypatch.setitem(sys.modules, "docx2pdf", _fake_docx2pdf_fail())

    docx = tmp_path / "doc.docx"
    docx.write_bytes(b"PK fake")

    from atalaia.utils.documentos import docx_para_pdf
    with pytest.raises(RuntimeError, match="Falha ao converter"):
        docx_para_pdf(docx)


def test_com_apartment_inicializado_em_conversao_bem_sucedida(tmp_path, monkeypatch):
    """CoInitialize deve ser chamado antes da conversão e CoUninitialize depois."""
    calls: list = []
    monkeypatch.setitem(sys.modules, "pythoncom", _fake_pythoncom(calls))
    monkeypatch.setitem(sys.modules, "docx2pdf", _fake_docx2pdf_ok())

    docx = tmp_path / "doc.docx"
    docx.write_bytes(b"PK fake")

    from atalaia.utils.documentos import docx_para_pdf
    docx_para_pdf(docx)

    assert calls == ["init", "uninit"], f"Sequência COM incorreta: {calls}"


def test_com_uninitializa_mesmo_em_excecao(tmp_path, monkeypatch):
    """CoUninitialize deve ser chamado no finally, mesmo quando a conversão falha."""
    calls: list = []
    monkeypatch.setitem(sys.modules, "pythoncom", _fake_pythoncom(calls))
    monkeypatch.setitem(sys.modules, "docx2pdf", _fake_docx2pdf_fail())

    docx = tmp_path / "doc.docx"
    docx.write_bytes(b"PK fake")

    from atalaia.utils.documentos import docx_para_pdf
    with pytest.raises(RuntimeError):
        docx_para_pdf(docx)

    assert "uninit" in calls, "CoUninitialize não foi chamado após falha"
    assert calls.index("init") < calls.index("uninit")


# ── Testes de renderização dos novos templates ────────────────────────────────

def _dados_basico_3() -> dict:
    return {
        "nome": "JOÃO SILVA",
        "data_nascimento": "01/01/1990",
        "estado_civil": "Solteiro",
        "nacionalidade": "Brasileiro",
        "endereco": "Rua das Flores",
        "numero": "123",
        "bairro": "Centro",
        "cidade": "São Paulo/SP",
        "telefone": "(11) 99999-9999",
        "escolaridade": "Ensino Médio Completo",
        "empresa_1": "Empresa Alpha",
        "cargo_1": "Auxiliar Administrativo",
        "periodo_1": "2020–2022",
        "empresa_2": "Empresa Beta",
        "cargo_2": "Assistente",
        "periodo_2": "2022–2024",
        "outras_experiencias": "Voluntariado em ONG",
        "habilidades": "Excel avançado, Word",
        "atitudes": "Proativo, comunicativo",
        "objetivo": "Crescer profissionalmente na área",
        "disponibilidade": "Imediata para todos os períodos",
        # campos dos templates antigos (não devem causar erro)
        "formacoes": [],
        "experiencias": [],
        "info_adicionais": "",
    }


def _dados_avancado_2() -> dict:
    return {
        "nome": "MARIA SANTOS",
        "email": "maria@exemplo.com",
        "telefone": "(21) 98888-7777",
        "endereco": "Av. Brasil",
        "numero": "500",
        "bairro": "Jardins",
        "cidade": "Rio de Janeiro/RJ",
        "nacionalidade": "Brasileira",
        "resumo": "Profissional com 5 anos de experiência em gestão.",
        "escolaridade": "Ensino Superior Completo – Bacharelado",
        "curso": "Administração de Empresas",
        "periodo_formacao": "02/2015–12/2019",
        "cargo_1": "Gerente Comercial",
        "periodo_emprego_1": "Jan/2020–Atual",
        "empresa_1": "Empresa X",
        "cidade_empresa_1": "Rio de Janeiro/RJ",
        "descricao_1": "Gestão de equipe de 10 pessoas.",
        "cargo_2": "Analista",
        "periodo_emprego_2": "Mar/2017–Dez/2019",
        "empresa_2": "Empresa Y",
        "cidade_empresa_2": "São Paulo/SP",
        "descricao_2": "Análise de dados e relatórios.",
        "cargo_3": "",
        "periodo_emprego_3": "",
        "empresa_3": "",
        "cidade_empresa_3": "",
        "descricao_3": "",
        "habilidades": "Excel, Python, Liderança",
        "atitudes": "Determinada, organizada",
        "disponibilidade": "Imediata",
        # campos dos templates antigos
        "formacoes": [],
        "experiencias": [],
        "info_adicionais": "",
        "objetivo": "",
    }


def _sem_variaveis_residuais(caminho_docx: Path) -> bool:
    """Verifica que não há {{ }} no XML do documento gerado."""
    with zipfile.ZipFile(caminho_docx) as z:
        content = z.read("word/document.xml").decode("utf-8", errors="replace")
    return "{{" not in content and "}}" not in content


def test_renderizacao_curriculo_basico_3_sem_variaveis_residuais(tmp_path):
    from atalaia.modules.servicos.utils import renderizar_template

    caminho = renderizar_template("curriculo_basico_3.docx", _dados_basico_3(), tmp_path)
    assert caminho.exists(), "Arquivo DOCX não foi gerado"
    assert _sem_variaveis_residuais(caminho), "Variáveis {{ }} residuais no DOCX gerado"


def test_renderizacao_curriculo_avancado_2_sem_variaveis_residuais(tmp_path):
    from atalaia.modules.servicos.utils import renderizar_template

    caminho = renderizar_template("curriculo_avancado_2.docx", _dados_avancado_2(), tmp_path)
    assert caminho.exists(), "Arquivo DOCX não foi gerado"
    assert _sem_variaveis_residuais(caminho), "Variáveis {{ }} residuais no DOCX gerado"
