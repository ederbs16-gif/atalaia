"""Testes unitários da lógica de filtro de documentos em tela_servicos."""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest

from atalaia.modules.servicos.ui.tela_servicos import (
    _normalizar,
    _data_dentro_periodo,
    _nome_doc,
    _tipo_display,
)
from atalaia.db.models.documento_gerado import TipoDocumentoEnum


# ── _normalizar ───────────────────────────────────────────────────────────────

def test_normalizar_remove_acentos():
    assert _normalizar("João") == "joao"
    assert _normalizar("Ação") == "acao"
    assert _normalizar("Ângela") == "angela"


def test_normalizar_casefolding():
    assert _normalizar("SILVA") == "silva"
    assert _normalizar("Silva") == _normalizar("silva")


def test_normalizar_string_vazia():
    assert _normalizar("") == ""


# ── _data_dentro_periodo ──────────────────────────────────────────────────────

HOJE = date(2026, 6, 27)


@pytest.mark.parametrize("data_doc, periodo, esperado", [
    # Qualquer período — sempre True
    (date(2020, 1, 1), "Qualquer período", True),
    # Hoje
    (HOJE, "Hoje", True),
    (HOJE - timedelta(days=1), "Hoje", False),
    # Últimos 7 dias
    (HOJE - timedelta(days=7), "Últimos 7 dias", True),
    (HOJE - timedelta(days=8), "Últimos 7 dias", False),
    # Últimos 30 dias
    (HOJE - timedelta(days=30), "Últimos 30 dias", True),
    (HOJE - timedelta(days=31), "Últimos 30 dias", False),
    # Últimos 3 meses
    (HOJE - timedelta(days=90), "Últimos 3 meses", True),
    (HOJE - timedelta(days=91), "Últimos 3 meses", False),
    # Este ano
    (date(2026, 1, 1), "Este ano", True),
    (date(2025, 12, 31), "Este ano", False),
    # Período desconhecido — True por padrão
    (HOJE, "Período desconhecido", True),
])
def test_data_dentro_periodo(data_doc, periodo, esperado):
    assert _data_dentro_periodo(data_doc, periodo, HOJE) == esperado


# ── _nome_doc ─────────────────────────────────────────────────────────────────

def _doc_mock(dados_json: str | None, tipo=TipoDocumentoEnum.curriculo):
    doc = MagicMock()
    doc.dados_json = dados_json
    doc.tipo = tipo
    return doc


def test_nome_doc_curriculo():
    doc = _doc_mock('{"nome": "JOÃO SILVA", "objetivo": "..."}')
    assert _nome_doc(doc) == "JOÃO SILVA"


def test_nome_doc_recibo():
    doc = _doc_mock('{"nome_cliente": "Maria Santos"}', TipoDocumentoEnum.recibo)
    assert _nome_doc(doc) == "Maria Santos"


def test_nome_doc_json_invalido():
    doc = _doc_mock("nao é json")
    assert _nome_doc(doc) == ""


def test_nome_doc_sem_dados():
    doc = _doc_mock(None)
    assert _nome_doc(doc) == ""


# ── _tipo_display ─────────────────────────────────────────────────────────────

def test_tipo_display_curriculo():
    doc = _doc_mock("{}", TipoDocumentoEnum.curriculo)
    assert _tipo_display(doc) == "Currículo"


def test_tipo_display_recibo():
    doc = _doc_mock("{}", TipoDocumentoEnum.recibo)
    assert _tipo_display(doc) == "Recibo"


# ── Lógica de filtro combinada ────────────────────────────────────────────────

def _mock_doc_completo(nome, tipo, dias_atras):
    import json
    chave = "nome" if tipo == TipoDocumentoEnum.curriculo else "nome_cliente"
    doc = MagicMock()
    doc.dados_json = json.dumps({chave: nome})
    doc.tipo = tipo
    doc.criado_em = MagicMock()
    doc.criado_em.date.return_value = HOJE - timedelta(days=dias_atras)
    return doc


def _filtrar(docs, termo="", tipo="Todos os tipos", periodo="Qualquer período"):
    """Replica a lógica de _aplicar_filtros sem instanciar a UI."""
    resultado = []
    for doc in docs:
        if termo and _normalizar(termo) not in _normalizar(_nome_doc(doc)):
            continue
        if tipo != "Todos os tipos" and _tipo_display(doc) != tipo:
            continue
        if doc.criado_em and not _data_dentro_periodo(doc.criado_em.date(), periodo, HOJE):
            continue
        resultado.append(doc)
    return resultado


@pytest.fixture
def cinco_docs():
    return [
        _mock_doc_completo("Ana Souza",   TipoDocumentoEnum.curriculo, 0),   # hoje
        _mock_doc_completo("Bruno Lima",  TipoDocumentoEnum.curriculo, 5),   # últimos 7d
        _mock_doc_completo("Carlos Melo", TipoDocumentoEnum.recibo,    15),  # últimos 30d
        _mock_doc_completo("Diana Reis",  TipoDocumentoEnum.curriculo, 60),  # últimos 3m
        _mock_doc_completo("Eduardo Paz", TipoDocumentoEnum.recibo,    200), # fora dos 3m
    ]


def test_filtro_sem_restricoes_retorna_todos(cinco_docs):
    assert len(_filtrar(cinco_docs)) == 5


def test_filtro_por_nome_case_insensitive(cinco_docs):
    # "Ana Souza" e "Diana Reis" ambos contêm "ana" → 2 resultados
    assert len(_filtrar(cinco_docs, termo="ANA")) == 2
    # "souza" único
    assert len(_filtrar(cinco_docs, termo="SOUZA")) == 1
    assert len(_filtrar(cinco_docs, termo="souza")) == 1


def test_filtro_por_nome_sem_acento(cinco_docs):
    # "Carlos Melo" — buscar sem acento em nome sem acento: apenas garante normalização
    assert len(_filtrar(cinco_docs, termo="carlos")) == 1


def test_filtro_por_tipo_curriculo(cinco_docs):
    resultado = _filtrar(cinco_docs, tipo="Currículo")
    assert len(resultado) == 3
    assert all(_tipo_display(d) == "Currículo" for d in resultado)


def test_filtro_por_tipo_recibo(cinco_docs):
    resultado = _filtrar(cinco_docs, tipo="Recibo")
    assert len(resultado) == 2


def test_filtro_por_tipo_inexistente_retorna_vazio(cinco_docs):
    assert len(_filtrar(cinco_docs, tipo="Contrato")) == 0


def test_filtro_por_data_hoje(cinco_docs):
    assert len(_filtrar(cinco_docs, periodo="Hoje")) == 1


def test_filtro_por_data_ultimos_7_dias(cinco_docs):
    assert len(_filtrar(cinco_docs, periodo="Últimos 7 dias")) == 2


def test_filtro_por_data_ultimos_30_dias(cinco_docs):
    assert len(_filtrar(cinco_docs, periodo="Últimos 30 dias")) == 3


def test_filtro_por_data_ultimos_3_meses(cinco_docs):
    assert len(_filtrar(cinco_docs, periodo="Últimos 3 meses")) == 4


def test_filtro_combinado_tipo_e_data(cinco_docs):
    resultado = _filtrar(cinco_docs, tipo="Currículo", periodo="Últimos 7 dias")
    assert len(resultado) == 2
    assert all(_tipo_display(d) == "Currículo" for d in resultado)


def test_filtro_combinado_nome_tipo_data(cinco_docs):
    resultado = _filtrar(cinco_docs, termo="bruno", tipo="Currículo", periodo="Últimos 7 dias")
    assert len(resultado) == 1
    assert _nome_doc(resultado[0]) == "Bruno Lima"


def test_filtro_nome_sem_match_retorna_vazio(cinco_docs):
    assert len(_filtrar(cinco_docs, termo="Zé Ninguém")) == 0
