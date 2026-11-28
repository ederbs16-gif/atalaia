from __future__ import annotations

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QDateEdit,
    QPushButton,
    QTableView,
    QHeaderView,
    QMessageBox,
)
from PySide6.QtCore import QDate
from atalaia.modules.produtos.historico_service import listar_historico
from atalaia.modules.produtos.service import listar_produtos


class HistoricoTableModel(QAbstractTableModel):
    def __init__(self, historicos=None):
        super().__init__()
        self._historicos = historicos or []
        self._headers = [
            "Data/Hora",
            "Produto",
            "Tipo de Movimento",
            "Qtd",
            "Estoque Anterior",
            "Estoque Atual",
            "Custo Unit.",
            "Documento Ref.",
            "Observação",
        ]

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._historicos)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self._headers)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._headers[section]
        return None

    def data(self, index: QModelIndex(), role: int = Qt.DisplayRole):
        if not index.isValid():
            return None

        h = self._historicos[index.row()]
        col = index.column()

        if role == Qt.DisplayRole:
            if col == 0:
                return h.criado_em.strftime("%d/%m/%Y %H:%M:%S") if h.criado_em else ""
            elif col == 1:
                return h.produto.nome if h.produto else f"ID {h.produto_id}"
            elif col == 2:
                return h.tipo.value.upper()
            elif col == 3:
                return str(h.quantidade)
            elif col == 4:
                return str(h.estoque_anterior)
            elif col == 5:
                return str(h.estoque_atual)
            elif col == 6:
                return f"R$ {h.custo_unitario:,.2f}" if h.custo_unitario is not None else "-"
            elif col == 7:
                return h.documento_referencia or "-"
            elif col == 8:
                return h.observacao or "-"

        elif role == Qt.TextAlignmentRole:
            if col in (3, 4, 5, 6):
                return Qt.AlignRight | Qt.AlignVCenter
            return Qt.AlignLeft | Qt.AlignVCenter

        return None

    def atualizar(self, novos):
        self.beginResetModel()
        self._historicos = novos
        self.endResetModel()


class TelaHistoricoMovimentacao(QWidget):
    def __init__(self):
        super().__init__()
        self._init_ui()
        self.carregar_dados()

    def _init_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        # Filtros
        row_filtros = QHBoxLayout()

        row_filtros.addWidget(QLabel("Produto:"))
        self.combo_produto = QComboBox()
        self.combo_produto.addItem("Todos os Produtos", None)
        row_filtros.addWidget(self.combo_produto)

        row_filtros.addWidget(QLabel("Tipo:"))
        self.combo_tipo = QComboBox()
        self.combo_tipo.addItem("Todos", None)
        self.combo_tipo.addItem("Entrada", "entrada")
        self.combo_tipo.addItem("Saída", "saida")
        self.combo_tipo.addItem("Ajuste", "ajuste")
        self.combo_tipo.addItem("Devolução", "devolucao")
        row_filtros.addWidget(self.combo_tipo)

        row_filtros.addWidget(QLabel("De:"))
        self.date_inicio = QDateEdit()
        self.date_inicio.setCalendarPopup(True)
        self.date_inicio.setDate(QDate.currentDate().addDays(-30))
        row_filtros.addWidget(self.date_inicio)

        row_filtros.addWidget(QLabel("Até:"))
        self.date_fim = QDateEdit()
        self.date_fim.setCalendarPopup(True)
        self.date_fim.setDate(QDate.currentDate())
        row_filtros.addWidget(self.date_fim)

        btn_filtrar = QPushButton("Filtrar")
        btn_filtrar.clicked.connect(self.carregar_dados)
        row_filtros.addWidget(btn_filtrar)

        lay.addLayout(row_filtros)

        # Tabela
        self.table = QTableView()
        self.model = HistoricoTableModel()
        self.table.setModel(self.model)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setAlternatingRowColors(True)
        lay.addWidget(self.table)

    def carregar_dados(self):
        try:
            # Carregar produtos no combo se estiver vazio
            if self.combo_produto.count() == 1:
                produtos = listar_produtos(apenas_ativos=False)
                for p in produtos:
                    self.combo_produto.addItem(p.nome, p.id)

            produto_id = self.combo_produto.currentData()
            tipo = self.combo_tipo.currentData()
            data_inicio = self.date_inicio.date().toPython()
            data_fim = self.date_fim.date().toPython()

            historicos = listar_historico(
                produto_id=produto_id,
                tipo=tipo,
                data_inicio=data_inicio,
                data_fim=data_fim,
            )
            self.model.atualizar(historicos)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar histórico: {e}")
