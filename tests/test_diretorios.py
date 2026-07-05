"""Testes para atalaia.utils.diretorios."""
from __future__ import annotations

import pytest
from pathlib import Path

from atalaia.utils.diretorios import (
    criar_estrutura,
    verificar_estrutura,
    pasta_para_tipo,
    _listar_caminhos,
    ESTRUTURA_DOCS,
)

# Todos os caminhos esperados na estrutura
_CAMINHOS_ESPERADOS = _listar_caminhos(ESTRUTURA_DOCS)


# ── criar_estrutura ───────────────────────────────────────────────────────────

def test_criar_estrutura_cria_todos_os_diretorios(tmp_path: Path):
    ok, erros = criar_estrutura(tmp_path)
    assert ok is True
    assert erros == []
    for caminho in _CAMINHOS_ESPERADOS:
        assert (tmp_path / caminho).is_dir(), f"Diretório ausente: {caminho}"


def test_criar_estrutura_idempotente(tmp_path: Path):
    criar_estrutura(tmp_path)
    ok, erros = criar_estrutura(tmp_path)  # segunda chamada
    assert ok is True
    assert erros == []


def test_criar_estrutura_com_string(tmp_path: Path):
    ok, erros = criar_estrutura(str(tmp_path))
    assert ok is True


def test_criar_estrutura_retorna_falso_em_erro(tmp_path: Path):
    # Cria um arquivo onde deveria ir um diretório para forçar falha
    bloqueador = tmp_path / "curriculos"
    bloqueador.write_text("bloqueado")
    ok, erros = criar_estrutura(tmp_path)
    assert ok is False
    assert any("curriculos" in e for e in erros)


# ── verificar_estrutura ───────────────────────────────────────────────────────

def test_verificar_estrutura_antes_de_criar(tmp_path: Path):
    resultado = verificar_estrutura(tmp_path)
    assert isinstance(resultado, dict)
    assert all(v is False for v in resultado.values())


def test_verificar_estrutura_apos_criar(tmp_path: Path):
    criar_estrutura(tmp_path)
    resultado = verificar_estrutura(tmp_path)
    assert all(v is True for v in resultado.values()), (
        "Alguns diretórios não foram encontrados: "
        + str([k for k, v in resultado.items() if not v])
    )


def test_verificar_estrutura_cobre_todos_os_caminhos(tmp_path: Path):
    resultado = verificar_estrutura(tmp_path)
    assert set(resultado.keys()) == set(_CAMINHOS_ESPERADOS)


# ── pasta_para_tipo ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("tipo, esperado", [
    ("curriculo",         "curriculos"),
    ("recibo",            "recibos"),
    ("contrato_locacao",  "contratos/locacao"),
    ("contrato_casa_apt", "contratos/compra_venda/casa_apt"),
    ("contrato_terreno",  "contratos/compra_venda/terreno"),
    ("contrato_comodato", "contratos/compra_venda/comodato"),
    ("contrato_veiculo",  "contratos/compra_venda/veiculos"),
    ("declaracao",        "declaracoes"),
    ("procuracao",        "procuracao"),
])
def test_pasta_para_tipo(tipo: str, esperado: str):
    assert pasta_para_tipo(tipo) == esperado


def test_pasta_para_tipo_invalido_levanta_valueerror():
    with pytest.raises(ValueError, match="desconhecido"):
        pasta_para_tipo("tipo_que_nao_existe")
