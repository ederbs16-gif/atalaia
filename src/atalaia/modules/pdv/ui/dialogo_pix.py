from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class DialogoPix(QDialog):
    def __init__(self, valor: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pagamento via PIX")
        self.setModal(True)
        self.setFixedSize(420, 560)
        self._valor = valor
        self._setup_ui()
        self._gerar_qrcode()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        titulo = QLabel("PAGAMENTO VIA PIX")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(titulo)

        valor_fmt = f"R$ {self._valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        self._label_valor = QLabel(f"Valor a pagar: {valor_fmt}")
        self._label_valor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_valor.setStyleSheet("font-size: 18px; color: #4CAF50; font-weight: bold;")
        layout.addWidget(self._label_valor)

        self._label_qr = QLabel()
        self._label_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_qr.setFixedSize(320, 320)
        self._label_qr.setStyleSheet("background: white; border: 1px solid #ccc;")
        self._label_qr.setWordWrap(True)
        layout.addWidget(self._label_qr, alignment=Qt.AlignmentFlag.AlignHCenter)

        instrucao = QLabel("Escaneie o QR Code com o app do seu banco para pagar.")
        instrucao.setAlignment(Qt.AlignmentFlag.AlignCenter)
        instrucao.setWordWrap(True)
        layout.addWidget(instrucao)

        self._label_chave = QLabel()
        self._label_chave.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_chave.setStyleSheet("color: #aaa; font-size: 11px;")
        layout.addWidget(self._label_chave)

        btn_layout = QHBoxLayout()
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        self._btn_confirmar = QPushButton("✓ Confirmar Pagamento")
        self._btn_confirmar.setStyleSheet(
            "background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;"
        )
        self._btn_confirmar.clicked.connect(self.accept)
        btn_layout.addWidget(btn_cancelar)
        btn_layout.addWidget(self._btn_confirmar)
        layout.addLayout(btn_layout)

    def _gerar_qrcode(self) -> None:
        from atalaia.utils.pix import get_config_pix, gerar_payload_pix, payload_para_qpixmap

        config = get_config_pix()
        if not config:
            self._label_qr.setText("PIX não configurado.\nAcesse Configurações → PIX.")
            self._btn_confirmar.setEnabled(False)
            return

        try:
            payload = gerar_payload_pix(
                chave=config["chave"],
                nome_recebedor=config["nome"],
                cidade=config["cidade"],
                valor=self._valor,
                descricao=config.get("descricao", ""),
            )
            pixmap = payload_para_qpixmap(payload, tamanho_px=300)
            self._label_qr.setPixmap(pixmap)
            self._label_chave.setText(
                f"Chave: {config['chave']}  |  Recebedor: {config['nome']}"
            )
        except Exception as e:
            self._label_qr.setText(f"Erro ao gerar QR Code:\n{e}")
            self._btn_confirmar.setEnabled(False)
