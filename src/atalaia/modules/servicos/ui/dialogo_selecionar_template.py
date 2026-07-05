"""Diálogo de seleção de template de currículo com cards e preview."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

TEMPLATES_CURRICULO: list[dict] = [
    {
        "id":   "curriculo_basico_1",
        "nome": "Básico (sem foto)",
        "tipo": "basico",
        "desc": "Modelo simples, sem foto. Ideal para primeiro emprego.",
    },
    {
        "id":   "curriculo_basico_2",
        "nome": "Básico (com foto)",
        "tipo": "basico_foto",
        "desc": "Modelo simples com espaço para foto 3×4.",
    },
    {
        "id":   "curriculo_avancado",
        "nome": "Avançado",
        "tipo": "avancado",
        "desc": "Inclui resumo profissional, habilidades e atitudes.",
    },
    {
        "id":   "curriculo_lattes",
        "nome": "Lattes",
        "tipo": "lattes",
        "desc": "Modelo acadêmico com áreas de atuação e artigos publicados.",
    },
]

from atalaia.paths import get_templates_dir
_PREVIEWS_DIR = get_templates_dir("servicos") / "previews"


class _CardTemplate(QFrame):
    def __init__(self, info: dict, parent=None):
        super().__init__(parent)
        self._info = info
        self._selecionado = False

        self.setFixedWidth(200)
        self.setMinimumHeight(260)
        self.setCursor(Qt.PointingHandCursor)
        self._aplicar_estilo(False)

        lay = QVBoxLayout(self)
        lay.setSpacing(6)

        # Preview
        self._lbl_preview = QLabel()
        self._lbl_preview.setFixedSize(160, 160)
        self._lbl_preview.setAlignment(Qt.AlignCenter)
        self._lbl_preview.setStyleSheet(
            "background: #2a2a3e; border: 1px solid #44445a;"
        )
        self._carregar_preview()
        lay.addWidget(self._lbl_preview, alignment=Qt.AlignHCenter)

        lbl_nome = QLabel(info["nome"])
        lbl_nome.setAlignment(Qt.AlignCenter)
        lbl_nome.setWordWrap(True)
        lbl_nome.setStyleSheet("font-weight: bold; font-size: 13px;")
        lay.addWidget(lbl_nome)

        lbl_desc = QLabel(info["desc"])
        lbl_desc.setAlignment(Qt.AlignCenter)
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("color: #aaa; font-size: 11px;")
        lay.addWidget(lbl_desc)

        self._btn_tela_cheia = QPushButton("Ver em tela cheia")
        self._btn_tela_cheia.setEnabled(False)
        self._btn_tela_cheia.clicked.connect(self._ver_tela_cheia)
        lay.addWidget(self._btn_tela_cheia)

    def _carregar_preview(self) -> None:
        png = _PREVIEWS_DIR / f"{self._info['id']}_preview.png"
        if png.exists():
            pix = QPixmap(str(png)).scaled(
                160, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self._lbl_preview.setPixmap(pix)
            self._btn_tela_cheia.setEnabled(True)
        else:
            self._lbl_preview.setText("Sem pré-visualização")
            self._lbl_preview.setStyleSheet(
                "background: #2a2a3e; border: 1px dashed #666; color: #888;"
            )

    def _ver_tela_cheia(self) -> None:
        png = _PREVIEWS_DIR / f"{self._info['id']}_preview.png"
        if not png.exists():
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Preview — {self._info['nome']}")
        dlg.resize(700, 800)
        lay = QVBoxLayout(dlg)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QLabel()
        inner.setPixmap(QPixmap(str(png)))
        inner.setAlignment(Qt.AlignCenter)
        scroll.setWidget(inner)
        lay.addWidget(scroll)
        btn_fechar = QPushButton("Fechar")
        btn_fechar.clicked.connect(dlg.accept)
        lay.addWidget(btn_fechar, alignment=Qt.AlignRight)
        dlg.exec()

    def _aplicar_estilo(self, selecionado: bool) -> None:
        if selecionado:
            self.setStyleSheet(
                "QFrame { border: 2px solid #5294e2; border-radius: 8px; "
                "background: #1e2a3a; }"
            )
        else:
            self.setStyleSheet(
                "QFrame { border: 1px solid #44445a; border-radius: 8px; "
                "background: #252537; }"
            )

    def selecionar(self) -> None:
        self._selecionado = True
        self._aplicar_estilo(True)

    def desselecionar(self) -> None:
        self._selecionado = False
        self._aplicar_estilo(False)

    def mousePressEvent(self, event) -> None:
        self.window()._selecionar_card(self)
        super().mousePressEvent(event)

    @property
    def info(self) -> dict:
        return self._info


class DialogoSelecionarTemplate(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Selecionar modelo de currículo")
        self.setMinimumSize(500, 420)
        self._card_ativo: _CardTemplate | None = None
        self._template_escolhido: dict | None = None

        root = QVBoxLayout(self)
        root.setSpacing(10)

        titulo = QLabel("Escolha o modelo de currículo:")
        titulo.setStyleSheet("font-size: 14px; font-weight: bold;")
        root.addWidget(titulo)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        container = QWidget()
        grid = QGridLayout(container)
        grid.setSpacing(12)

        self._cards: list[_CardTemplate] = []
        for i, tmpl in enumerate(TEMPLATES_CURRICULO):
            card = _CardTemplate(tmpl)
            grid.addWidget(card, i // 2, i % 2)
            self._cards.append(card)

        scroll.setWidget(container)
        root.addWidget(scroll)

        # Botões
        btn_row = QHBoxLayout()
        self._btn_usar = QPushButton("Usar este modelo")
        self._btn_usar.setEnabled(False)
        self._btn_usar.clicked.connect(self._confirmar)
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(btn_cancelar)
        btn_row.addWidget(self._btn_usar)
        root.addLayout(btn_row)

    def _selecionar_card(self, card: _CardTemplate) -> None:
        if self._card_ativo:
            self._card_ativo.desselecionar()
        card.selecionar()
        self._card_ativo = card
        self._btn_usar.setEnabled(True)

    def _confirmar(self) -> None:
        if self._card_ativo:
            self._template_escolhido = self._card_ativo.info
            self.accept()

    def template_escolhido(self) -> dict | None:
        return self._template_escolhido
