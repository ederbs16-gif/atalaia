"""PDV — Frente de Caixa."""
from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from atalaia.config_local import ConfigLocal
from atalaia.modules.financeiro.exceptions import CaixaNaoAbertoError
from atalaia.modules.pdv import venda_service
from atalaia.modules.pdv.exceptions import (
    DescontoInvalidoError,
    PagamentoInsuficienteError,
    VendaJaFinalizadaError,
    VendaNaoEncontradaError,
)
from atalaia.modules.produtos.exceptions import EstoqueInsuficienteError
from atalaia.ui.widgets_numericos import DoubleSpinBoxSemScroll, SpinBoxSemScroll

_FORMAS = [
    ("dinheiro", "💵 Dinheiro"),
    ("pix", "📱 PIX"),
    ("debito", "💳 Débito"),
    ("credito", "💳 Crédito"),
]

_ATALHOS = [
    ("F2", "Procurar"),
    ("F3", "Busca Cliente"),
    ("F4", "Cancela Item"),
    ("F5", "Cancela Venda"),
    ("F6", "Consulta Preço"),
    ("F7", "Finaliza/Confirma"),
    ("F8", "Importar Orç."),
    ("F9", "Devolução"),
]


def _fmt(valor) -> str:
    return f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class ValorPagoSpinBox(DoubleSpinBoxSemScroll):
    """SpinBox de valor de pagamento que emite sinal ao pressionar Enter."""
    enter_pressionado = Signal()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.enter_pressionado.emit()
        else:
            super().keyPressEvent(event)


class TelaPDV(QWidget):
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PDV — Frente de Caixa")
        self._venda_id: int | None = None
        self._cliente_id: int | None = None
        self._produto_selecionado: dict | None = None
        self._em_finalizacao: bool = False
        self._atualizando_desconto: bool = False
        self._verificacao_rascunho_feita: bool = False
        cfg = ConfigLocal.instancia()
        self._fonte_itens = int(cfg.get("pdv", "fonte_itens", "16"))
        self._setup_ui()
        self._setup_shortcuts()
        self._nova_venda()  # inicializa UI; _verificar_venda_pendente sobrescreve se houver pendente

    # ── Construção da UI ──────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)
        root.addWidget(self._build_toolbar())
        root.addWidget(self._build_atalhos_bar())
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._build_painel_esquerdo())
        splitter.addWidget(self._build_painel_direito())
        splitter.setSizes([620, 400])
        root.addWidget(splitter)

    def _build_toolbar(self) -> QWidget:
        w = QFrame()
        w.setFrameShape(QFrame.Shape.StyledPanel)
        w.setStyleSheet("background: #1a1a2e; padding: 2px;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 4, 8, 4)

        lbl = QLabel("🏪  FRENTE DE CAIXA — ATALAIA")
        f = QFont()
        f.setBold(True)
        f.setPointSize(13)
        lbl.setFont(f)
        lbl.setStyleSheet("color: white;")
        lay.addWidget(lbl)
        lay.addStretch()

        self._lbl_venda = QLabel("Venda: —")
        self._lbl_venda.setStyleSheet("color: #aaffaa; font-weight: bold; margin-right: 16px;")
        lay.addWidget(self._lbl_venda)

        self._lbl_cliente = QLabel("Cliente: Anônimo")
        self._lbl_cliente.setStyleSheet("color: #aaaaff; margin-right: 16px;")
        lay.addWidget(self._lbl_cliente)

        btn = QPushButton("✕ Fechar")
        btn.setStyleSheet("color: white; background: #c0392b; padding: 4px 10px; border: none;")
        btn.clicked.connect(self.close)
        lay.addWidget(btn)
        return w

    def _build_atalhos_bar(self) -> QWidget:
        w = QFrame()
        w.setFrameShape(QFrame.Shape.StyledPanel)
        w.setStyleSheet("background: #2c2c2c;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 2, 8, 2)
        lay.setSpacing(0)
        for i, (tecla, desc) in enumerate(_ATALHOS):
            if i > 0:
                sep = QLabel("│")
                sep.setStyleSheet("color: #555; padding: 0 4px;")
                lay.addWidget(sep)
            lbl = QLabel(f"<b style='color:#FF6600'>{tecla}</b>"
                         f"<span style='color:#cccccc'> {desc}</span>")
            lbl.setStyleSheet("font-size: 11px; padding: 2px 4px;")
            lay.addWidget(lbl)
        lay.addStretch()
        return w

    def _build_painel_esquerdo(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 4, 0)

        hdr_lbl = QLabel("ITENS DA VENDA")
        f = QFont()
        f.setBold(True)
        f.setPointSize(11)
        hdr_lbl.setFont(f)
        lay.addWidget(hdr_lbl)

        self._tabela_itens = QTableWidget()
        self._tabela_itens.setColumnCount(6)
        self._tabela_itens.setHorizontalHeaderLabels(["#", "Produto", "Qtd", "Preço", "Total", ""])
        hdr = self._tabela_itens.horizontalHeader()
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col, w_px in [(0, 40), (2, 60), (3, 100), (4, 110), (5, 36)]:
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self._tabela_itens.setColumnWidth(col, w_px)

        fonte = QFont()
        fonte.setPointSize(self._fonte_itens)
        self._tabela_itens.setFont(fonte)
        self._tabela_itens.verticalHeader().setDefaultSectionSize(36)
        self._tabela_itens.verticalHeader().setVisible(False)
        self._tabela_itens.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._tabela_itens.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tabela_itens.cellClicked.connect(self._on_clique_item)
        self._tabela_itens.cellDoubleClicked.connect(self._on_duplo_clique_item)
        lay.addWidget(self._tabela_itens)
        return w

    def _build_painel_direito(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 0, 0, 0)
        lay.setSpacing(8)

        # Área de lançamento — desabilitada na fase de finalização
        self._area_lancamento = self._build_grupo_produto()
        lay.addWidget(self._area_lancamento)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(sep)

        # Total em destaque
        self._label_total = QLabel("R$ 0,00")
        self._label_total.setStyleSheet("""
            QLabel {
                font-size: 48px;
                font-weight: bold;
                color: #FF6600;
                background: #1a1a1a;
                border: 2px solid #FF6600;
                border-radius: 8px;
                padding: 8px 16px;
            }
        """)
        self._label_total.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        lay.addWidget(self._label_total)

        self._lbl_subtotal = QLabel("Subtotal: R$ 0,00")
        self._lbl_desconto = QLabel("Desconto: R$ 0,00")
        for l in (self._lbl_subtotal, self._lbl_desconto):
            l.setStyleSheet("color: #888; font-size: 11px;")
            lay.addWidget(l)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(sep2)

        # Grupo desconto — só habilitado na fase de finalização
        self._grupo_desconto = self._build_grupo_desconto()
        lay.addWidget(self._grupo_desconto)

        # Área de pagamento — só habilitada na fase de finalização
        self._area_pagamento = self._build_grupo_pagamento()
        lay.addWidget(self._area_pagamento)

        # Botão Voltar — só visível na fase de finalização
        self._btn_voltar = QPushButton("← Voltar ao Lançamento")
        self._btn_voltar.setStyleSheet("padding: 5px; color: #888;")
        self._btn_voltar.setVisible(False)
        self._btn_voltar.clicked.connect(self._sair_fase_finalizacao)
        lay.addWidget(self._btn_voltar)

        self._btn_finalizar = QPushButton("Finalizar Venda  (F7)")
        self._btn_finalizar.setMinimumHeight(44)
        self._btn_finalizar.setStyleSheet(
            "background-color: #27ae60; color: white; font-size: 15px; font-weight: bold;"
        )
        self._btn_finalizar.clicked.connect(self._on_btn_finalizar)
        lay.addWidget(self._btn_finalizar)

        self._btn_cancelar = QPushButton("CANCELAR VENDA  (F5)")
        self._btn_cancelar.setStyleSheet(
            "background-color: #c0392b; color: white; padding: 6px; font-weight: bold;"
        )
        self._btn_cancelar.clicked.connect(self._cancelar_venda)
        lay.addWidget(self._btn_cancelar)
        return w

    def _build_grupo_produto(self) -> QGroupBox:
        grp = QGroupBox("Cód. Barras / Produto")
        lay = QVBoxLayout(grp)

        self._campo_codigo = QLineEdit()
        self._campo_codigo.setPlaceholderText("Código de barras ou nome — Enter para buscar")
        self._campo_codigo.returnPressed.connect(self._on_codigo_enter)
        lay.addWidget(self._campo_codigo)

        row = QHBoxLayout()
        row.addWidget(QLabel("Qtd:"))
        self._campo_qtd = SpinBoxSemScroll()
        self._campo_qtd.setMinimum(1)
        self._campo_qtd.setMaximum(99999)
        self._campo_qtd.setValue(1)
        self._campo_qtd.setMinimumWidth(90)
        self._campo_qtd.setFixedWidth(90)
        self._campo_qtd.lineEdit().returnPressed.connect(self._lancar_item)
        row.addWidget(self._campo_qtd)
        row.addStretch()
        lay.addLayout(row)

        btn_lancar = QPushButton("⊕  LANÇAR")
        btn_lancar.setStyleSheet("font-weight: bold; font-size: 13px; padding: 6px;")
        btn_lancar.clicked.connect(self._lancar_item)
        lay.addWidget(btn_lancar)
        return grp

    def _build_grupo_desconto(self) -> QGroupBox:
        """Desconto sobre o total da venda — reutiliza aplicar_desconto() do service."""
        grp = QGroupBox("Desconto")
        lay = QHBoxLayout(grp)

        lay.addWidget(QLabel("R$:"))
        self._spin_desc_rs = DoubleSpinBoxSemScroll()
        self._spin_desc_rs.setMinimum(0)
        self._spin_desc_rs.setMaximum(999999)
        self._spin_desc_rs.setDecimals(2)
        self._spin_desc_rs.valueChanged.connect(self._on_desc_rs_changed)
        lay.addWidget(self._spin_desc_rs)

        lay.addWidget(QLabel("%:"))
        self._spin_desc_pct = DoubleSpinBoxSemScroll()
        self._spin_desc_pct.setMinimum(0)
        self._spin_desc_pct.setMaximum(100)
        self._spin_desc_pct.setDecimals(2)
        self._spin_desc_pct.valueChanged.connect(self._on_desc_pct_changed)
        lay.addWidget(self._spin_desc_pct)

        btn_aplicar = QPushButton("Aplicar")
        btn_aplicar.clicked.connect(self._aplicar_desconto)
        lay.addWidget(btn_aplicar)

        grp.setEnabled(False)
        return grp

    def _build_grupo_pagamento(self) -> QGroupBox:
        grp = QGroupBox("Pagamento")
        lay = QVBoxLayout(grp)

        row_forma = QHBoxLayout()
        self._combo_forma = QComboBox()
        for forma, rotulo in _FORMAS:
            self._combo_forma.addItem(rotulo, userData=forma)
        row_forma.addWidget(self._combo_forma, 1)

        self._campo_valor_pag = ValorPagoSpinBox()
        self._campo_valor_pag.setMinimum(0)
        self._campo_valor_pag.setMaximum(999999)
        self._campo_valor_pag.setDecimals(2)
        self._campo_valor_pag.setValue(0)
        self._campo_valor_pag.enter_pressionado.connect(self._adicionar_pagamento)
        row_forma.addWidget(self._campo_valor_pag, 1)

        btn_add = QPushButton("+")
        btn_add.setFixedWidth(36)
        btn_add.setToolTip("Adicionar pagamento")
        btn_add.clicked.connect(self._adicionar_pagamento)
        row_forma.addWidget(btn_add)
        lay.addLayout(row_forma)

        self._tabela_pag = QTableWidget()
        self._tabela_pag.setColumnCount(3)
        self._tabela_pag.setHorizontalHeaderLabels(["Forma", "Valor", ""])
        phdr = self._tabela_pag.horizontalHeader()
        phdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        phdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        phdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self._tabela_pag.setColumnWidth(1, 100)
        self._tabela_pag.setColumnWidth(2, 36)
        self._tabela_pag.verticalHeader().setVisible(False)
        self._tabela_pag.setMaximumHeight(110)
        self._tabela_pag.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tabela_pag.cellClicked.connect(self._on_clique_pagamento)
        lay.addWidget(self._tabela_pag)

        _estilo_pag = "font-size: 14px; font-weight: bold;"
        self._lbl_total_pago = QLabel("Pago: R$ 0,00")
        self._lbl_total_pago.setStyleSheet(_estilo_pag)
        self._lbl_restante = QLabel("Restante: R$ 0,00")
        self._lbl_restante.setStyleSheet(_estilo_pag + " color: #FF4444;")
        self._lbl_troco = QLabel("Troco: R$ 0,00")
        self._lbl_troco.setStyleSheet(_estilo_pag)
        for l in (self._lbl_total_pago, self._lbl_restante, self._lbl_troco):
            lay.addWidget(l)

        grp.setEnabled(False)
        return grp

    # ── Shortcuts ─────────────────────────────────────────────────────────────

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("F2"), self).activated.connect(self._abrir_busca_produto)
        QShortcut(QKeySequence("F3"), self).activated.connect(self._buscar_cliente)
        QShortcut(QKeySequence("F4"), self).activated.connect(self._cancelar_item_selecionado)
        QShortcut(QKeySequence("F5"), self).activated.connect(self._cancelar_venda)
        QShortcut(QKeySequence("F6"), self).activated.connect(self._consultar_preco)
        QShortcut(QKeySequence("F7"), self).activated.connect(self._on_f7)
        QShortcut(QKeySequence("F8"), self).activated.connect(self._importar_orcamento)
        QShortcut(QKeySequence("F9"), self).activated.connect(self._abrir_devolucao)

    # ── Two-phase finalization ────────────────────────────────────────────────

    def _on_f7(self) -> None:
        if self._em_finalizacao:
            self._confirmar_venda()
        else:
            self._entrar_fase_finalizacao()

    def _on_btn_finalizar(self) -> None:
        self._on_f7()

    def _entrar_fase_finalizacao(self) -> None:
        if self._venda_id is None:
            return
        try:
            totais = venda_service.calcular_totais(self._venda_id)
            if totais["subtotal"] == 0:
                QMessageBox.warning(self, "Venda vazia",
                                    "Adicione produtos antes de finalizar.")
                return
        except Exception:
            pass
        self._em_finalizacao = True
        self._area_lancamento.setEnabled(False)
        self._area_pagamento.setEnabled(True)
        self._grupo_desconto.setEnabled(True)
        self._btn_voltar.setVisible(True)
        self._btn_finalizar.setText("Confirmar Venda")
        self._recarregar()
        # Preencher campo com total restante para agilizar pagamento único
        try:
            t = venda_service.calcular_totais(self._venda_id)
            self._campo_valor_pag.setValue(float(t["falta_pagar"]))
        except Exception:
            pass
        self._campo_valor_pag.setFocus()
        self._campo_valor_pag.selectAll()

    def _sair_fase_finalizacao(self) -> None:
        self._em_finalizacao = False
        self._area_lancamento.setEnabled(True)
        self._area_pagamento.setEnabled(False)
        self._grupo_desconto.setEnabled(False)
        self._btn_voltar.setVisible(False)
        self._btn_finalizar.setText("Finalizar Venda  (F7)")
        self._btn_finalizar.setEnabled(True)
        self._campo_codigo.setFocus()

    # ── Recovery via rascunho local ───────────────────────────────────────────

    def _verificar_rascunho(self) -> None:
        from atalaia.modules.pdv.rascunho import rascunho_info, rascunho_limpar

        info = rascunho_info()
        if info is None:
            return

        qtd = info["qtd_itens"]
        total = info["total"]
        salvo_em = info["salvo_em"][:16].replace("T", " ") if info.get("salvo_em") else ""

        resp = QMessageBox.question(
            self,
            "Venda Não Finalizada",
            f"Existe uma venda anterior não finalizada:\n\n"
            f"  Itens: {qtd}\n"
            f"  Total: {_fmt(total)}\n"
            f"  Salva em: {salvo_em}\n\n"
            "Deseja recuperá-la?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )

        if resp == QMessageBox.StandardButton.Yes:
            venda_id = info.get("venda_id")
            if venda_id is not None and venda_id != self._venda_id:
                try:
                    venda_service.cancelar_venda(self._venda_id)
                except Exception:
                    pass
                try:
                    venda = venda_service.obter_venda(venda_id)
                    self._venda_id = venda_id
                    self._cliente_id = venda.cliente_id
                    nome_cli = venda.cliente.nome if venda.cliente else "Anônimo"
                    self._lbl_venda.setText(f"Venda: #{venda_id}")
                    self._lbl_cliente.setText(f"Cliente: {nome_cli}")
                    self._recarregar()
                    return
                except Exception:
                    rascunho_limpar()
            # mesma venda já carregada — apenas recarrega
            self._recarregar()
        else:
            rascunho_limpar()

    def _salvar_rascunho(self) -> None:
        if self._venda_id is None:
            return
        try:
            from atalaia.modules.pdv.rascunho import rascunho_salvar
            venda = venda_service.obter_venda(self._venda_id)
            itens = [
                {
                    "nome": item.produto.nome if item.produto else f"Produto #{item.produto_id}",
                    "quantidade": item.quantidade,
                    "preco_unitario": float(item.preco_unitario),
                    "total": float(item.quantidade * item.preco_unitario),
                }
                for item in venda.itens
            ]
            rascunho_salvar(itens, venda_id=self._venda_id)
        except Exception:
            pass

    # ── Venda lifecycle ───────────────────────────────────────────────────────

    def _nova_venda(self) -> None:
        try:
            venda = venda_service.iniciar_venda()
        except CaixaNaoAbertoError as e:
            QMessageBox.critical(self, "Caixa fechado", str(e))
            self._venda_id = None
            self._lbl_venda.setText("CAIXA FECHADO")
            return
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao iniciar venda: {e}")
            self._venda_id = None
            return

        self._venda_id = venda.id
        self._cliente_id = None
        self._produto_selecionado = None
        self._lbl_venda.setText(f"Venda: #{venda.id}")
        self._lbl_cliente.setText("Cliente: Anônimo")
        self._tabela_itens.setRowCount(0)
        self._tabela_pag.setRowCount(0)
        self._label_total.setText("R$ 0,00")
        self._lbl_subtotal.setText("Subtotal: R$ 0,00")
        self._lbl_desconto.setText("Desconto: R$ 0,00")
        self._lbl_total_pago.setText("Pago: R$ 0,00")
        self._lbl_restante.setText("Restante: R$ 0,00")
        self._lbl_restante.setStyleSheet("font-size: 14px; font-weight: bold; color: #FF4444;")
        self._lbl_troco.setText("Troco: R$ 0,00")
        self._lbl_troco.setStyleSheet("font-size: 14px; font-weight: bold;")
        self._atualizando_desconto = True
        self._spin_desc_rs.setValue(0)
        self._spin_desc_pct.setValue(0)
        self._atualizando_desconto = False
        # Reset to launch mode
        self._em_finalizacao = False
        self._area_lancamento.setEnabled(True)
        self._area_pagamento.setEnabled(False)
        self._grupo_desconto.setEnabled(False)
        self._btn_voltar.setVisible(False)
        self._btn_finalizar.setText("Finalizar Venda  (F7)")
        self._btn_finalizar.setEnabled(True)
        self._campo_codigo.setFocus()

    # ── Product flow ──────────────────────────────────────────────────────────

    def _on_codigo_enter(self) -> None:
        if self._venda_id is None:
            return
        codigo = self._campo_codigo.text().strip()
        if not codigo:
            self._abrir_busca_produto()
            return

        from datetime import date

        from atalaia.modules.produtos.service import (
            buscar_produtos_por_termo,
            obter_preco_vigente,
        )
        try:
            produtos = buscar_produtos_por_termo(codigo, apenas_ativos=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return

        exato = next((p for p in produtos if p.codigo_barras == codigo), None)
        if exato is not None:
            self._on_produto_selecionado({
                "id": exato.id,
                "codigo": exato.codigo_barras or "",
                "nome": exato.nome,
                "preco": float(obter_preco_vigente(exato, date.today())),
            })
        elif len(produtos) == 1:
            p = produtos[0]
            self._on_produto_selecionado({
                "id": p.id,
                "codigo": p.codigo_barras or "",
                "nome": p.nome,
                "preco": float(obter_preco_vigente(p, date.today())),
            })
        else:
            self._abrir_busca_produto(prefiltro=codigo)

    def _abrir_busca_produto(self, prefiltro: str = "") -> None:
        if self._venda_id is None:
            return
        from atalaia.modules.pdv.ui.dialogo_busca_produto import DialogoBuscaProduto
        dlg = DialogoBuscaProduto(prefiltro=prefiltro, parent=self)
        dlg.produto_selecionado.connect(self._on_produto_selecionado)
        dlg.exec()

    def _on_produto_selecionado(self, produto: dict) -> None:
        self._produto_selecionado = produto
        self._campo_codigo.setText(produto["nome"])
        self._campo_qtd.setValue(1)
        self._campo_qtd.setFocus()
        self._campo_qtd.selectAll()

    def _lancar_item(self) -> None:
        if self._venda_id is None:
            return
        if self._produto_selecionado is None:
            self._on_codigo_enter()
            return

        qtd = self._campo_qtd.value()
        try:
            venda_service.adicionar_item(
                self._venda_id, self._produto_selecionado["id"], qtd
            )
        except EstoqueInsuficienteError as e:
            QMessageBox.warning(self, "Estoque insuficiente", str(e))
            return
        except VendaJaFinalizadaError as e:
            QMessageBox.warning(self, "Venda finalizada", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return

        self._produto_selecionado = None
        self._campo_codigo.clear()
        self._campo_qtd.setValue(1)
        self._campo_codigo.setFocus()
        self._recarregar()
        self._salvar_rascunho()

    def _cancelar_item_selecionado(self) -> None:
        row = self._tabela_itens.currentRow()
        if row < 0:
            return
        nr_cell = self._tabela_itens.item(row, 0)
        if nr_cell is None:
            return
        data = nr_cell.data(Qt.ItemDataRole.UserRole)
        if data is None:
            return
        try:
            venda_service.remover_item(data["item_id"])
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._recarregar()
        self._salvar_rascunho()

    def _consultar_preco(self) -> None:
        from atalaia.modules.pdv.ui.dialogo_busca_produto import DialogoBuscaProduto
        dlg = DialogoBuscaProduto(parent=self)
        dlg.setWindowTitle("Consulta de Preço")
        dlg.produto_selecionado.connect(
            lambda p: QMessageBox.information(
                self, "Consulta de Preço",
                f"Produto: {p['nome']}\nPreço: {_fmt(p['preco'])}",
            )
        )
        dlg.exec()

    # ── Client ────────────────────────────────────────────────────────────────

    def _buscar_cliente(self) -> None:
        from PySide6.QtWidgets import QInputDialog
        termo, ok = QInputDialog.getText(self, "Buscar Cliente", "Nome do cliente:")
        if not ok or not termo.strip():
            return
        from atalaia.modules.clientes.service import buscar_clientes_por_termo
        try:
            clientes = buscar_clientes_por_termo(termo.strip(), apenas_ativos=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        if not clientes:
            QMessageBox.information(self, "Não encontrado", "Nenhum cliente encontrado.")
            return
        if len(clientes) == 1:
            cli = clientes[0]
        else:
            nomes = [c.nome for c in clientes]
            escolha, ok = QInputDialog.getItem(
                self, "Selecionar", "Cliente:", nomes, 0, False
            )
            if not ok:
                return
            cli = clientes[nomes.index(escolha)]
        self._cliente_id = cli.id
        self._lbl_cliente.setText(f"Cliente: {cli.nome}")

    # ── Discount ──────────────────────────────────────────────────────────────

    def _on_desc_rs_changed(self, valor: float) -> None:
        if self._atualizando_desconto:
            return
        try:
            totais = venda_service.calcular_totais(self._venda_id)
            subtotal = float(totais["subtotal"])
        except Exception:
            return
        if subtotal == 0:
            return
        self._atualizando_desconto = True
        self._spin_desc_pct.setValue(round(valor / subtotal * 100, 2))
        self._atualizando_desconto = False

    def _on_desc_pct_changed(self, pct: float) -> None:
        if self._atualizando_desconto:
            return
        try:
            totais = venda_service.calcular_totais(self._venda_id)
            subtotal = float(totais["subtotal"])
        except Exception:
            return
        self._atualizando_desconto = True
        self._spin_desc_rs.setValue(round(subtotal * pct / 100, 2))
        self._atualizando_desconto = False

    def _aplicar_desconto(self) -> None:
        if self._venda_id is None:
            return
        valor = Decimal(str(self._spin_desc_rs.value()))
        try:
            venda_service.aplicar_desconto(self._venda_id, valor=valor)
        except DescontoInvalidoError as e:
            QMessageBox.warning(self, "Desconto inválido", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._recarregar()

    # ── Payments ──────────────────────────────────────────────────────────────

    def _adicionar_pagamento(self) -> None:
        if self._venda_id is None:
            return
        forma = self._combo_forma.currentData()
        valor = Decimal(str(self._campo_valor_pag.value()))
        if valor <= 0:
            return

        if forma == "pix":
            from atalaia.modules.pdv.ui.dialogo_pix import DialogoPix
            dlg = DialogoPix(valor=float(valor), parent=self)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return

        try:
            venda_service.adicionar_pagamento(self._venda_id, forma, valor)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return

        self._recarregar()

        # Verificar se a venda está quitada
        try:
            t = venda_service.calcular_totais(self._venda_id)
            falta = t["falta_pagar"]
        except Exception:
            falta = Decimal("1")  # falha segura: não confirma automaticamente

        if falta <= Decimal("0.01"):
            self._confirmar_venda()
        else:
            self._campo_valor_pag.setValue(float(falta))
            self._campo_valor_pag.setFocus()
            self._campo_valor_pag.selectAll()

    def _on_clique_pagamento(self, row: int, col: int) -> None:
        if col != 2:
            return
        cell = self._tabela_pag.item(row, 0)
        if cell is None:
            return
        pag_id = cell.data(Qt.ItemDataRole.UserRole)
        if pag_id is None:
            return
        try:
            venda_service.remover_pagamento(pag_id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._recarregar()

    # ── Finalization ──────────────────────────────────────────────────────────

    def _confirmar_venda(self) -> None:
        if self._venda_id is None:
            return
        try:
            totais = venda_service.calcular_totais(self._venda_id)
        except Exception:
            return

        falta = totais["falta_pagar"]
        if falta > Decimal("0.01"):
            QMessageBox.warning(
                self, "Pagamento Incompleto",
                f"Faltam {_fmt(falta)} para quitar a venda.",
            )
            return

        resp = QMessageBox.question(
            self, "Confirmar Venda",
            "Confirmar finalização da venda?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return

        try:
            venda_service.finalizar_venda(self._venda_id)
        except PagamentoInsuficienteError as e:
            QMessageBox.warning(self, "Pagamento insuficiente", str(e))
            return
        except EstoqueInsuficienteError as e:
            QMessageBox.warning(self, "Estoque insuficiente", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return

        troco = totais["troco"]
        venda_id_finalizada = self._venda_id

        resp = QMessageBox.question(
            self, "Venda Finalizada",
            f"Venda #{venda_id_finalizada} finalizada!\nTroco: {_fmt(troco)}\n\n"
            "Deseja imprimir o cupom?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if resp == QMessageBox.StandardButton.Yes:
            self._imprimir_cupom(venda_id_finalizada)
        from atalaia.modules.pdv.rascunho import rascunho_limpar
        rascunho_limpar()
        self._nova_venda()

    def _cancelar_venda(self) -> None:
        if self._venda_id is None:
            return
        resp = QMessageBox.question(
            self, "Cancelar Venda",
            f"Cancelar venda #{self._venda_id}? Esta ação não pode ser desfeita.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return
        try:
            venda_service.cancelar_venda(self._venda_id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        from atalaia.modules.pdv.rascunho import rascunho_limpar
        rascunho_limpar()
        self._nova_venda()

    # ── Import / devolution ───────────────────────────────────────────────────

    def _imprimir_cupom(self, venda_id: int) -> None:
        try:
            from atalaia.utils.impressora import imprimir_com_preview
            from atalaia.utils.cupom import imprimir_cupom_venda
            from atalaia.modules.configuracoes.service import get_dados_empresa
            dados = venda_service.get_dados_cupom(venda_id)
            dados["empresa"] = get_dados_empresa()
            imprimir_com_preview(imprimir_cupom_venda, dados)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao imprimir", str(e))

    def _importar_orcamento(self) -> None:
        if self._venda_id is None:
            return
        from atalaia.modules.pdv.ui.dialogo_importar_orcamento import DialogoImportarOrcamento
        dlg = DialogoImportarOrcamento(parent=self)
        if dlg.exec() and dlg.orcamento_id is not None:
            try:
                venda_service.importar_orcamento(self._venda_id, dlg.orcamento_id)
            except Exception as e:
                QMessageBox.critical(self, "Erro", str(e))
                return
            self._recarregar()

    def _abrir_devolucao(self) -> None:
        from atalaia.modules.pdv.ui.dialogo_devolucao import DialogoDevolucao
        dlg = DialogoDevolucao(parent=self)
        dlg.exec()

    # ── Display updates ───────────────────────────────────────────────────────

    def _recarregar(self) -> None:
        if self._venda_id is None:
            return
        try:
            venda = venda_service.obter_venda(self._venda_id)
        except Exception:
            return

        # --- Items table ---
        self._tabela_itens.setRowCount(0)
        for i, item in enumerate(venda.itens):
            row = self._tabela_itens.rowCount()
            self._tabela_itens.insertRow(row)

            nr = QTableWidgetItem(str(i + 1))
            nr.setData(Qt.ItemDataRole.UserRole, {
                "item_id": item.id, "produto_id": item.produto_id,
            })
            self._tabela_itens.setItem(row, 0, nr)

            nome = item.produto.nome if item.produto else f"Produto #{item.produto_id}"
            self._tabela_itens.setItem(row, 1, QTableWidgetItem(nome))

            qtd = QTableWidgetItem(str(item.quantidade))
            qtd.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._tabela_itens.setItem(row, 2, qtd)

            preco = QTableWidgetItem(f"R$ {item.preco_unitario:.2f}".replace(".", ","))
            preco.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._tabela_itens.setItem(row, 3, preco)

            total_val = item.quantidade * item.preco_unitario
            tot = QTableWidgetItem(f"R$ {total_val:.2f}".replace(".", ","))
            tot.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._tabela_itens.setItem(row, 4, tot)

            rem = QTableWidgetItem("✕")
            rem.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            rem.setForeground(Qt.GlobalColor.red)
            self._tabela_itens.setItem(row, 5, rem)

        # --- Payments table ---
        self._tabela_pag.setRowCount(0)
        for pag in venda.pagamentos:
            row = self._tabela_pag.rowCount()
            self._tabela_pag.insertRow(row)

            forma_cell = QTableWidgetItem(pag.forma.capitalize())
            forma_cell.setData(Qt.ItemDataRole.UserRole, pag.id)
            self._tabela_pag.setItem(row, 0, forma_cell)

            val_cell = QTableWidgetItem(f"R$ {pag.valor:.2f}".replace(".", ","))
            val_cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._tabela_pag.setItem(row, 1, val_cell)

            rem_pag = QTableWidgetItem("✕")
            rem_pag.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            rem_pag.setForeground(Qt.GlobalColor.red)
            self._tabela_pag.setItem(row, 2, rem_pag)

        # --- Totals ---
        try:
            t = venda_service.calcular_totais(self._venda_id)
            self._label_total.setText(_fmt(t["total"]))
            self._lbl_subtotal.setText(f"Subtotal: {_fmt(t['subtotal'])}")
            self._lbl_desconto.setText(f"Desconto: {_fmt(t['desconto_valor'])}")
            self._lbl_total_pago.setText(f"Pago: {_fmt(t['total_pago'])}")

            # Sync discount spinboxes without triggering signals
            self._atualizando_desconto = True
            self._spin_desc_pct.setValue(float(t["desconto_percentual"]))
            sub = float(t["subtotal"])
            rs_desc = sub * float(t["desconto_percentual"]) / 100
            self._spin_desc_rs.setValue(round(rs_desc, 2))
            self._atualizando_desconto = False

            falta = t["falta_pagar"]
            if falta > 0:
                self._lbl_restante.setText(f"Restante: {_fmt(falta)}")
                self._lbl_restante.setStyleSheet(
                    "font-size: 14px; font-weight: bold; color: #FF4444;"
                )
            else:
                self._lbl_restante.setText("Restante: R$ 0,00")
                self._lbl_restante.setStyleSheet(
                    "font-size: 14px; font-weight: bold; color: #44FF44;"
                )

            troco = t["troco"]
            if troco > 0:
                self._lbl_troco.setText(f"Troco: {_fmt(troco)}")
                self._lbl_troco.setStyleSheet(
                    "font-size: 14px; font-weight: bold; color: #44FF44;"
                )
            else:
                self._lbl_troco.setText("Troco: R$ 0,00")
                self._lbl_troco.setStyleSheet("font-size: 14px; font-weight: bold;")

            # Btn Confirmar habilitado só quando quitado (na fase de finalização)
            if self._em_finalizacao:
                self._btn_finalizar.setEnabled(falta <= Decimal("0.01"))
        except Exception:
            pass

    def _on_clique_item(self, row: int, col: int) -> None:
        if col != 5:
            return
        nr_cell = self._tabela_itens.item(row, 0)
        if nr_cell is None:
            return
        data = nr_cell.data(Qt.ItemDataRole.UserRole)
        if data is None:
            return
        try:
            venda_service.remover_item(data["item_id"])
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self._recarregar()

    def _on_duplo_clique_item(self, row: int, col: int) -> None:
        if col == 5:
            return
        nr_cell = self._tabela_itens.item(row, 0)
        if nr_cell is None:
            return
        data = nr_cell.data(Qt.ItemDataRole.UserRole)
        if data is None:
            return

        qtd_cell = self._tabela_itens.item(row, 2)
        qtd_atual = int(qtd_cell.text()) if qtd_cell else 1

        from PySide6.QtWidgets import QInputDialog
        nova_qtd, ok = QInputDialog.getInt(
            self, "Editar Quantidade", "Nova quantidade:", qtd_atual, 1, 9999,
        )
        if not ok or nova_qtd == qtd_atual:
            return

        try:
            venda_service.remover_item(data["item_id"])
            venda_service.adicionar_item(self._venda_id, data["produto_id"], nova_qtd)
        except EstoqueInsuficienteError as e:
            QMessageBox.warning(self, "Estoque insuficiente", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
        self._recarregar()
        self._salvar_rascunho()

    # ── Qt event overrides ────────────────────────────────────────────────────

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self._em_finalizacao:
                self._sair_fase_finalizacao()
            else:
                self.close()
        elif event.key() == Qt.Key.Key_Delete:
            self._cancelar_item_selecionado()
        else:
            super().keyPressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self._campo_codigo.setFocus()
        if not self._verificacao_rascunho_feita:
            self._verificacao_rascunho_feita = True
            QTimer.singleShot(300, self._verificar_rascunho)
