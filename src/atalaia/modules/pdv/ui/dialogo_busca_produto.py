from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)


class DialogoBuscaProduto(QDialog):
    produto_selecionado = Signal(dict)

    def __init__(self, prefiltro: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Buscar Produto")
        self.setMinimumSize(700, 500)
        self._produtos: list[dict] = []
        self._setup_ui()
        self._carregar_produtos()
        if prefiltro:
            self._busca.setText(prefiltro)
        self._busca.setFocus()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self._busca = QLineEdit()
        self._busca.setPlaceholderText("Digite o nome ou código do produto...")
        self._busca.textChanged.connect(self._filtrar)
        layout.addWidget(self._busca)

        self._tabela = QTableWidget()
        self._tabela.setColumnCount(4)
        self._tabela.setHorizontalHeaderLabels(["Código", "Produto", "Estoque", "Preço"])
        hdr = self._tabela.horizontalHeader()
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self._tabela.setColumnWidth(0, 120)
        self._tabela.setColumnWidth(2, 80)
        self._tabela.setColumnWidth(3, 100)
        self._tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tabela.doubleClicked.connect(self._selecionar)
        self._tabela.verticalHeader().setVisible(False)
        fonte = QFont()
        fonte.setPointSize(13)
        self._tabela.setFont(fonte)
        self._tabela.verticalHeader().setDefaultSectionSize(32)
        layout.addWidget(self._tabela)

        instrucoes = QLabel("Duplo clique ou Enter para selecionar  │  ESC para fechar")
        instrucoes.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(instrucoes)

        QShortcut(QKeySequence("Return"), self).activated.connect(self._selecionar)
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.reject)

    def _carregar_produtos(self) -> None:
        from atalaia.modules.pdv.venda_service import listar_produtos_ativos
        try:
            self._produtos = listar_produtos_ativos()
        except Exception:
            self._produtos = []
        self._preencher_tabela(self._produtos)

    def _filtrar(self, texto: str) -> None:
        termo = texto.strip().lower()
        if not termo:
            self._preencher_tabela(self._produtos)
            return
        filtrados = [
            p for p in self._produtos
            if termo in p["nome"].lower() or termo in str(p["codigo"]).lower()
        ]
        self._preencher_tabela(filtrados)

    def _preencher_tabela(self, produtos: list[dict]) -> None:
        self._tabela.setRowCount(0)
        for p in produtos:
            row = self._tabela.rowCount()
            self._tabela.insertRow(row)
            cod = QTableWidgetItem(str(p["codigo"]))
            cod.setData(Qt.ItemDataRole.UserRole, p)
            self._tabela.setItem(row, 0, cod)
            self._tabela.setItem(row, 1, QTableWidgetItem(p["nome"]))
            est = QTableWidgetItem(str(p["estoque"]))
            est.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._tabela.setItem(row, 2, est)
            preco = QTableWidgetItem(f"R$ {p['preco']:.2f}".replace(".", ","))
            preco.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._tabela.setItem(row, 3, preco)
        if self._tabela.rowCount() > 0:
            self._tabela.selectRow(0)

    def _selecionar(self) -> None:
        row = self._tabela.currentRow()
        if row < 0:
            return
        cod_item = self._tabela.item(row, 0)
        if cod_item is None:
            return
        produto = cod_item.data(Qt.ItemDataRole.UserRole)
        if produto:
            self.produto_selecionado.emit(produto)
            self.accept()
