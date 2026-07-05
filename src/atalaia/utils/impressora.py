"""
Abstração de impressora ESC/POS para o sistema Atalaia.

Modos suportados (chave 'modo' em config.ini [impressora]):
- 'simulacao' : captura bytes via Dummy, extrai texto legível, abre no Bloco de Notas
- 'usb'       : impressora USB (vendor_id + product_id em hex)
- 'serial'    : porta COM (porta_com + baudrate)
- 'network'   : TCP/IP (host_rede + porta_rede)
- 'win32'     : impressora Windows pelo nome (nome_win32)
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path


def get_impressora():
    """Retorna instância da impressora conforme config.ini [impressora].modo."""
    from atalaia.config_local import get_config_impressora
    cfg = get_config_impressora()
    modo = cfg.get("modo", "simulacao")

    if modo == "usb":
        from escpos.printer import Usb
        vendor_id = int(cfg.get("vendor_id", "0x0000"), 16)
        product_id = int(cfg.get("product_id", "0x0000"), 16)
        return Usb(vendor_id, product_id)

    if modo == "serial":
        from escpos.printer import Serial
        return Serial(
            devfile=cfg.get("porta_com", "COM1"),
            baudrate=int(cfg.get("baudrate", "9600")),
        )

    if modo == "network":
        from escpos.printer import Network
        return Network(
            host=cfg.get("host_rede", "192.168.1.100"),
            port=int(cfg.get("porta_rede", "9100")),
        )

    if modo == "win32":
        from escpos.printer import Win32Raw
        return Win32Raw(printer_name=cfg.get("nome_win32", ""))

    # simulacao — Dummy captura os bytes sem enviar para hardware
    from escpos.printer import Dummy
    return Dummy()


def imprimir_com_preview(conteudo_fn, *args, **kwargs) -> None:
    """Chama conteudo_fn(impressora, *args, **kwargs).
    Modo simulacao: extrai texto do Dummy e abre no Bloco de Notas.
    Outros modos: envia direto para impressora, erros via QMessageBox.
    """
    from atalaia.config_local import get_config_impressora
    cfg = get_config_impressora()
    modo = cfg.get("modo", "simulacao")

    if modo == "simulacao":
        _imprimir_simulado(conteudo_fn, *args, **kwargs)
        return

    try:
        impressora = get_impressora()
        conteudo_fn(impressora, *args, **kwargs)
        if hasattr(impressora, "close"):
            impressora.close()
    except Exception as e:
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.critical(
            None, "Erro de Impressão",
            f"Não foi possível imprimir.\n\nErro: {e}\n\n"
            "Verifique se a impressora está conectada e configurada.",
        )


def _imprimir_simulado(conteudo_fn, *args, **kwargs) -> None:
    """Captura saída ESC/POS com Dummy, extrai texto legível e abre no Bloco de Notas."""
    import os
    from escpos.printer import Dummy

    try:
        dummy = Dummy()
        conteudo_fn(dummy, *args, **kwargs)
        raw: bytes = dummy.output
        texto = _bytes_para_texto(raw)
    except Exception as e:
        _imprimir_txt_fallback(conteudo_fn, *args, exc=e, **kwargs)
        return

    caminho = Path(tempfile.gettempdir()) / "atalaia_cupom_preview.txt"
    caminho.write_text(texto, encoding="utf-8")
    os.startfile(str(caminho))


def _imprimir_txt_fallback(conteudo_fn, *args, exc=None, **kwargs) -> None:
    """Fallback: salva cupom bruto como .txt e abre no Bloco de Notas."""
    import os
    from escpos.printer import File

    caminho = Path(tempfile.gettempdir()) / "atalaia_cupom_preview_raw.txt"
    try:
        imp = File(devfile=str(caminho))
        conteudo_fn(imp, *args, **kwargs)
    except Exception:
        pass
    if caminho.exists():
        os.startfile(str(caminho))


def _bytes_para_texto(raw: bytes) -> str:
    """Remove sequências ESC/POS dos bytes e retorna texto legível."""
    # Remove sequências de escape: ESC x, GS x, FS x, DLE x (1-byte arg)
    # e sequências com prefixo de comprimento variável
    limpo = bytearray()
    i = 0
    while i < len(raw):
        b = raw[i]
        # ESC (0x1B), GS (0x1D), FS (0x1C), DLE (0x10)
        if b in (0x1B, 0x1D, 0x1C, 0x10):
            # Pular o byte de comando + pelo menos 1 argumento
            i += 2
            continue
        # Outros controles não-imprimíveis exceto LF (0x0A) e CR (0x0D)
        if b < 0x20 and b not in (0x0A, 0x0D):
            i += 1
            continue
        limpo.append(b)
        i += 1
    try:
        return limpo.decode("cp850", errors="replace")
    except Exception:
        return limpo.decode("latin-1", errors="replace")
