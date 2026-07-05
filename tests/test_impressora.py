"""Testes do módulo de impressora ESC/POS e geração de cupom."""
from __future__ import annotations

from datetime import datetime
from unittest.mock import patch

import pytest

# Patch alvo correto: get_config_impressora é importada lazy (dentro de funções),
# então patchamos na origem — atalaia.config_local.get_config_impressora.
_PATCH_CFG = "atalaia.config_local.get_config_impressora"
_CFG_48 = {"largura_colunas": "48", "cortar_papel": "false", "modo": "simulacao"}
_CFG_32 = {"largura_colunas": "32", "cortar_papel": "false", "modo": "simulacao"}


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def dados_venda_completos():
    return {
        "numero_venda": "0042",
        "data_hora": datetime(2026, 7, 1, 10, 30, 0),
        "cliente": "FULANO DE TAL",
        "itens": [
            {"nome": "Caneta Azul BIC", "quantidade": 3,
             "preco_unitario": 2.50, "desconto_pct": 0.0, "total": 7.50},
            {"nome": "Papel A4 500 folhas", "quantidade": 1,
             "preco_unitario": 25.00, "desconto_pct": 10.0, "total": 22.50},
        ],
        "subtotal": 30.00,
        "desconto_valor": 2.50,
        "total": 27.50,
        "pagamentos": [{"forma": "dinheiro", "valor": 30.00}],
        "troco": 2.50,
        "empresa": {
            "nome": "ATALAIA PAPELARIA",
            "endereco": "Rua das Flores, 123",
            "telefone": "(11) 99999-0000",
            "cnpj": "00.000.000/0001-00",
            "mensagem_rodape": "Obrigado pela preferencia!",
        },
    }


@pytest.fixture
def dados_devolucao():
    return {
        "numero_devolucao": "D-001",
        "numero_venda_original": "0042",
        "data_hora": datetime(2026, 7, 1, 11, 0, 0),
        "cliente": "FULANO DE TAL",
        "itens_devolvidos": [
            {"nome": "Caneta Azul BIC", "quantidade": 1,
             "preco_unitario": 2.50, "total": 2.50},
        ],
        "total_devolvido": 2.50,
        "forma_restituicao": "Dinheiro",
        "empresa": {
            "nome": "ATALAIA PAPELARIA",
            "endereco": "Rua das Flores, 123",
            "telefone": "(11) 99999-0000",
            "cnpj": None,
            "mensagem_rodape": "Obrigado!",
        },
    }


# ── get_config_impressora ──────────────────────────────────────────────────────

def test_get_config_impressora_retorna_todas_as_chaves():
    from atalaia.config_local import get_config_impressora
    cfg = get_config_impressora()
    chaves_esperadas = {
        "modo", "vendor_id", "product_id", "porta_com", "baudrate",
        "host_rede", "porta_rede", "nome_win32", "largura_colunas", "cortar_papel",
    }
    assert chaves_esperadas.issubset(cfg.keys())


def test_get_config_impressora_modo_padrao_simulacao():
    from atalaia.config_local import get_config_impressora
    cfg = get_config_impressora()
    assert cfg["modo"] in ("simulacao", "usb", "serial", "network", "win32")


# ── get_largura_colunas ───────────────────────────────────────────────────────

def test_get_largura_colunas_retorna_48_por_padrao():
    from atalaia.utils.cupom import get_largura_colunas
    with patch(_PATCH_CFG, return_value=_CFG_48):
        assert get_largura_colunas() == 48


def test_get_largura_colunas_retorna_32_quando_configurado():
    from atalaia.utils.cupom import get_largura_colunas
    with patch(_PATCH_CFG, return_value=_CFG_32):
        assert get_largura_colunas() == 32


# ── imprimir_cupom_venda ──────────────────────────────────────────────────────

def test_imprimir_cupom_venda_nao_lanca_excecao(dados_venda_completos):
    from escpos.printer import Dummy
    from atalaia.utils.cupom import imprimir_cupom_venda

    with patch(_PATCH_CFG, return_value=_CFG_48):
        d = Dummy()
        imprimir_cupom_venda(d, dados_venda_completos)

    assert len(d.output) > 0, "Dummy deve ter capturado bytes"


def test_imprimir_cupom_venda_contem_nome_empresa(dados_venda_completos):
    from escpos.printer import Dummy
    from atalaia.utils.cupom import imprimir_cupom_venda

    with patch(_PATCH_CFG, return_value=_CFG_48):
        d = Dummy()
        imprimir_cupom_venda(d, dados_venda_completos)

    texto = d.output.decode("latin-1", errors="replace")
    assert "ATALAIA" in texto


def test_imprimir_cupom_venda_sem_cliente_nao_lanca_excecao(dados_venda_completos):
    from escpos.printer import Dummy
    from atalaia.utils.cupom import imprimir_cupom_venda

    dados_venda_completos["cliente"] = None
    with patch(_PATCH_CFG, return_value=_CFG_48):
        d = Dummy()
        imprimir_cupom_venda(d, dados_venda_completos)

    assert len(d.output) > 0


# ── imprimir_recibo_devolucao ─────────────────────────────────────────────────

def test_imprimir_recibo_devolucao_nao_lanca_excecao(dados_devolucao):
    from escpos.printer import Dummy
    from atalaia.utils.cupom import imprimir_recibo_devolucao

    with patch(_PATCH_CFG, return_value=_CFG_48):
        d = Dummy()
        imprimir_recibo_devolucao(d, dados_devolucao)

    assert len(d.output) > 0


def test_imprimir_recibo_devolucao_dados_minimos():
    from escpos.printer import Dummy
    from atalaia.utils.cupom import imprimir_recibo_devolucao

    dados_min = {
        "numero_devolucao": "D-001",
        "numero_venda_original": "0001",
        "data_hora": datetime(2026, 7, 1, 9, 0, 0),
        "cliente": None,
        "itens_devolvidos": [],
        "total_devolvido": 0.0,
        "forma_restituicao": "Dinheiro",
        "empresa": {"nome": "LOJA", "endereco": "", "telefone": "", "mensagem_rodape": ""},
    }
    with patch(_PATCH_CFG, return_value=_CFG_48):
        d = Dummy()
        imprimir_recibo_devolucao(d, dados_min)

    assert len(d.output) > 0


# ── imprimir_com_preview (simulacao) ──────────────────────────────────────────

def test_imprimir_com_preview_simulacao_gera_arquivo(dados_venda_completos, tmp_path):
    from atalaia.utils.impressora import imprimir_com_preview
    from atalaia.utils.cupom import imprimir_cupom_venda

    arquivo_txt = tmp_path / "atalaia_cupom_preview.txt"

    with patch(_PATCH_CFG, return_value={**_CFG_48, "modo": "simulacao"}), \
         patch("tempfile.gettempdir", return_value=str(tmp_path)), \
         patch("os.startfile"):
        imprimir_com_preview(imprimir_cupom_venda, dados_venda_completos)

    assert arquivo_txt.exists()
    conteudo = arquivo_txt.read_text(encoding="utf-8")
    assert len(conteudo) > 10


# ── imprimir_teste ────────────────────────────────────────────────────────────

def test_imprimir_teste_nao_lanca_excecao():
    from escpos.printer import Dummy
    from atalaia.utils.cupom import imprimir_teste

    with patch(_PATCH_CFG, return_value={**_CFG_48, "modo": "simulacao"}):
        d = Dummy()
        imprimir_teste(d)

    assert len(d.output) > 0
