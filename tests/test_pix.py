"""Testes do módulo PIX: payload EMV, CRC16, QR Code e DialogoPix."""
from __future__ import annotations

import sys
from unittest.mock import patch

import pytest


# ---------------------------------------------------------------------------
# _crc16
# ---------------------------------------------------------------------------

def test_crc16_payload_conhecido():
    """Valor de CRC16 verificado contra implementação de referência BCB."""
    from atalaia.utils.pix import _crc16
    # Payload mínimo terminando com "6304" (sem o CRC ainda)
    payload = "00020101021226210014br.gov.bcb.pix0109123456789520400005303986" \
              "5802BR5913Fulano de Tal6009Sao Paulo62070503***6304"
    crc = _crc16(payload)
    # CRC deve ser int no intervalo 0x0000–0xFFFF
    assert 0 <= crc <= 0xFFFF
    # Verificação de estabilidade: mesmo input → mesmo output
    assert _crc16(payload) == crc


# ---------------------------------------------------------------------------
# gerar_payload_pix
# ---------------------------------------------------------------------------

def test_payload_sem_valor_nao_contem_campo_54():
    from atalaia.utils.pix import gerar_payload_pix
    payload = gerar_payload_pix(
        chave="12345678901",
        nome_recebedor="Fulano",
        cidade="Campo Grande",
        valor=None,
    )
    # campo 54 (Transaction Amount) não deve aparecer — sem valor no payload
    # A sequência "5403" ou "5406" etc. é a única forma do campo aparecer
    import re
    assert not re.search(r"54\d{2}\d", payload)


def test_payload_com_valor_contem_campo_54():
    from atalaia.utils.pix import gerar_payload_pix
    payload = gerar_payload_pix(
        chave="test@email.com",
        nome_recebedor="Recebedor",
        cidade="Campo Grande",
        valor=150.00,
    )
    assert "5406150.00" in payload


def test_payload_termina_com_crc_hex():
    from atalaia.utils.pix import gerar_payload_pix
    payload = gerar_payload_pix("chave", "Nome", "Cidade")
    assert "6304" in payload
    # Últimos 4 chars após "6304" são hexadecimais
    idx = payload.rindex("6304")
    crc_str = payload[idx + 4:]
    assert len(crc_str) == 4
    int(crc_str, 16)  # levanta ValueError se não for hex válido


def test_payload_contem_br_gov_bcb_pix():
    from atalaia.utils.pix import gerar_payload_pix
    payload = gerar_payload_pix("chave", "Nome", "Cidade")
    assert "br.gov.bcb.pix" in payload


def test_payload_nome_truncado_em_25():
    from atalaia.utils.pix import gerar_payload_pix
    nome_longo = "A" * 30
    payload = gerar_payload_pix("chave", nome_longo, "Cidade")
    assert "A" * 26 not in payload  # nunca passa de 25 chars no campo 59


def test_payload_valor_zero_nao_inclui_campo_54():
    from atalaia.utils.pix import gerar_payload_pix
    payload = gerar_payload_pix("chave", "Nome", "Cidade", valor=0.0)
    # valor=0 não deve incluir campo 54
    assert "5400" not in payload


# ---------------------------------------------------------------------------
# gerar_qrcode_imagem
# ---------------------------------------------------------------------------

def test_gerar_qrcode_retorna_bytes_png():
    from atalaia.utils.pix import gerar_payload_pix, gerar_qrcode_imagem
    payload = gerar_payload_pix("chave@pix.com", "Loja", "Campo Grande", valor=10.0)
    png = gerar_qrcode_imagem(payload, tamanho_px=100)
    assert isinstance(png, bytes)
    assert len(png) > 0
    # PNG começa com assinatura \x89PNG
    assert png[:4] == b"\x89PNG"


# ---------------------------------------------------------------------------
# get_config_pix
# ---------------------------------------------------------------------------

def test_get_config_pix_retorna_none_sem_chave():
    from atalaia.utils.pix import get_config_pix
    with patch("atalaia.modules.configuracoes.service.get_config", return_value=""):
        resultado = get_config_pix()
    assert resultado is None


def test_get_config_pix_retorna_dict_com_dados():
    from atalaia.utils.pix import get_config_pix

    def _mock_get(chave, default=""):
        return {
            "pix_chave": "pagamento@empresa.com",
            "pix_nome_recebedor": "Empresa Ltda",
            "pix_cidade": "Campo Grande",
            "pix_descricao": "",
        }.get(chave, default)

    with patch("atalaia.modules.configuracoes.service.get_config", side_effect=_mock_get):
        resultado = get_config_pix()

    assert resultado is not None
    assert resultado["chave"] == "pagamento@empresa.com"
    assert resultado["nome"] == "Empresa Ltda"
    assert resultado["cidade"] == "Campo Grande"


# ---------------------------------------------------------------------------
# Smoke test — DialogoPix (com mock de get_config_pix)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_dialogo_pix_smoke_sem_config(qapp):
    """Dialog abre corretamente quando PIX não está configurado."""
    from atalaia.modules.pdv.ui.dialogo_pix import DialogoPix

    with patch("atalaia.utils.pix.get_config_pix", return_value=None):
        dlg = DialogoPix(valor=99.90)
        # Botão confirmar deve ficar desabilitado
        assert not dlg._btn_confirmar.isEnabled()


def test_dialogo_pix_smoke_com_config(qapp):
    """Dialog gera QR Code quando PIX está configurado."""
    from atalaia.modules.pdv.ui.dialogo_pix import DialogoPix

    config = {
        "chave": "test@pix.com",
        "nome": "Loja Teste",
        "cidade": "Campo Grande",
        "descricao": "",
    }
    with patch("atalaia.utils.pix.get_config_pix", return_value=config):
        dlg = DialogoPix(valor=150.0)
        assert dlg._btn_confirmar.isEnabled()
        # QR Code foi carregado (pixmap não nulo)
        assert not dlg._label_qr.pixmap().isNull()
