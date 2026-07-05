"""Splash screen de inicialização do Atalaia."""
from __future__ import annotations

from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen


def _criar_pixmap(largura: int = 480, altura: int = 280) -> QPixmap:
    from atalaia.paths import get_assets_dir
    logo_path = get_assets_dir() / "logo.png"
    if logo_path.exists():
        return QPixmap(str(logo_path)).scaled(
            largura, altura,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    pixmap = QPixmap(largura, altura)
    pixmap.fill(QColor("#1a1a2e"))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    painter.setFont(QFont("Arial", 36, QFont.Weight.Bold))
    painter.setPen(QColor("#FF6600"))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "ATALAIA")

    painter.setFont(QFont("Arial", 12))
    painter.setPen(QColor("#aaaaaa"))
    painter.drawText(
        QRect(0, altura // 2 + 30, largura, 30),
        Qt.AlignmentFlag.AlignCenter,
        "Cyber e Papelaria",
    )
    painter.end()
    return pixmap


class AtalaiaSplash(QSplashScreen):
    def __init__(self):
        super().__init__(_criar_pixmap())
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)

    def mensagem(self, texto: str) -> None:
        self.showMessage(
            texto,
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            QColor("#ffffff"),
        )
        QApplication.processEvents()
