"""SpinBox e DoubleSpinBox sem scroll do mouse, com seleção ao clicar."""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDoubleSpinBox, QSpinBox


class SpinBoxSemScroll(QSpinBox):
    def wheelEvent(self, event):
        event.ignore()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        QTimer.singleShot(0, self.selectAll)


class DoubleSpinBoxSemScroll(QDoubleSpinBox):
    def wheelEvent(self, event):
        event.ignore()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        QTimer.singleShot(0, self.selectAll)
