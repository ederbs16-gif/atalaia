from __future__ import annotations


def _tlv(id: str, value: str) -> str:
    return f"{id}{len(value):02d}{value}"


def _crc16(payload: str) -> int:
    """CRC16-CCITT (polinômio 0x1021, valor inicial 0xFFFF)."""
    crc = 0xFFFF
    for char in payload:
        crc ^= ord(char) << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc


def gerar_payload_pix(
    chave: str,
    nome_recebedor: str,
    cidade: str,
    valor: float | None = None,
    descricao: str = "",
) -> str:
    """Gera payload EMV Pix com CRC16. valor=None para valor livre."""
    gui = _tlv("00", "br.gov.bcb.pix")
    chave_tlv = _tlv("01", chave)
    if descricao:
        merchant_info = _tlv("26", gui + chave_tlv + _tlv("02", descricao[:72]))
    else:
        merchant_info = _tlv("26", gui + chave_tlv)

    payload = (
        _tlv("00", "01")
        + _tlv("01", "12")
        + merchant_info
        + _tlv("52", "0000")
        + _tlv("53", "986")
    )

    if valor is not None and valor > 0:
        payload += _tlv("54", f"{valor:.2f}")

    payload += _tlv("58", "BR")
    payload += _tlv("59", nome_recebedor[:25].strip())
    payload += _tlv("60", cidade[:15].strip())
    payload += _tlv("62", _tlv("05", "***"))
    payload += "6304"
    payload += f"{_crc16(payload):04X}"
    return payload


def gerar_qrcode_imagem(payload: str, tamanho_px: int = 300) -> bytes:
    """Gera QR Code do payload como PNG em memória. Retorna bytes PNG."""
    import qrcode
    from io import BytesIO

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img = img.resize((tamanho_px, tamanho_px))

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def payload_para_qpixmap(payload: str, tamanho_px: int = 300):
    """Gera QPixmap do QR Code para uso direto em PySide6."""
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QPixmap

    png_bytes = gerar_qrcode_imagem(payload, tamanho_px)
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(png_bytes), "PNG")
    return pixmap


def get_config_pix() -> dict | None:
    """Retorna dict com chave, nome, cidade lidos da tabela configuracoes.
    Retorna None se chave ou nome do recebedor não estiverem configurados."""
    from atalaia.modules.configuracoes.service import get_config

    chave = get_config("pix_chave", "").strip()
    nome = get_config("pix_nome_recebedor", "").strip()
    cidade = get_config("pix_cidade", "").strip()

    if not chave or not nome:
        return None

    return {
        "chave": chave,
        "nome": nome,
        "cidade": cidade or "Brasil",
        "descricao": get_config("pix_descricao", "").strip(),
    }
