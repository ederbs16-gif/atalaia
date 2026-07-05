from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from PySide6.QtCore import QAbstractTableModel, QDate, QModelIndex, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from atalaia.modules.relatorios import queries
from atalaia.modules.relatorios.periodo import calcular_periodo
from atalaia.modules.relatorios.ui.exportador import (
    exportar_sugestao_compra,
    imprimir_relatorio,
)

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
    from matplotlib.figure import Figure
    _MPL = True
except ImportError:
    _MPL = False


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _qdate(d: date) -> QDate:
    return QDate(d.year, d.month, d.day)


def _card(label: str, valor: str = "—") -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(12, 8, 12, 8)
    lbl_v = QLabel(valor)
    font = QFont()
    font.setBold(True)
    font.setPointSize(14)
    lbl_v.setFont(font)
    lbl_v.setAlignment(Qt.AlignCenter)
    lbl_l = QLabel(label)
    lbl_l.setAlignment(Qt.AlignCenter)
    lbl_l.setStyleSheet("color: #666;")
    lay.addWidget(lbl_v)
    lay.addWidget(lbl_l)
    w.setStyleSheet("QWidget { border: 1px solid #ddd; border-radius: 6px; background: #fafafa; }")
    w._lbl_v = lbl_v
    return w


def _canvas_vazio() -> "FigureCanvasQTAgg | QLabel":
    if not _MPL:
        lbl = QLabel("matplotlib não instalado")
        lbl.setAlignment(Qt.AlignCenter)
        return lbl
    fig = Figure(figsize=(6, 3), tight_layout=True)
    canvas = FigureCanvasQTAgg(fig)
    canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    canvas.setMinimumHeight(220)
    canvas.setMaximumHeight(280)
    return canvas


# ─── Painel de período ────────────────────────────────────────────────────────

class _PainelPeriodo(QWidget):
    """Barra de período reutilizável (sem o botão Gerar — fica no wrapper)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        for label, tipo in [("Hoje", "diario"), ("Semana", "semanal"), ("Mês", "mensal")]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, t=tipo: self._aplicar_rapido(t))
            lay.addWidget(btn)

        lay.addWidget(QLabel("De:"))
        self.date_ini = QDateEdit(_qdate(date.today().replace(day=1)))
        self.date_ini.setCalendarPopup(True)
        self.date_ini.setDisplayFormat("dd/MM/yyyy")
        lay.addWidget(self.date_ini)

        lay.addWidget(QLabel("Até:"))
        self.date_fim = QDateEdit(_qdate(date.today()))
        self.date_fim.setCalendarPopup(True)
        self.date_fim.setDisplayFormat("dd/MM/yyyy")
        lay.addWidget(self.date_fim)

        self._gerar_cb = None

    def on_gerar(self, callback) -> None:
        self._gerar_cb = callback

    def _aplicar_rapido(self, tipo: str) -> None:
        ini, fim = calcular_periodo(tipo)
        if ini and fim:
            self.date_ini.setDate(_qdate(ini))
            self.date_fim.setDate(_qdate(fim))
        if self._gerar_cb:
            self._gerar_cb()

    def periodo(self) -> tuple[date, date]:
        qi = self.date_ini.date()
        qf = self.date_fim.date()
        return date(qi.year(), qi.month(), qi.day()), date(qf.year(), qf.month(), qf.day())


# ─── Table Models ─────────────────────────────────────────────────────────────

class _DictTableModel(QAbstractTableModel):
    def __init__(self, headers: list[str]):
        super().__init__()
        self._headers = headers
        self._dados: list[list] = []

    def atualizar(self, dados: list[list]) -> None:
        self.beginResetModel()
        self._dados = dados
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._dados)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self._headers)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._headers[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.DisplayRole:
            return str(self._dados[index.row()][index.column()])
        if role == Qt.TextAlignmentRole and index.column() >= 1:
            return Qt.AlignRight | Qt.AlignVCenter
        return None

    def linha(self, row: int) -> list | None:
        return self._dados[row] if 0 <= row < len(self._dados) else None


class _EstoqueTableModel(_DictTableModel):
    _COR_VENCIDO = QColor("#c0392b")
    _COR_ZERO    = QColor("#cc8800")

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        base = super().data(index, role)
        if role == Qt.ForegroundRole:
            row = self._dados[index.row()]
            diff = int(row[4]) if len(row) > 4 else 0
            if diff < 0:
                return self._COR_VENCIDO
            if diff == 0:
                return self._COR_ZERO
        return base


class _ContaTableModel(_DictTableModel):
    _COR_VENCIDO = QColor("#c0392b")
    _COR_PAGO    = QColor("#888888")

    def __init__(self, headers: list[str]):
        super().__init__(headers)
        self._vencidos: set[int] = set()
        self._pagos:    set[int] = set()

    def atualizar_contas(self, itens: list[dict]) -> None:
        self._vencidos = set()
        self._pagos    = set()
        rows = []
        for i, item in enumerate(itens):
            if item.get("status") == "pago":
                self._pagos.add(i)
            elif item.get("vencido"):
                self._vencidos.add(i)
            rows.append([
                item.get("descricao", ""),
                item.get("vencimento", ""),
                f"R$ {item.get('valor_total', 0):,.2f}",
                f"R$ {item.get('valor_pago', 0):,.2f}",
                item.get("status", "").replace("_", " "),
            ])
        self.atualizar(rows)

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        base = super().data(index, role)
        if role == Qt.ForegroundRole:
            row = index.row()
            if row in self._pagos:
                return self._COR_PAGO
            if row in self._vencidos:
                return self._COR_VENCIDO
        return base


class _CurvaABCTableModel(_DictTableModel):
    _COR_A = QColor("#c8f7c5")
    _COR_B = QColor("#fef9cd")
    _COR_C = QColor("#eeeeee")

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        base = super().data(index, role)
        if role == Qt.BackgroundRole:
            row = self._dados[index.row()]
            classe = str(row[0]) if row else ""
            if classe == "A":
                return self._COR_A
            if classe == "B":
                return self._COR_B
            if classe == "C":
                return self._COR_C
        return base


class _PosicaoEstoqueTableModel(_DictTableModel):
    _COR_CRITICO = QColor("#ffd6d6")
    _COR_BAIXO   = QColor("#ffe0cc")

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        base = super().data(index, role)
        if role == Qt.BackgroundRole:
            row = self._dados[index.row()]
            status = str(row[4]) if len(row) > 4 else ""
            if status == "CRÍTICO":
                return self._COR_CRITICO
            if status == "BAIXO":
                return self._COR_BAIXO
        return base


def _tabela(model: QAbstractTableModel) -> QTableView:
    t = QTableView()
    t.setModel(model)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
    t.verticalHeader().setVisible(False)
    return t


# ═══════════════════════════════════════════════════════════════════════════════
# SUB-ABAS DE VENDAS
# ═══════════════════════════════════════════════════════════════════════════════

class _SubAbaFaturamento(QWidget):
    """Faturamento diário — recebe filtros do wrapper _AbaVendas."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   dict               = {}
        self._periodo: tuple[date, date]  = (date.today(), date.today())
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        row_cards = QHBoxLayout()
        self._card_total   = _card("Total Vendas", "0")
        self._card_liquido = _card("Valor Líquido", "R$ 0,00")
        self._card_ticket  = _card("Ticket Médio", "R$ 0,00")
        for c in (self._card_total, self._card_liquido, self._card_ticket):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)

        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)

        self._model = _DictTableModel(["Data", "Qtd Vendas", "Valor Bruto", "Desconto", "Valor Líquido"])
        lay.addWidget(_tabela(self._model))

    def gerar(self, ini: date, fim: date, tipo=None, categoria_id=None) -> None:
        self._periodo = (ini, fim)
        try:
            dados = queries.vendas_por_periodo(ini, fim)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados
        self._card_total._lbl_v.setText(str(dados["total_vendas"]))
        self._card_liquido._lbl_v.setText(f"R$ {dados['valor_liquido']:,.2f}")
        self._card_ticket._lbl_v.setText(f"R$ {dados['ticket_medio']:,.2f}")

        agrupado = dados.get("agrupado_por_dia", [])
        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            ax = fig.add_subplot(111)
            if agrupado:
                datas  = [r["data"] for r in agrupado]
                valores = [float(r["valor"]) for r in agrupado]
                ax.plot(datas, valores, marker="o", color="#00B89A")
                ax.set_ylabel("R$")
                if len(datas) > 10:
                    ax.set_xticks(datas[::max(1, len(datas) // 8)])
                ax.tick_params(axis="x", rotation=30)
            else:
                ax.text(0.5, 0.5, "Sem dados no período", ha="center",
                        va="center", transform=ax.transAxes, color="#888")
            ax.set_title("Valor líquido por dia")
            fig.tight_layout()
            self._canvas.draw()

        rows = [
            [r["data"], "—", "—", "—", f"R$ {r['valor']:,.2f}"]
            for r in agrupado
        ]
        self._model.atualizar(rows)

    def exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio, matplotlib_para_bytes
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        dados = self._dados

        kpis = [
            {"label": "Total Vendas",  "valor": str(dados.get("total_vendas", 0))},
            {"label": "Valor Líquido", "valor": f"R$ {dados.get('valor_liquido', 0):,.2f}"},
            {"label": "Ticket Médio",  "valor": f"R$ {dados.get('ticket_medio', 0):,.2f}"},
        ]
        agrupado = dados.get("agrupado_por_dia", [])
        rows_tab = [[r["data"], f"R$ {r['valor']:,.2f}"] for r in agrupado]
        totais = ["TOTAL", f"R$ {dados.get('valor_liquido', 0):,.2f}"] if rows_tab else None

        secoes: list[dict] = [{"tipo": "kpis", "itens": kpis}]
        if _MPL and hasattr(self._canvas, "figure"):
            try:
                secoes.append({"tipo": "grafico", "titulo": "Evolução de Vendas",
                                "imagem_bytes": matplotlib_para_bytes(self._canvas.figure)})
            except Exception:
                pass
        if rows_tab:
            secoes.append({"tipo": "tabela", "titulo": "Detalhamento por Dia",
                            "colunas": ["Data", "Valor Líquido"], "dados": rows_tab,
                            "totais": totais, "larguras": [10, 7]})
        try:
            caminho = Path(tempfile.gettempdir()) / f"vendas_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Vendas por Período", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


class _SubAbaPagamento(QWidget):
    """Vendas por forma de pagamento."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   list[dict]         = []
        self._periodo: tuple[date, date]  = (date.today(), date.today())
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        row_cards = QHBoxLayout()
        self._card_total = _card("Total Geral", "R$ 0,00")
        self._card_forma = _card("Forma Principal", "—")
        self._card_pct   = _card("% da Principal", "0%")
        for c in (self._card_total, self._card_forma, self._card_pct):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)

        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)

        self._model = _DictTableModel(["Forma de Pagamento", "Qtd Transações", "Total (R$)", "Participação (%)"])
        lay.addWidget(_tabela(self._model))

    def gerar(self, ini: date, fim: date, tipo=None, categoria_id=None) -> None:
        self._periodo = (ini, fim)
        try:
            dados = queries.get_vendas_por_pagamento(ini, fim)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados

        total_geral = sum(d["total"] for d in dados)
        self._card_total._lbl_v.setText(f"R$ {total_geral:,.2f}")
        if dados:
            self._card_forma._lbl_v.setText(dados[0]["forma"].capitalize())
            self._card_pct._lbl_v.setText(f"{dados[0]['pct']:.1f}%")

        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            ax = fig.add_subplot(111)
            if dados:
                ax.pie([d["total"] for d in dados],
                       labels=[d["forma"].capitalize() for d in dados],
                       autopct="%1.1f%%", startangle=90)
                ax.set_title("Distribuição por Forma de Pagamento")
            else:
                ax.text(0.5, 0.5, "Sem dados no período", ha="center",
                        va="center", transform=ax.transAxes, color="#888")
            fig.tight_layout()
            self._canvas.draw()

        rows = [
            [d["forma"].capitalize(), d["qtd"], f"R$ {d['total']:,.2f}", f"{d['pct']:.1f}%"]
            for d in dados
        ]
        total_qtd = sum(d["qtd"] for d in dados)
        if rows:
            rows.append(["TOTAL", total_qtd, f"R$ {total_geral:,.2f}", "100%"])
        self._model.atualizar(rows)

    def exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio, matplotlib_para_bytes
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        total_geral = sum(d["total"] for d in self._dados)
        total_qtd   = sum(d["qtd"]   for d in self._dados)
        kpis = [
            {"label": "Total Geral",     "valor": f"R$ {total_geral:,.2f}"},
            {"label": "Forma Principal", "valor": self._dados[0]["forma"].capitalize() if self._dados else "—"},
            {"label": "% da Principal",  "valor": f"{self._dados[0]['pct']:.1f}%" if self._dados else "0%"},
        ]
        rows_tab = [
            [d["forma"].capitalize(), str(d["qtd"]), f"R$ {d['total']:,.2f}", f"{d['pct']:.1f}%"]
            for d in self._dados
        ]
        totais = ["TOTAL", str(total_qtd), f"R$ {total_geral:,.2f}", "100%"] if rows_tab else None
        secoes: list[dict] = [{"tipo": "kpis", "itens": kpis}]
        if _MPL and hasattr(self._canvas, "figure"):
            try:
                secoes.append({"tipo": "grafico", "titulo": "Distribuição por Pagamento",
                                "imagem_bytes": matplotlib_para_bytes(self._canvas.figure)})
            except Exception:
                pass
        secoes.append({"tipo": "tabela", "titulo": "Detalhamento",
                        "colunas": ["Forma", "Qtd", "Total (R$)", "Participação (%)"],
                        "dados": rows_tab, "totais": totais, "larguras": [5, 3, 4.5, 4]})
        try:
            caminho = Path(tempfile.gettempdir()) / f"pagamento_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Vendas por Meio de Pagamento", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


class _SubAbaMaisVendidos(QWidget):
    """Top 20 produtos mais vendidos, com filtro tipo/categoria."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   list[dict]        = []
        self._periodo: tuple[date, date] = (date.today(), date.today())
        self._tipo:        str | None    = None
        self._categoria_id: int | None  = None
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)
        self._model = _DictTableModel(["Produto", "Categoria", "Qtd Vendida", "Valor Total"])
        lay.addWidget(_tabela(self._model))

    def gerar(self, ini: date, fim: date, tipo=None, categoria_id=None) -> None:
        self._periodo = (ini, fim)
        self._tipo = tipo
        self._categoria_id = categoria_id
        try:
            dados = queries.get_mais_vendidos(ini, fim, tipo=tipo, categoria_id=categoria_id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados

        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            ax = fig.add_subplot(111)
            if dados:
                nomes = [d["nome"][:25] for d in dados]
                qtds  = [d["quantidade_total"] for d in dados]
                ax.barh(nomes[::-1], qtds[::-1], color="#00B89A")
                ax.set_xlabel("Quantidade")
            else:
                ax.text(0.5, 0.5, "Sem dados no período", ha="center",
                        va="center", transform=ax.transAxes, color="#888")
            ax.set_title("Top 20 produtos por quantidade")
            fig.tight_layout()
            self._canvas.draw()

        rows = [
            [d["nome"], d["categoria"], d["quantidade_total"], f"R$ {d['valor_total']:,.2f}"]
            for d in dados
        ]
        self._model.atualizar(rows)

    def exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio, matplotlib_para_bytes
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        rows_tab = [
            [d["nome"], d["categoria"], str(d["quantidade_total"]), f"R$ {d['valor_total']:,.2f}"]
            for d in self._dados
        ]
        total_qtd = sum(d["quantidade_total"] for d in self._dados)
        total_val = sum(d["valor_total"] for d in self._dados)
        totais = ["TOTAL", "", str(total_qtd), f"R$ {total_val:,.2f}"] if rows_tab else None
        secoes: list[dict] = []
        if _MPL and hasattr(self._canvas, "figure"):
            try:
                secoes.append({"tipo": "grafico", "titulo": "Top 20 por Quantidade",
                                "imagem_bytes": matplotlib_para_bytes(self._canvas.figure)})
            except Exception:
                pass
        secoes.append({"tipo": "tabela", "titulo": "Ranking de Produtos",
                        "colunas": ["Produto", "Categoria", "Qtd Vendida", "Valor Total"],
                        "dados": rows_tab, "totais": totais, "larguras": [7, 4, 3, 3]})
        try:
            caminho = Path(tempfile.gettempdir()) / f"mais_vendidos_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Produtos Mais Vendidos", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


class _SubAbaCurvaABC(QWidget):
    """Curva ABC com filtro tipo/categoria."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   list[dict]        = []
        self._periodo: tuple[date, date] = (date.today(), date.today())
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        row_cards = QHBoxLayout()
        self._card_total = _card("Total Produtos", "0")
        self._card_a     = _card("Classe A", "0")
        self._card_b     = _card("Classe B", "0")
        self._card_c     = _card("Classe C", "0")
        for c in (self._card_total, self._card_a, self._card_b, self._card_c):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)
        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)
        self._model = _CurvaABCTableModel(
            ["Classe", "Código", "Produto", "Qtd Vendida", "Faturamento", "% Fat.", "% Acum."]
        )
        lay.addWidget(_tabela(self._model))

    def gerar(self, ini: date, fim: date, tipo=None, categoria_id=None) -> None:
        self._periodo = (ini, fim)
        try:
            dados = queries.get_curva_abc(ini, fim, tipo=tipo, categoria_id=categoria_id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados
        qtd_a = sum(1 for d in dados if d["classe"] == "A")
        qtd_b = sum(1 for d in dados if d["classe"] == "B")
        qtd_c = sum(1 for d in dados if d["classe"] == "C")
        self._card_total._lbl_v.setText(str(len(dados)))
        self._card_a._lbl_v.setText(str(qtd_a))
        self._card_b._lbl_v.setText(str(qtd_b))
        self._card_c._lbl_v.setText(str(qtd_c))

        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            top = dados[:20]
            if top:
                ax1 = fig.add_subplot(111)
                nomes        = [d["nome"][:20] for d in top]
                faturamentos = [d["faturamento"] for d in top]
                acumulados   = [d["pct_acumulado"] for d in top]
                ax1.bar(range(len(nomes)), faturamentos, color="#FF6600", alpha=0.7)
                ax1.set_ylabel("Faturamento (R$)")
                ax1.set_xticks(range(len(nomes)))
                ax1.set_xticklabels(nomes, rotation=45, ha="right", fontsize=7)
                ax2 = ax1.twinx()
                ax2.plot(range(len(nomes)), acumulados, color="#1a1a2e", marker="o", linewidth=2)
                ax2.set_ylabel("% Acumulado")
                ax2.axhline(y=80, color="red", linestyle="--", alpha=0.5)
                ax2.set_ylim(0, 110)
                ax1.set_title("Curva ABC — Top 20 Produtos")
            else:
                ax1 = fig.add_subplot(111)
                ax1.text(0.5, 0.5, "Sem dados no período", ha="center",
                         va="center", transform=ax1.transAxes, color="#888")
            fig.tight_layout()
            self._canvas.draw()

        rows = [
            [d["classe"], d["codigo"], d["nome"], d["qtd_vendida"],
             f"R$ {d['faturamento']:,.2f}", f"{d['pct_faturamento']:.1f}%", f"{d['pct_acumulado']:.1f}%"]
            for d in dados
        ]
        self._model.atualizar(rows)

    def exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio, matplotlib_para_bytes
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        qtd_a     = sum(1 for d in self._dados if d["classe"] == "A")
        pct_fat_a = sum(d["pct_faturamento"] for d in self._dados if d["classe"] == "A")
        kpis = [
            {"label": "Total Produtos",   "valor": str(len(self._dados))},
            {"label": "Produtos Classe A", "valor": str(qtd_a)},
            {"label": "% Fat. Classe A",   "valor": f"{pct_fat_a:.1f}%"},
        ]
        rows_tab = [
            [d["classe"], d["codigo"], d["nome"], str(d["qtd_vendida"]),
             f"R$ {d['faturamento']:,.2f}", f"{d['pct_faturamento']:.1f}%", f"{d['pct_acumulado']:.1f}%"]
            for d in self._dados
        ]
        secoes: list[dict] = [{"tipo": "kpis", "itens": kpis}]
        if _MPL and hasattr(self._canvas, "figure"):
            try:
                secoes.append({"tipo": "grafico", "titulo": "Curva de Pareto — Top 20",
                                "imagem_bytes": matplotlib_para_bytes(self._canvas.figure)})
            except Exception:
                pass
        secoes.append({"tipo": "tabela", "titulo": "Classificação ABC",
                        "colunas": ["Classe", "Código", "Produto", "Qtd", "Faturamento", "% Fat.", "% Acum."],
                        "dados": rows_tab, "larguras": [1.5, 2, 5, 2, 3, 2, 2]})
        try:
            caminho = Path(tempfile.gettempdir()) / f"curva_abc_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Curva ABC de Produtos", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


class _SubAbaTicketMedio(QWidget):
    """Ticket médio por dia, com filtro tipo/categoria."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   dict              = {}
        self._periodo: tuple[date, date] = (date.today(), date.today())
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        row_cards = QHBoxLayout()
        self._card_ticket = _card("Ticket Médio", "R$ 0,00")
        self._card_qtd    = _card("Total Vendas", "0")
        self._card_maior  = _card("Maior Ticket", "R$ 0,00")
        self._card_menor  = _card("Menor Ticket", "R$ 0,00")
        for c in (self._card_ticket, self._card_qtd, self._card_maior, self._card_menor):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)
        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)
        self._model = _DictTableModel(["Data", "Qtd Vendas", "Ticket Médio do Dia"])
        lay.addWidget(_tabela(self._model))

    def gerar(self, ini: date, fim: date, tipo=None, categoria_id=None) -> None:
        self._periodo = (ini, fim)
        try:
            dados = queries.get_ticket_medio(ini, fim, tipo=tipo, categoria_id=categoria_id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados
        self._card_ticket._lbl_v.setText(f"R$ {dados['ticket_medio']:,.2f}")
        self._card_qtd._lbl_v.setText(str(dados['qtd_vendas']))
        self._card_maior._lbl_v.setText(f"R$ {dados['maior_ticket']:,.2f}")
        self._card_menor._lbl_v.setText(f"R$ {dados['menor_ticket']:,.2f}")

        por_dia = dados.get("por_dia", [])
        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            ax = fig.add_subplot(111)
            if por_dia:
                datas   = [r["dia"] for r in por_dia]
                tickets = [r["ticket"] for r in por_dia]
                ticket_medio = dados["ticket_medio"]
                ax.plot(datas, tickets, marker="o", color="#FF6600", linewidth=2)
                ax.axhline(y=ticket_medio, color="gray", linestyle="--", alpha=0.7,
                           label=f"Média: R$ {ticket_medio:.2f}")
                ax.set_ylabel("Ticket Médio (R$)")
                ax.legend()
                if len(datas) > 10:
                    ax.set_xticks(datas[::max(1, len(datas) // 8)])
                ax.tick_params(axis="x", rotation=30)
            else:
                ax.text(0.5, 0.5, "Sem dados no período", ha="center",
                        va="center", transform=ax.transAxes, color="#888")
            ax.set_title("Ticket Médio por Dia")
            fig.tight_layout()
            self._canvas.draw()

        rows = [[r["dia"], str(r["qtd"]), f"R$ {r['ticket']:,.2f}"] for r in por_dia]
        if rows:
            rows.append(["PERÍODO", str(dados["qtd_vendas"]), f"R$ {dados['ticket_medio']:,.2f}"])
        self._model.atualizar(rows)

    def exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio, matplotlib_para_bytes
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        dados = self._dados
        kpis = [
            {"label": "Ticket Médio", "valor": f"R$ {dados.get('ticket_medio', 0):,.2f}"},
            {"label": "Total Vendas", "valor": str(dados.get('qtd_vendas', 0))},
            {"label": "Maior Ticket", "valor": f"R$ {dados.get('maior_ticket', 0):,.2f}"},
            {"label": "Menor Ticket", "valor": f"R$ {dados.get('menor_ticket', 0):,.2f}"},
        ]
        por_dia = dados.get("por_dia", [])
        rows_tab = [[r["dia"], str(r["qtd"]), f"R$ {r['ticket']:,.2f}"] for r in por_dia]
        totais = ["PERÍODO", str(dados.get("qtd_vendas", 0)),
                  f"R$ {dados.get('ticket_medio', 0):,.2f}"] if rows_tab else None
        secoes: list[dict] = [{"tipo": "kpis", "itens": kpis}]
        if _MPL and hasattr(self._canvas, "figure"):
            try:
                secoes.append({"tipo": "grafico", "titulo": "Evolução do Ticket Médio",
                                "imagem_bytes": matplotlib_para_bytes(self._canvas.figure)})
            except Exception:
                pass
        secoes.append({"tipo": "tabela", "titulo": "Ticket por Dia",
                        "colunas": ["Data", "Qtd Vendas", "Ticket Médio"],
                        "dados": rows_tab, "totais": totais, "larguras": [6, 4, 6.5]})
        try:
            caminho = Path(tempfile.gettempdir()) / f"ticket_medio_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Ticket Médio", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


# ═══════════════════════════════════════════════════════════════════════════════
# ABA VENDAS (wrapper com filtros compartilhados)
# ═══════════════════════════════════════════════════════════════════════════════

class _AbaVendas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._categorias: list = []
        self._build()
        self._carregar_categorias()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        # ── Linha 1: período ──
        linha1 = QHBoxLayout()
        self._filtro_periodo = _PainelPeriodo()
        self._filtro_periodo.on_gerar(self.gerar)
        linha1.addWidget(self._filtro_periodo)
        linha1.addStretch()

        btn_gerar = QPushButton("Gerar")
        btn_gerar.clicked.connect(self.gerar)
        linha1.addWidget(btn_gerar)

        btn_pdf = QPushButton("📄 Exportar PDF")
        btn_pdf.clicked.connect(self._exportar_pdf_ativo)
        linha1.addWidget(btn_pdf)
        lay.addLayout(linha1)

        # ── Linha 2: tipo/categoria ──
        linha2 = QHBoxLayout()
        linha2.addWidget(QLabel("Tipo:"))
        self._combo_tipo = QComboBox()
        self._combo_tipo.addItem("Todos", None)
        self._combo_tipo.addItem("Produto", "produto")
        self._combo_tipo.addItem("Serviço", "servico")
        self._combo_tipo.setFixedWidth(110)
        linha2.addWidget(self._combo_tipo)

        linha2.addWidget(QLabel("Categoria:"))
        self._combo_cat = QComboBox()
        self._combo_cat.addItem("Todas", None)
        self._combo_cat.setMinimumWidth(160)
        linha2.addWidget(self._combo_cat)
        linha2.addStretch()
        lay.addLayout(linha2)

        # ── Sub-abas ──
        self._tabs = QTabWidget()
        self._sub_faturamento   = _SubAbaFaturamento()
        self._sub_pagamento     = _SubAbaPagamento()
        self._sub_mais_vendidos = _SubAbaMaisVendidos()
        self._sub_curva_abc     = _SubAbaCurvaABC()
        self._sub_ticket_medio  = _SubAbaTicketMedio()

        self._tabs.addTab(self._sub_faturamento,   "📈 Faturamento")
        self._tabs.addTab(self._sub_pagamento,     "💳 Pagamentos")
        self._tabs.addTab(self._sub_mais_vendidos, "🏆 Mais Vendidos")
        self._tabs.addTab(self._sub_curva_abc,     "📊 Curva ABC")
        self._tabs.addTab(self._sub_ticket_medio,  "🎯 Ticket Médio")
        lay.addWidget(self._tabs)

        # Alias para compatibilidade com tests
        self._model = self._sub_faturamento._model

    def _carregar_categorias(self) -> None:
        try:
            from atalaia.modules.produtos.service import listar_categorias
            self._categorias = listar_categorias()
        except Exception:
            self._categorias = []

        self._combo_cat.clear()
        self._combo_cat.addItem("Todas", None)
        for cat in self._categorias:
            self._combo_cat.addItem(cat.nome, cat.id)

    def _filtros(self) -> tuple:
        ini, fim = self._filtro_periodo.periodo()
        tipo = self._combo_tipo.currentData()
        cat_id = self._combo_cat.currentData()
        return ini, fim, tipo, cat_id

    def gerar(self) -> None:
        ini, fim, tipo, cat_id = self._filtros()
        for sub in (
            self._sub_faturamento,
            self._sub_pagamento,
            self._sub_mais_vendidos,
            self._sub_curva_abc,
            self._sub_ticket_medio,
        ):
            sub.gerar(ini, fim, tipo, cat_id)

    def _exportar_pdf_ativo(self) -> None:
        idx = self._tabs.currentIndex()
        sub_abas = [
            self._sub_faturamento,
            self._sub_pagamento,
            self._sub_mais_vendidos,
            self._sub_curva_abc,
            self._sub_ticket_medio,
        ]
        if 0 <= idx < len(sub_abas):
            sub_abas[idx].exportar_pdf()


# ═══════════════════════════════════════════════════════════════════════════════
# SUB-ABAS DE ESTOQUE
# ═══════════════════════════════════════════════════════════════════════════════

class _SubAbaPosicaoEstoque(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados: list[dict] = []
        self._build()
        self.gerar()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        btn_atualizar = QPushButton("🔄 Atualizar")
        btn_atualizar.clicked.connect(self.gerar)
        row_top = QHBoxLayout()
        row_top.addWidget(btn_atualizar)
        row_top.addStretch()
        btn_pdf = QPushButton("📄 Exportar PDF")
        btn_pdf.clicked.connect(self._exportar_pdf)
        row_top.addWidget(btn_pdf)
        lay.addLayout(row_top)

        row_cards = QHBoxLayout()
        self._card_itens   = _card("Total Itens", "0")
        self._card_custo   = _card("Valor a Custo", "R$ 0,00")
        self._card_venda   = _card("Valor a Venda", "R$ 0,00")
        self._card_critico = _card("CRÍTICO", "0")
        self._card_baixo   = _card("BAIXO", "0")
        self._card_critico._lbl_v.setStyleSheet("color: #c0392b;")
        self._card_baixo._lbl_v.setStyleSheet("color: #e67e22;")
        for c in (self._card_itens, self._card_custo, self._card_venda,
                  self._card_critico, self._card_baixo):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)

        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)

        self._model = _PosicaoEstoqueTableModel(
            ["Código", "Produto", "Estoque Atual", "Estoque Mínimo", "Status",
             "Valor (Custo)", "Valor (Venda)"]
        )
        lay.addWidget(_tabela(self._model))

    def gerar(self) -> None:
        try:
            dados = queries.get_posicao_estoque()
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados

        total_itens = sum(d["estoque_atual"] for d in dados)
        valor_custo = sum(d["valor_estoque_custo"] for d in dados)
        valor_venda = sum(d["valor_estoque_venda"] for d in dados)
        qtd_crit  = sum(1 for d in dados if d["status"] == "CRÍTICO")
        qtd_baixo = sum(1 for d in dados if d["status"] == "BAIXO")
        self._card_itens._lbl_v.setText(str(total_itens))
        self._card_custo._lbl_v.setText(f"R$ {valor_custo:,.2f}")
        self._card_venda._lbl_v.setText(f"R$ {valor_venda:,.2f}")
        self._card_critico._lbl_v.setText(str(qtd_crit))
        self._card_baixo._lbl_v.setText(str(qtd_baixo))

        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            ax = fig.add_subplot(111)
            menores = sorted(dados, key=lambda d: d["estoque_atual"])[:15]
            if menores:
                nomes    = [d["nome"][:25] for d in menores]
                estoques = [d["estoque_atual"] for d in menores]
                status   = [d["status"] for d in menores]
                cores    = ["#FF4444" if s == "CRÍTICO" else "#FF8800" if s == "BAIXO" else "#44AA44"
                            for s in status]
                ax.barh(nomes, estoques, color=cores)
                ax.set_xlabel("Quantidade em Estoque")
                ax.axvline(x=0, color="red", linewidth=0.5)
                ax.set_title("15 Produtos com Menor Estoque")
            else:
                ax.text(0.5, 0.5, "Sem produtos cadastrados", ha="center",
                        va="center", transform=ax.transAxes, color="#888")
            fig.tight_layout()
            self._canvas.draw()

        rows = [
            [d["codigo"], d["nome"], d["estoque_atual"], d["estoque_minimo"], d["status"],
             f"R$ {d['valor_estoque_custo']:,.2f}", f"R$ {d['valor_estoque_venda']:,.2f}"]
            for d in dados
        ]
        self._model.atualizar(rows)

    def _exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"
        total_itens = sum(d["estoque_atual"] for d in self._dados)
        valor_custo = sum(d["valor_estoque_custo"] for d in self._dados)
        valor_venda = sum(d["valor_estoque_venda"] for d in self._dados)
        qtd_crit  = sum(1 for d in self._dados if d["status"] == "CRÍTICO")
        qtd_baixo = sum(1 for d in self._dados if d["status"] == "BAIXO")
        kpis = [
            {"label": "Total Itens",   "valor": str(total_itens)},
            {"label": "Valor a Custo", "valor": f"R$ {valor_custo:,.2f}"},
            {"label": "Valor a Venda", "valor": f"R$ {valor_venda:,.2f}"},
            {"label": "CRÍTICO",       "valor": str(qtd_crit)},
            {"label": "BAIXO",         "valor": str(qtd_baixo)},
        ]
        rows_tab = [
            [d["codigo"], d["nome"], str(d["estoque_atual"]), str(d["estoque_minimo"]),
             d["status"], f"R$ {d['valor_estoque_custo']:,.2f}", f"R$ {d['valor_estoque_venda']:,.2f}"]
            for d in self._dados
        ]
        secoes: list[dict] = [
            {"tipo": "kpis", "itens": kpis},
            {"tipo": "tabela", "titulo": "Posição de Estoque",
             "colunas": ["Código", "Produto", "Atual", "Mínimo", "Status", "Custo", "Venda"],
             "dados": rows_tab, "larguras": [2, 5, 1.8, 1.8, 2, 2.5, 2.5]},
        ]
        try:
            caminho = Path(tempfile.gettempdir()) / f"posicao_estoque_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Posição de Estoque Atual", "Posição atual", secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


class _SubAbaEstoqueBaixo(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._itens: list[dict] = []
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        row_top = QHBoxLayout()
        btn_atualizar = QPushButton("🔄 Atualizar")
        btn_atualizar.clicked.connect(self.gerar)
        row_top.addWidget(btn_atualizar)
        row_top.addStretch()
        btn_sugestao = QPushButton("📋 Sugestão de Compra")
        btn_sugestao.clicked.connect(self._exportar_sugestao)
        btn_pdf = QPushButton("📄 Exportar PDF")
        btn_pdf.clicked.connect(self._exportar_pdf)
        row_top.addWidget(btn_sugestao)
        row_top.addWidget(btn_pdf)
        lay.addLayout(row_top)

        self._model = _EstoqueTableModel(
            ["Produto", "Categoria", "Estoque Atual", "Estoque Mínimo", "Diferença"]
        )
        lay.addWidget(_tabela(self._model))

        self.gerar()

    def gerar(self) -> None:
        try:
            self._itens = queries.estoque_baixo()
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        rows = [
            [d["nome"], d["categoria"], d["estoque_atual"], d["estoque_minimo"], d["diferenca"]]
            for d in self._itens
        ]
        self._model.atualizar(rows)

    def _exportar_sugestao(self) -> None:
        if not self._itens:
            QMessageBox.information(self, "Sem dados", "Nenhum produto com estoque baixo.")
            return
        exportar_sugestao_compra(self._itens, parent=self)

    def _exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"
        rows_tab = [
            [d["nome"], d["categoria"], str(d["estoque_atual"]),
             str(d["estoque_minimo"]), str(d["diferenca"])]
            for d in self._itens
        ]
        secoes = [{"tipo": "tabela", "titulo": "Produtos abaixo do mínimo",
                   "colunas": ["Produto", "Categoria", "Atual", "Mínimo", "Diferença"],
                   "dados": rows_tab, "larguras": [6, 4, 2.5, 2.5, 2.5]}]
        try:
            caminho = Path(tempfile.gettempdir()) / f"estoque_baixo_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Estoque Baixo", "Posição atual", secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


class _SubAbaConferencia(QWidget):
    """Conferência de estoque: gerar lista, digitar contagem, aplicar ajustes."""

    _COR_SOBRA  = QColor("#d5f5e3")
    _COR_FALTA  = QColor("#fadbd8")
    _COR_IGUAL  = QColor("#eaeaea")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._itens: list[dict] = []
        self._build()
        self.gerar()

    def _build(self) -> None:
        from atalaia.ui.widgets_numericos import SpinBoxSemScroll
        self._SpinBoxSemScroll = SpinBoxSemScroll

        lay = QVBoxLayout(self)

        # Linha superior
        row_top = QHBoxLayout()
        row_top.addWidget(QLabel("Data da conferência:"))
        self._date_conf = QDateEdit(_qdate(date.today()))
        self._date_conf.setCalendarPopup(True)
        self._date_conf.setDisplayFormat("dd/MM/yyyy")
        row_top.addWidget(self._date_conf)

        row_top.addWidget(QLabel("Buscar:"))
        self._busca = QLineEdit()
        self._busca.setPlaceholderText("Nome ou código...")
        self._busca.textChanged.connect(self._filtrar_tabela)
        self._busca.setFixedWidth(200)
        row_top.addWidget(self._busca)

        row_top.addStretch()
        btn_lista = QPushButton("📋 Gerar Lista para Contagem")
        btn_lista.clicked.connect(self._gerar_lista_pdf)
        row_top.addWidget(btn_lista)

        btn_atualizar = QPushButton("🔄 Atualizar")
        btn_atualizar.clicked.connect(self.gerar)
        row_top.addWidget(btn_atualizar)
        lay.addLayout(row_top)

        # Tabela
        self._tabela_w = QTableWidget(0, 5)
        self._tabela_w.setHorizontalHeaderLabels(
            ["Código", "Produto", "Estoque Sistema", "Contagem", "Diferença"]
        )
        self._tabela_w.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._tabela_w.verticalHeader().setVisible(False)
        self._tabela_w.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._tabela_w.setSelectionBehavior(QAbstractItemView.SelectRows)
        lay.addWidget(self._tabela_w)

        # Rodapé
        row_bottom = QHBoxLayout()
        btn_limpar = QPushButton("🧹 Limpar Contagem")
        btn_limpar.clicked.connect(self._limpar_contagem)
        btn_relatorio = QPushButton("📊 Gerar Relatório")
        btn_relatorio.clicked.connect(self._gerar_relatorio)
        btn_ajustar = QPushButton("✅ Aplicar Ajustes")
        btn_ajustar.clicked.connect(self._aplicar_ajustes)
        row_bottom.addWidget(btn_limpar)
        row_bottom.addStretch()
        row_bottom.addWidget(btn_relatorio)
        row_bottom.addWidget(btn_ajustar)
        lay.addLayout(row_bottom)

    def gerar(self) -> None:
        try:
            from atalaia.modules.produtos.service import get_produtos_para_conferencia
            self._itens = get_produtos_para_conferencia()
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            self._itens = []
        self._carregar_tabela()

    def _carregar_tabela(self) -> None:
        self._tabela_w.setRowCount(0)
        for row_idx, item in enumerate(self._itens):
            self._tabela_w.insertRow(row_idx)
            self._tabela_w.setItem(row_idx, 0, QTableWidgetItem(item["codigo"]))
            self._tabela_w.setItem(row_idx, 1, QTableWidgetItem(item["nome"]))
            self._tabela_w.setItem(row_idx, 2, QTableWidgetItem(str(item["estoque_sistema"])))

            spin = self._SpinBoxSemScroll()
            spin.setMinimum(-1)
            spin.setValue(-1)
            spin.setSpecialValueText("—")
            spin.setMaximum(999999)
            spin.valueChanged.connect(lambda val, r=row_idx: self._atualizar_diferenca(r))
            self._tabela_w.setCellWidget(row_idx, 3, spin)

            item_diff = QTableWidgetItem("—")
            item_diff.setTextAlignment(Qt.AlignCenter)
            self._tabela_w.setItem(row_idx, 4, item_diff)

    def _atualizar_diferenca(self, row: int) -> None:
        spin = self._tabela_w.cellWidget(row, 3)
        if spin is None:
            return
        val = spin.value()
        item_diff = self._tabela_w.item(row, 4)
        if item_diff is None:
            return

        if val == -1:
            item_diff.setText("—")
            item_diff.setBackground(QColor("#ffffff"))
            return

        estoque_str = self._tabela_w.item(row, 2)
        estoque_sis = int(estoque_str.text()) if estoque_str else 0
        diff = val - estoque_sis

        if diff > 0:
            item_diff.setText(f"+{diff}")
            item_diff.setBackground(self._COR_SOBRA)
        elif diff < 0:
            item_diff.setText(str(diff))
            item_diff.setBackground(self._COR_FALTA)
        else:
            item_diff.setText("0")
            item_diff.setBackground(self._COR_IGUAL)

    def _filtrar_tabela(self, texto: str) -> None:
        texto = texto.lower()
        for row in range(self._tabela_w.rowCount()):
            nome   = (self._tabela_w.item(row, 1) or QTableWidgetItem("")).text().lower()
            codigo = (self._tabela_w.item(row, 0) or QTableWidgetItem("")).text().lower()
            visivel = not texto or texto in nome or texto in codigo
            self._tabela_w.setRowHidden(row, not visivel)

    def _limpar_contagem(self) -> None:
        for row in range(self._tabela_w.rowCount()):
            spin = self._tabela_w.cellWidget(row, 3)
            if spin:
                spin.setValue(-1)

    def _divergencias(self) -> list[dict]:
        result = []
        for row in range(self._tabela_w.rowCount()):
            spin = self._tabela_w.cellWidget(row, 3)
            if spin is None or spin.value() == -1:
                continue
            contagem = spin.value()
            estoque_str = self._tabela_w.item(row, 2)
            estoque_sis = int(estoque_str.text()) if estoque_str else 0
            if contagem != estoque_sis:
                result.append({
                    "produto_id": self._itens[row]["produto_id"],
                    "codigo":     self._itens[row]["codigo"],
                    "nome":       self._itens[row]["nome"],
                    "sistema":    estoque_sis,
                    "contagem":   contagem,
                    "diff":       contagem - estoque_sis,
                })
        return result

    def _gerar_lista_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        rows_tab = [
            [item["codigo"], item["nome"], item["unidade"], ""]
            for item in self._itens
        ]
        if not rows_tab:
            QMessageBox.information(self, "Sem dados", "Nenhum produto para gerar lista.")
            return

        secoes = [{"tipo": "tabela", "titulo": "Lista de Contagem de Estoque",
                   "colunas": ["Código", "Produto", "Un.", "Qtd Contada"],
                   "dados": rows_tab, "larguras": [3, 9, 2, 3.5]}]
        try:
            data_str = dt.now().strftime("%d/%m/%Y")
            caminho = Path(tempfile.gettempdir()) / f"lista_contagem_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Lista de Contagem de Estoque", data_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))

    def _gerar_relatorio(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio

        divs = self._divergencias()
        if not divs:
            QMessageBox.information(self, "Sem divergências", "Nenhuma divergência encontrada.")
            return

        total_conferidos = sum(
            1 for row in range(self._tabela_w.rowCount())
            if self._tabela_w.cellWidget(row, 3) and self._tabela_w.cellWidget(row, 3).value() != -1
        )

        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        rows_tab = [
            [d["codigo"], d["nome"], str(d["sistema"]), str(d["contagem"]),
             f"+{d['diff']}" if d["diff"] > 0 else str(d["diff"]),
             "SOBRA" if d["diff"] > 0 else "FALTA"]
            for d in divs
        ]
        pct_div = round(len(divs) / max(total_conferidos, 1) * 100, 1)
        rodape_texto = (
            f"Total conferidos: {total_conferidos} | "
            f"Com divergência: {len(divs)} ({pct_div}%) | "
            f"Sem divergência: {total_conferidos - len(divs)}"
        )
        secoes = [
            {"tipo": "tabela", "titulo": "Divergências encontradas",
             "colunas": ["Código", "Produto", "Sistema", "Contagem", "Diferença", "Ação"],
             "dados": rows_tab, "larguras": [2.5, 6, 2, 2, 2.5, 2.5]},
            {"tipo": "texto", "conteudo": rodape_texto},
        ]
        q = self._date_conf.date()
        data_str = f"{q.day():02d}/{q.month():02d}/{q.year()}"
        try:
            caminho = Path(tempfile.gettempdir()) / f"conferencia_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Relatório de Conferência de Estoque", data_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))

    def _aplicar_ajustes(self) -> None:
        divergencias = []
        for row in range(self._tabela_w.rowCount()):
            spin = self._tabela_w.cellWidget(row, 3)
            if spin is None or spin.value() == -1:
                continue
            contagem    = spin.value()
            estoque_str = self._tabela_w.item(row, 2)
            estoque_sis = int(estoque_str.text()) if estoque_str else 0
            if contagem != estoque_sis:
                divergencias.append({
                    "produto_id": self._itens[row]["produto_id"],
                    "contagem":   contagem,
                })

        if not divergencias:
            QMessageBox.information(self, "Sem divergências",
                                    "Nenhuma divergência encontrada. Estoque está correto.")
            return

        q = self._date_conf.date()
        data_conf = date(q.year(), q.month(), q.day())

        resp = QMessageBox.question(
            self, "Confirmar Ajuste de Estoque",
            f"Serão ajustados {len(divergencias)} produto(s).\n\n"
            "Esta ação atualizará o estoque do sistema para os valores contados.\n\n"
            "Deseja continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return

        try:
            from atalaia.modules.produtos.service import ajustar_estoque
            for item in divergencias:
                ajustar_estoque(
                    produto_id=item["produto_id"],
                    novo_estoque=item["contagem"],
                    motivo=f"Conferência de estoque em {data_conf}",
                )
        except Exception as e:
            QMessageBox.critical(self, "Erro ao ajustar", str(e))
            return

        QMessageBox.information(self, "Ajuste concluído",
                                f"{len(divergencias)} produto(s) ajustado(s) com sucesso.")
        self.gerar()


# ═══════════════════════════════════════════════════════════════════════════════
# ABA ESTOQUE (wrapper)
# ═══════════════════════════════════════════════════════════════════════════════

class _AbaEstoque(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self._tabs = QTabWidget()
        self._sub_posicao    = _SubAbaPosicaoEstoque()
        self._sub_estoque_bx = _SubAbaEstoqueBaixo()
        self._sub_conferencia = _SubAbaConferencia()

        self._tabs.addTab(self._sub_posicao,     "🏭 Posição Atual")
        self._tabs.addTab(self._sub_estoque_bx,  "📦 Estoque Baixo")
        self._tabs.addTab(self._sub_conferencia, "🔍 Conferência")
        lay.addWidget(self._tabs)


# ═══════════════════════════════════════════════════════════════════════════════
# ABA FLUXO DE CAIXA
# ═══════════════════════════════════════════════════════════════════════════════

class _AbaFluxoCaixa(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   dict              = {}
        self._periodo: tuple[date, date] = (date.today(), date.today())
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        linha = QHBoxLayout()
        self._filtro = _PainelPeriodo()
        self._filtro.on_gerar(self.gerar)
        linha.addWidget(self._filtro)
        linha.addStretch()
        btn_gerar = QPushButton("Gerar")
        btn_gerar.clicked.connect(self.gerar)
        linha.addWidget(btn_gerar)
        btn_pdf = QPushButton("📄 Exportar PDF")
        btn_pdf.clicked.connect(self._exportar_pdf)
        linha.addWidget(btn_pdf)
        lay.addLayout(linha)

        row_cards = QHBoxLayout()
        self._card_ent   = _card("Total Entradas", "R$ 0,00")
        self._card_sai   = _card("Total Saídas", "R$ 0,00")
        self._card_saldo = _card("Saldo do Período", "R$ 0,00")
        for c in (self._card_ent, self._card_sai, self._card_saldo):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)

        self._canvas = _canvas_vazio()
        lay.addWidget(self._canvas)

        self._model = _DictTableModel(["Forma", "Entradas"])
        lay.addWidget(_tabela(self._model))

    def gerar(self) -> None:
        ini, fim = self._filtro.periodo()
        self._periodo = (ini, fim)
        try:
            dados = queries.fluxo_de_caixa(ini, fim)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return

        self._card_ent._lbl_v.setText(f"R$ {dados['entradas_total']:,.2f}")
        self._card_sai._lbl_v.setText(f"R$ {dados['saidas_total']:,.2f}")
        saldo = dados["saldo"]
        self._card_saldo._lbl_v.setText(f"R$ {saldo:,.2f}")
        self._card_saldo._lbl_v.setStyleSheet(
            "color: #27ae60;" if saldo >= 0 else "color: #c0392b;"
        )

        por_dia = dados.get("por_dia", [])
        if _MPL:
            fig = self._canvas.figure
            fig.clear()
            ax = fig.add_subplot(111)
            if por_dia:
                datas    = [r["data"] for r in por_dia]
                entradas = [float(r["entrada"]) for r in por_dia]
                saidas   = [float(r["saida"]) for r in por_dia]
                x = range(len(datas))
                ax.bar(x, entradas, label="Entradas", color="#27ae60", alpha=0.8)
                ax.bar(x, [-s for s in saidas], label="Saídas", color="#c0392b", alpha=0.8)
                ax.set_xticks(list(x))
                ax.set_xticklabels(datas, rotation=30, ha="right")
                ax.legend()
            else:
                ax.text(0.5, 0.5, "Sem dados no período", ha="center",
                        va="center", transform=ax.transAxes, color="#888")
            ax.set_title("Entradas vs Saídas por dia")
            fig.tight_layout()
            self._canvas.draw()

        self._dados = dados
        por_forma = dados.get("por_forma", {})
        rows = [[f.capitalize(), f"R$ {v:,.2f}"] for f, v in por_forma.items()]
        self._model.atualizar(rows)

    def _exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio, matplotlib_para_bytes
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        dados = self._dados
        kpis = [
            {"label": "Total Entradas", "valor": f"R$ {dados.get('entradas_total', 0):,.2f}"},
            {"label": "Total Saídas",   "valor": f"R$ {dados.get('saidas_total', 0):,.2f}"},
            {"label": "Saldo",          "valor": f"R$ {dados.get('saldo', 0):,.2f}"},
        ]
        por_dia  = dados.get("por_dia", [])
        rows_tab = [
            [r["data"], f"R$ {r['entrada']:,.2f}", f"R$ {r['saida']:,.2f}",
             f"R$ {r['entrada'] - r['saida']:,.2f}"]
            for r in por_dia
        ]
        secoes: list[dict] = [{"tipo": "kpis", "itens": kpis}]
        if _MPL and hasattr(self._canvas, "figure"):
            try:
                secoes.append({"tipo": "grafico", "titulo": "Entradas vs Saídas",
                                "imagem_bytes": matplotlib_para_bytes(self._canvas.figure)})
            except Exception:
                pass
        if rows_tab:
            secoes.append({"tipo": "tabela", "titulo": "Movimentação Diária",
                            "colunas": ["Data", "Entradas", "Saídas", "Saldo Dia"],
                            "dados": rows_tab, "larguras": [4, 4, 4, 4.5]})
        por_forma  = dados.get("por_forma", {})
        rows_forma = [[f.capitalize(), f"R$ {v:,.2f}"] for f, v in por_forma.items()]
        if rows_forma:
            secoes.append({"tipo": "tabela", "titulo": "Entradas por Forma de Pagamento",
                            "colunas": ["Forma", "Valor"], "dados": rows_forma,
                            "larguras": [8, 8.5]})
        try:
            caminho = Path(tempfile.gettempdir()) / f"fluxo_caixa_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Fluxo de Caixa", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


# ═══════════════════════════════════════════════════════════════════════════════
# ABA CONTAS (unificada)
# ═══════════════════════════════════════════════════════════════════════════════

class _AbaContas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados:   dict              = {}
        self._periodo: tuple[date, date] = (date.today(), date.today())
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        # ── Filtros ──
        linha1 = QHBoxLayout()
        self._filtro = _PainelPeriodo()
        self._filtro.on_gerar(self.gerar)
        linha1.addWidget(self._filtro)
        linha1.addStretch()
        btn_gerar = QPushButton("Gerar")
        btn_gerar.clicked.connect(self.gerar)
        linha1.addWidget(btn_gerar)
        btn_pdf = QPushButton("📄 Exportar PDF")
        btn_pdf.clicked.connect(self._exportar_pdf)
        linha1.addWidget(btn_pdf)
        lay.addLayout(linha1)

        # ── Radio buttons ──
        linha2 = QHBoxLayout()
        self._rb_todas    = QRadioButton("Todas")
        self._rb_pagar    = QRadioButton("A Pagar")
        self._rb_receber  = QRadioButton("A Receber")
        self._rb_todas.setChecked(True)
        self._btn_group = QButtonGroup(self)
        self._btn_group.addButton(self._rb_todas,   0)
        self._btn_group.addButton(self._rb_pagar,   1)
        self._btn_group.addButton(self._rb_receber, 2)
        self._btn_group.idClicked.connect(self._on_tipo_change)
        for rb in (self._rb_todas, self._rb_pagar, self._rb_receber):
            linha2.addWidget(rb)
        linha2.addStretch()
        lay.addLayout(linha2)

        # ── KPIs (4 cards, conteúdo muda com radio) ──
        row_cards = QHBoxLayout()
        self._card0 = _card("—", "—")
        self._card1 = _card("—", "—")
        self._card2 = _card("—", "—")
        self._card3 = _card("—", "—")
        for c in (self._card0, self._card1, self._card2, self._card3):
            row_cards.addWidget(c)
        lay.addLayout(row_cards)

        # ── Área de tabelas (stacked) ──
        self._stack = QStackedWidget()

        # Index 0 — Todas (splitter)
        w_todas = QWidget()
        lay_todas = QVBoxLayout(w_todas)
        lay_todas.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Horizontal)

        w_pagar = QWidget()
        lp = QVBoxLayout(w_pagar)
        lp.addWidget(QLabel("<b>Contas a Pagar</b>"))
        self._model_pagar = _ContaTableModel(["Descrição", "Vencimento", "Total", "Pago", "Status"])
        lp.addWidget(_tabela(self._model_pagar))
        splitter.addWidget(w_pagar)

        w_receber = QWidget()
        lr = QVBoxLayout(w_receber)
        lr.addWidget(QLabel("<b>Contas a Receber</b>"))
        self._model_receber = _ContaTableModel(["Descrição", "Vencimento", "Total", "Pago", "Status"])
        lr.addWidget(_tabela(self._model_receber))
        splitter.addWidget(w_receber)

        lay_todas.addWidget(splitter)
        self._stack.addWidget(w_todas)

        # Index 1 — A Pagar
        w_so_pagar = QWidget()
        lsp = QVBoxLayout(w_so_pagar)
        lsp.setContentsMargins(0, 0, 0, 0)
        self._model_pagar2 = _ContaTableModel(["Descrição", "Vencimento", "Total", "Pago", "Status"])
        lsp.addWidget(_tabela(self._model_pagar2))
        self._stack.addWidget(w_so_pagar)

        # Index 2 — A Receber
        w_so_receber = QWidget()
        lsr = QVBoxLayout(w_so_receber)
        lsr.setContentsMargins(0, 0, 0, 0)
        self._model_receber2 = _ContaTableModel(["Descrição", "Vencimento", "Total", "Pago", "Status"])
        lsr.addWidget(_tabela(self._model_receber2))
        self._stack.addWidget(w_so_receber)

        lay.addWidget(self._stack)

    def _on_tipo_change(self, idx: int) -> None:
        self._stack.setCurrentIndex(idx)
        self._atualizar_kpis()

    def _atualizar_kpis(self) -> None:
        idx = self._btn_group.checkedId()
        pagar   = self._dados.get("pagar",   {})
        receber = self._dados.get("receber", {})

        if idx == 0:  # Todas
            total_pagar   = (pagar.get("total_pendente", 0)
                             + pagar.get("total_vencido", 0)
                             + pagar.get("total_pago", 0))
            total_receber = (receber.get("total_pendente", 0)
                             + receber.get("total_vencido", 0)
                             + receber.get("total_pago", 0))
            saldo     = float(total_receber) - float(total_pagar)
            self._card0._lbl_v.setText(f"R$ {saldo:,.2f}")
            self._card1._lbl_v.setText(f"R$ {float(total_receber):,.2f}")
            self._card2._lbl_v.setText(f"R$ {float(total_pagar):,.2f}")
            self._card3._lbl_v.setText(f"R$ {saldo:,.2f}")
            for c, l in zip(
                (self._card0, self._card1, self._card2, self._card3),
                ("Saldo Líquido", "Total a Receber", "Total a Pagar", "Resultado"),
            ):
                c._lbl_l = c.layout().itemAt(1).widget()
                c._lbl_l.setText(l)
        elif idx == 1:  # A Pagar
            self._card0._lbl_v.setText(f"R$ {float(pagar.get('total_pendente', 0)):,.2f}")
            self._card1._lbl_v.setText(f"R$ {float(pagar.get('total_vencido', 0)):,.2f}")
            self._card2._lbl_v.setText(f"R$ {float(pagar.get('total_pago', 0)):,.2f}")
            total = (float(pagar.get("total_pendente", 0))
                     + float(pagar.get("total_vencido", 0))
                     + float(pagar.get("total_pago", 0)))
            self._card3._lbl_v.setText(f"R$ {total:,.2f}")
            for c, l in zip(
                (self._card0, self._card1, self._card2, self._card3),
                ("Em Aberto", "Vencido", "Já Pago", "Total a Pagar"),
            ):
                c._lbl_l = c.layout().itemAt(1).widget()
                c._lbl_l.setText(l)
        else:  # A Receber
            self._card0._lbl_v.setText(f"R$ {float(receber.get('total_pendente', 0)):,.2f}")
            self._card1._lbl_v.setText(f"R$ {float(receber.get('total_vencido', 0)):,.2f}")
            self._card2._lbl_v.setText(f"R$ {float(receber.get('total_pago', 0)):,.2f}")
            total = (float(receber.get("total_pendente", 0))
                     + float(receber.get("total_vencido", 0))
                     + float(receber.get("total_pago", 0)))
            self._card3._lbl_v.setText(f"R$ {total:,.2f}")
            for c, l in zip(
                (self._card0, self._card1, self._card2, self._card3),
                ("Em Aberto", "Vencido", "Já Recebido", "Total a Receber"),
            ):
                c._lbl_l = c.layout().itemAt(1).widget()
                c._lbl_l.setText(l)

    def gerar(self) -> None:
        ini, fim = self._filtro.periodo()
        self._periodo = (ini, fim)
        try:
            dados = queries.contas_a_pagar_receber(ini, fim)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._dados = dados
        pagar   = dados["pagar"]
        receber = dados["receber"]
        self._model_pagar.atualizar_contas(pagar["itens"])
        self._model_pagar2.atualizar_contas(pagar["itens"])
        self._model_receber.atualizar_contas(receber["itens"])
        self._model_receber2.atualizar_contas(receber["itens"])
        self._atualizar_kpis()

    def _exportar_pdf(self) -> None:
        import os, tempfile
        from pathlib import Path
        from datetime import datetime as dt
        from atalaia.utils.pdf_relatorio import gerar_pdf_relatorio
        try:
            from atalaia.modules.configuracoes.service import get_dados_empresa
            empresa = get_dados_empresa().get("nome", "Atalaia")
        except Exception:
            empresa = "Atalaia"

        ini, fim = self._periodo
        periodo_str = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        dados   = self._dados
        pagar   = dados.get("pagar",   {})
        receber = dados.get("receber", {})

        def _rows_contas(grupo: dict) -> list:
            return [
                [item["descricao"], item["vencimento"],
                 f"R$ {item['valor_total']:,.2f}",
                 f"R$ {item['valor_pago']:,.2f}",
                 item["status"].replace("_", " ")]
                for item in grupo.get("itens", [])
            ]

        kpis_p = [
            {"label": "Pendente", "valor": f"R$ {float(pagar.get('total_pendente', 0)):,.2f}"},
            {"label": "Vencido",  "valor": f"R$ {float(pagar.get('total_vencido', 0)):,.2f}"},
            {"label": "Pago",     "valor": f"R$ {float(pagar.get('total_pago', 0)):,.2f}"},
        ]
        kpis_r = [
            {"label": "Pendente",  "valor": f"R$ {float(receber.get('total_pendente', 0)):,.2f}"},
            {"label": "Vencido",   "valor": f"R$ {float(receber.get('total_vencido', 0)):,.2f}"},
            {"label": "Recebido",  "valor": f"R$ {float(receber.get('total_pago', 0)):,.2f}"},
        ]
        secoes = [
            {"tipo": "texto", "conteudo": "<b>Contas a Pagar</b>"},
            {"tipo": "kpis",  "itens": kpis_p},
            {"tipo": "tabela", "titulo": "Detalhamento — Contas a Pagar",
             "colunas": ["Descrição", "Vencimento", "Total", "Pago", "Status"],
             "dados": _rows_contas(pagar), "larguras": [6, 3, 3, 3, 2.5]},
            {"tipo": "texto", "conteudo": "<b>Contas a Receber</b>"},
            {"tipo": "kpis",  "itens": kpis_r},
            {"tipo": "tabela", "titulo": "Detalhamento — Contas a Receber",
             "colunas": ["Descrição", "Vencimento", "Total", "Pago", "Status"],
             "dados": _rows_contas(receber), "larguras": [6, 3, 3, 3, 2.5]},
        ]
        try:
            caminho = Path(tempfile.gettempdir()) / f"contas_{dt.now():%Y%m%d_%H%M%S}.pdf"
            gerar_pdf_relatorio("Contas a Pagar/Receber", periodo_str, secoes, caminho, empresa)
            os.startfile(str(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar PDF", str(e))


# ═══════════════════════════════════════════════════════════════════════════════
# TELA PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

class TelaRelatorios(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self.tabWidget = QTabWidget()

        self._aba_vendas   = _AbaVendas()
        self._aba_estoque  = _AbaEstoque()
        self._aba_fluxo    = _AbaFluxoCaixa()
        self._aba_contas   = _AbaContas()

        self.tabWidget.addTab(self._aba_vendas,  "📊 Vendas")
        self.tabWidget.addTab(self._aba_estoque, "📦 Estoque")
        self.tabWidget.addTab(self._aba_fluxo,   "💰 Fluxo de Caixa")
        self.tabWidget.addTab(self._aba_contas,  "📋 Contas")

        lay.addWidget(self.tabWidget)
