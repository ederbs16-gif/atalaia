"""Dialog de conferência e fechamento de caixa."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from atalaia.modules.financeiro import caixa_service
from atalaia.db.models.caixa import Caixa


def _fmt(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class TelaFechamentoCaixa(QDialog):
    def __init__(self, caixa: Caixa, forcado: bool = False, parent=None):
        super().__init__(parent)
        self._caixa = caixa
        self._forcado = forcado
        self._totais_sistema: dict = {}
        self.setWindowTitle("Fechamento de Caixa")
        self.setMinimumWidth(480)
        self._build_ui()
        self._carregar_totais()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # ── Cabeçalho ──────────────────────────────────────────────────────────
        data_str = self._caixa.aberto_em.strftime("%d/%m/%Y")
        hora_str = self._caixa.aberto_em.strftime("%H:%M")
        hdr = QLabel(f"<b>FECHAMENTO DE CAIXA</b><br>Data: {data_str}   Abertura: {hora_str}")
        hdr.setStyleSheet("font-size: 14px; padding: 8px;")
        root.addWidget(hdr)

        # ── Valores do sistema (read-only) ─────────────────────────────────────
        grp_sys = QGroupBox("Valores do Sistema (registrados automaticamente)")
        form_sys = QFormLayout(grp_sys)

        self._lbl_sys_dinheiro = QLabel("—")
        self._lbl_sys_cartao   = QLabel("—")
        self._lbl_sys_pix      = QLabel("—")
        self._lbl_sys_total    = QLabel("—")
        self._lbl_sys_total.setStyleSheet("font-weight: bold;")

        form_sys.addRow("Vendas em Dinheiro:", self._lbl_sys_dinheiro)
        form_sys.addRow("Vendas em Cartão:",   self._lbl_sys_cartao)
        form_sys.addRow("Vendas em PIX:",       self._lbl_sys_pix)
        form_sys.addRow("Total Sistema:",        self._lbl_sys_total)
        root.addWidget(grp_sys)

        # ── Conferência ────────────────────────────────────────────────────────
        grp_conf = QGroupBox("Conferência (valores contados/verificados)")
        form_conf = QFormLayout(grp_conf)

        # Troco inicial (saldo de abertura) — read-only
        lbl_troco = QLabel(_fmt(float(self._caixa.saldo_inicial)))
        lbl_troco.setStyleSheet("color: #888;")
        form_conf.addRow("Troco inicial (abertura):", lbl_troco)

        def _spin() -> QDoubleSpinBox:
            s = QDoubleSpinBox()
            s.setRange(0, 999_999.99)
            s.setDecimals(2)
            s.setPrefix("R$ ")
            s.setGroupSeparatorShown(True)
            s.valueChanged.connect(self._atualizar_diferenca)
            return s

        self._spin_dinheiro = _spin()
        self._spin_cartao   = _spin()
        self._spin_pix      = _spin()

        form_conf.addRow("Dinheiro no caixa\n(incluindo o troco inicial):", self._spin_dinheiro)
        form_conf.addRow("Total maquininha cartão\n(fechamento diário):", self._spin_cartao)
        form_conf.addRow("Total PIX (extrato banco):", self._spin_pix)

        self._lbl_total_conf = QLabel("R$ 0,00")
        self._lbl_total_conf.setStyleSheet("font-weight: bold;")
        form_conf.addRow("Total Conferido:", self._lbl_total_conf)

        self._lbl_diferenca = QLabel("R$ 0,00")
        self._lbl_diferenca.setStyleSheet("color: #888888; font-weight: bold; font-size: 14px;")
        form_conf.addRow("DIFERENÇA:", self._lbl_diferenca)

        root.addWidget(grp_conf)

        # ── Observações ────────────────────────────────────────────────────────
        grp_obs = QGroupBox("Observações")
        lay_obs = QVBoxLayout(grp_obs)
        self._txt_obs = QTextEdit()
        self._txt_obs.setMaximumHeight(80)
        lay_obs.addWidget(self._txt_obs)
        root.addWidget(grp_obs)

        # ── Botões ─────────────────────────────────────────────────────────────
        row_btns = QHBoxLayout()
        self._btn_cancelar = QPushButton("Cancelar")
        self._btn_cancelar.clicked.connect(self.reject)
        if self._forcado:
            self._btn_cancelar.setEnabled(False)
            self._btn_cancelar.setToolTip("O fechamento é obrigatório antes de continuar.")

        self._btn_confirmar = QPushButton("✓ Confirmar Fechamento")
        self._btn_confirmar.setDefault(True)
        self._btn_confirmar.setStyleSheet(
            "QPushButton { background: #00B89A; color: white; font-weight: bold; padding: 8px 16px; }"
            "QPushButton:hover { background: #00d4b0; }"
        )
        self._btn_confirmar.clicked.connect(self._confirmar)

        row_btns.addWidget(self._btn_cancelar)
        row_btns.addStretch()
        row_btns.addWidget(self._btn_confirmar)
        root.addLayout(row_btns)

    def _carregar_totais(self) -> None:
        try:
            self._totais_sistema = caixa_service.calcular_totais_caixa(self._caixa.id)
            t = self._totais_sistema
            self._lbl_sys_dinheiro.setText(_fmt(t["dinheiro"]))
            self._lbl_sys_cartao.setText(_fmt(t["cartao"]))
            self._lbl_sys_pix.setText(_fmt(t["pix"]))
            self._lbl_sys_total.setText(_fmt(t["total"]))
            self._total_sistema = t["total"]
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao calcular totais: {e}")
            self._total_sistema = 0.0

    def _atualizar_diferenca(self) -> None:
        dinheiro = self._spin_dinheiro.value()
        cartao   = self._spin_cartao.value()
        pix      = self._spin_pix.value()
        total_conf = dinheiro + cartao + pix
        diferenca  = total_conf - self._total_sistema

        self._lbl_total_conf.setText(_fmt(total_conf))
        self._lbl_diferenca.setText(
            f"R$ {diferenca:+,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        )
        cor = "#FF4444" if diferenca < -0.01 else "#44FF44" if diferenca > 0.01 else "#888888"
        self._lbl_diferenca.setStyleSheet(f"color: {cor}; font-weight: bold; font-size: 14px;")

    def _confirmar(self) -> None:
        dinheiro = self._spin_dinheiro.value()
        cartao   = self._spin_cartao.value()
        pix      = self._spin_pix.value()
        total_conf = dinheiro + cartao + pix
        diferenca  = total_conf - self._total_sistema

        if abs(diferenca) > 0.01:
            sinal = "sobra" if diferenca > 0 else "falta"
            resp = QMessageBox.question(
                self,
                "Diferença no Caixa",
                f"O caixa está com {sinal} de {_fmt(abs(diferenca))}.\n\n"
                "Confirmar fechamento mesmo assim?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if resp != QMessageBox.StandardButton.Yes:
                return

        obs = self._txt_obs.toPlainText().strip()
        try:
            resultado = caixa_service.fechar_caixa_com_conferencia(
                self._caixa.id,
                valor_dinheiro=dinheiro,
                valor_cartao=cartao,
                valor_pix=pix,
                observacao=obs,
            )
        except Exception as e:
            QMessageBox.critical(self, "Erro ao fechar caixa", str(e))
            return

        # Oferecer impressão do relatório
        resp_imp = QMessageBox.question(
            self,
            "Caixa Fechado",
            "Caixa fechado com sucesso!\n\nDeseja imprimir o relatório de fechamento?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if resp_imp == QMessageBox.StandardButton.Yes:
            self._imprimir_relatorio(resultado)

        self.accept()

    def _imprimir_relatorio(self, resultado: dict) -> None:
        from datetime import datetime
        try:
            from atalaia.utils.impressora import imprimir_com_preview
            from atalaia.utils.cupom import imprimir_fechamento_caixa
            from atalaia.modules.configuracoes.service import get_dados_empresa
            dados = {
                "data_abertura": self._caixa.aberto_em,
                "data_fechamento": datetime.now(),
                "troco_inicial": float(self._caixa.saldo_inicial),
                "totais_sistema": resultado["totais_sistema"],
                "valor_dinheiro_conferido": resultado["valor_dinheiro_conferido"],
                "valor_cartao_conferido": resultado["valor_cartao_conferido"],
                "valor_pix_conferido": resultado["valor_pix_conferido"],
                "total_conferido": resultado["total_conferido"],
                "diferenca": resultado["diferenca"],
                "observacao": self._txt_obs.toPlainText().strip(),
                "empresa": get_dados_empresa(),
            }
            imprimir_com_preview(imprimir_fechamento_caixa, dados)
        except Exception as e:
            QMessageBox.warning(self, "Erro ao imprimir", str(e))
