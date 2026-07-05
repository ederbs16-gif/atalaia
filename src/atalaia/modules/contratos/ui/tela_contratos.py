from __future__ import annotations

import os
import subprocess
import sys
from datetime import date, timedelta

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from atalaia.modules.contratos import service

_TIPOS_DISPLAY = {
    "": "Todos",
    "locacao_residencial": "Locação Residencial",
    "locacao_comercial": "Locação Comercial",
    "venda_imovel": "Venda de Imóvel",
    "venda_veiculo": "Venda de Veículo",
    "cessao_direitos": "Cessão de Direitos",
    "permuta": "Permuta",
    "prestacao_servico": "Prestação de Serviço",
}

_PERIODOS = [
    ("Qualquer período", None, None),
    ("Hoje", 0, 0),
    ("Últimos 7 dias", 7, 0),
    ("Últimos 30 dias", 30, 0),
    ("Últimos 3 meses", 90, 0),
    ("Este ano", -1, 0),
]

_COLUNAS = ["#", "Número", "Tipo", "Partes", "Data", "Arquivos", "—"]


# ---------------------------------------------------------------------------
# Workers de QThread
# ---------------------------------------------------------------------------

class _GerarDocxWorker(QThread):
    concluido = Signal(str)   # caminho do docx
    erro = Signal(str)

    def __init__(self, contrato_id: int):
        super().__init__()
        self._contrato_id = contrato_id

    def run(self) -> None:
        try:
            from atalaia.modules.contratos.service import buscar_contrato
            from atalaia.modules.contratos.gerador import gerar_docx_contrato
            c = buscar_contrato(self._contrato_id)
            if not c:
                self.erro.emit("Contrato não encontrado.")
                return
            caminho = gerar_docx_contrato(c)
            service.atualizar_caminhos(self._contrato_id, caminho_docx=str(caminho))
            self.concluido.emit(str(caminho))
        except Exception as e:
            self.erro.emit(str(e))


class _RegerarPdfWorker(QThread):
    concluido = Signal(str)
    erro = Signal(str)

    def __init__(self, contrato_id: int, caminho_docx: str):
        super().__init__()
        self._contrato_id = contrato_id
        self._caminho_docx = caminho_docx

    def run(self) -> None:
        try:
            from atalaia.utils.documentos import docx_para_pdf
            pdf = docx_para_pdf(self._caminho_docx)
            service.atualizar_caminhos(self._contrato_id, caminho_pdf=str(pdf))
            self.concluido.emit(str(pdf))
        except Exception as e:
            self.erro.emit(str(e))


# ---------------------------------------------------------------------------
# Tela principal
# ---------------------------------------------------------------------------

class TelaContratos(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._contratos: list = []
        self._todos: list = []
        self._worker_docx: _GerarDocxWorker | None = None
        self._worker_pdf: _RegerarPdfWorker | None = None
        self._build()
        self._carregar()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        # Topo
        topo = QHBoxLayout()
        btn_novo = QPushButton("+ Novo Contrato")
        btn_novo.clicked.connect(self._novo_contrato)
        topo.addWidget(btn_novo)
        topo.addStretch()
        lay.addLayout(topo)

        # Filtros
        filtros = QHBoxLayout()
        self.ed_busca = QLineEdit()
        self.ed_busca.setPlaceholderText("Buscar por nome da parte...")
        self.ed_busca.textChanged.connect(self._aplicar_filtros)

        self.combo_tipo = QComboBox()
        for chave, label in _TIPOS_DISPLAY.items():
            self.combo_tipo.addItem(label, chave)
        self.combo_tipo.currentIndexChanged.connect(self._aplicar_filtros)

        self.combo_periodo = QComboBox()
        for label, *_ in _PERIODOS:
            self.combo_periodo.addItem(label)
        self.combo_periodo.currentIndexChanged.connect(self._aplicar_filtros)

        self.lbl_contador = QLabel("0 de 0 contratos")
        self.lbl_contador.setStyleSheet("color: #aaa; font-size: 11px;")

        btn_limpar = QPushButton("✕ Limpar")
        btn_limpar.clicked.connect(self._limpar_filtros)

        filtros.addWidget(self.ed_busca, 2)
        filtros.addWidget(self.combo_tipo)
        filtros.addWidget(self.combo_periodo)
        filtros.addWidget(self.lbl_contador)
        filtros.addWidget(btn_limpar)
        lay.addLayout(filtros)

        # Tabela
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(len(_COLUNAS))
        self.tabela.setHorizontalHeaderLabels(_COLUNAS)
        self.tabela.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setColumnWidth(0, 40)
        self.tabela.setColumnWidth(1, 100)
        self.tabela.setColumnWidth(2, 140)
        self.tabela.setColumnWidth(3, 280)
        self.tabela.setColumnWidth(4, 90)
        self.tabela.setColumnWidth(5, 80)
        self.tabela.setColumnWidth(6, 50)
        self.tabela.itemSelectionChanged.connect(self._on_selecao_mudou)
        lay.addWidget(self.tabela)

        # Barra de ações
        acoes = QHBoxLayout()
        self.btn_gerar = QPushButton("Gerar Documento")
        self.btn_editar = QPushButton("✏ Editar Dados")
        self.btn_abrir_docx = QPushButton("Abrir DOCX")
        self.btn_abrir_pdf = QPushButton("Abrir PDF")
        self.btn_regerar_pdf = QPushButton("Regerar PDF")
        self.btn_whatsapp = QPushButton("WhatsApp")
        self.btn_email = QPushButton("E-mail")
        self.btn_desativar = QPushButton("Desativar")
        self.btn_desativar.setStyleSheet("color: #e74c3c;")

        for btn in (self.btn_gerar, self.btn_editar, self.btn_abrir_docx, self.btn_abrir_pdf,
                    self.btn_regerar_pdf, self.btn_whatsapp, self.btn_email,
                    self.btn_desativar):
            btn.setEnabled(False)
            acoes.addWidget(btn)
        acoes.addStretch()
        lay.addLayout(acoes)

        self.btn_gerar.clicked.connect(self._gerar_documento)
        self.btn_editar.clicked.connect(self._editar_dados)
        self.btn_abrir_docx.clicked.connect(self._abrir_docx)
        self.btn_abrir_pdf.clicked.connect(self._abrir_pdf)
        self.btn_regerar_pdf.clicked.connect(self._regerar_pdf)
        self.btn_whatsapp.clicked.connect(self._enviar_whatsapp)
        self.btn_email.clicked.connect(self._enviar_email)
        self.btn_desativar.clicked.connect(self._desativar)

    # ------------------------------------------------------------------
    # Carregamento e filtros
    # ------------------------------------------------------------------

    def _carregar(self) -> None:
        self._todos = service.listar_contratos(ativo=True)
        self._aplicar_filtros()

    def _aplicar_filtros(self) -> None:
        import unicodedata

        def norm(s: str) -> str:
            return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()

        termo = self.ed_busca.text().strip()
        tipo_key = self.combo_tipo.currentData() or ""
        periodo_idx = self.combo_periodo.currentIndex()
        data_inicio, data_fim = self._calcular_periodo(periodo_idx)

        resultado = self._todos

        if tipo_key:
            resultado = [c for c in resultado if c.tipo == tipo_key]
        if data_inicio:
            resultado = [c for c in resultado if c.data_contrato >= data_inicio]
        if data_fim:
            resultado = [c for c in resultado if c.data_contrato <= data_fim]
        if termo:
            t = norm(termo)
            resultado = [
                c for c in resultado
                if any(t in norm(p.nome) for p in c.partes)
            ]

        self._contratos = resultado
        self._preencher_tabela()
        self.lbl_contador.setText(f"{len(resultado)} de {len(self._todos)} contratos")

    def _calcular_periodo(self, idx: int):
        hoje = date.today()
        _, dias, _ = _PERIODOS[idx]
        if dias is None:
            return None, None
        if dias == -1:
            return date(hoje.year, 1, 1), hoje
        if dias == 0:
            return hoje, hoje
        return hoje - timedelta(days=dias), hoje

    def _limpar_filtros(self) -> None:
        self.ed_busca.clear()
        self.combo_tipo.setCurrentIndex(0)
        self.combo_periodo.setCurrentIndex(0)

    def _preencher_tabela(self) -> None:
        self.tabela.setRowCount(len(self._contratos))
        for row, c in enumerate(self._contratos):
            partes_principais = [p.nome for p in c.partes if p.ordem == 1]
            partes_str = " / ".join(partes_principais[:3])

            arquivos = []
            if c.caminho_docx:
                arquivos.append("DOCX")
            if c.caminho_pdf:
                arquivos.append("PDF")
            arq_str = " ".join(arquivos) if arquivos else "—"

            tipo_label = _TIPOS_DISPLAY.get(c.tipo, c.tipo)
            data_str = c.data_contrato.strftime("%d/%m/%Y") if c.data_contrato else ""

            valores = [str(c.id), c.numero, tipo_label, partes_str, data_str, arq_str, ""]
            for col, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.tabela.setItem(row, col, item)

    # ------------------------------------------------------------------
    # Seleção
    # ------------------------------------------------------------------

    def _on_selecao_mudou(self) -> None:
        c = self._contrato_selecionado()
        tem = c is not None
        for btn in (self.btn_abrir_docx, self.btn_abrir_pdf, self.btn_regerar_pdf,
                    self.btn_whatsapp, self.btn_email, self.btn_desativar):
            btn.setEnabled(tem)

        self.btn_editar.setEnabled(tem)
        if tem:
            self.btn_gerar.setEnabled(True)
            if c.caminho_docx:
                self.btn_gerar.setText("Regerar Documento")
            else:
                self.btn_gerar.setText("Gerar Documento")
        else:
            self.btn_gerar.setEnabled(False)
            self.btn_gerar.setText("Gerar Documento")

    def _contrato_selecionado(self):
        row = self.tabela.currentRow()
        if row < 0 or row >= len(self._contratos):
            return None
        return self._contratos[row]

    # ------------------------------------------------------------------
    # Ações
    # ------------------------------------------------------------------

    def _novo_contrato(self) -> None:
        from atalaia.modules.contratos.ui.wizard_contrato import (
            DialogoSelecionarTipoContrato, WizardContrato,
        )
        dlg = DialogoSelecionarTipoContrato(self)
        if dlg.exec() != QDialog.Accepted:
            return
        tipo, subtipo = dlg.tipo_selecionado, dlg.subtipo_selecionado
        wizard = WizardContrato(tipo=tipo, subtipo=subtipo, parent=self)
        if wizard.exec() == QDialog.Accepted:
            self._carregar()

    def _gerar_documento(self) -> None:
        c = self._contrato_selecionado()
        if not c:
            return

        from atalaia.utils.config import get_pasta_docs
        if get_pasta_docs() is None:
            QMessageBox.warning(
                self, "Pasta não configurada",
                "A pasta de documentos não está configurada.\n"
                "Acesse Configurações → Sistema e defina a pasta.",
            )
            return

        if self._worker_docx and self._worker_docx.isRunning():
            QMessageBox.information(self, "Aguarde", "Já existe uma geração em andamento.")
            return

        self.btn_gerar.setEnabled(False)
        self.btn_gerar.setText("Gerando…")
        self._worker_docx = _GerarDocxWorker(c.id)
        self._worker_docx.concluido.connect(self._on_docx_concluido)
        self._worker_docx.erro.connect(self._on_docx_erro)
        self._worker_docx.start()

    def _on_docx_concluido(self, caminho: str) -> None:
        self._carregar()
        self._on_selecao_mudou()
        resp = QMessageBox.question(
            self, "Documento gerado",
            f"Documento gerado em:\n{caminho}\n\nDeseja abrir agora?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
        )
        if resp == QMessageBox.Yes:
            self._abrir_arquivo(caminho)

    def _on_docx_erro(self, msg: str) -> None:
        self.btn_gerar.setEnabled(True)
        self.btn_gerar.setText("Gerar Documento")
        QMessageBox.critical(self, "Erro ao gerar documento", msg)

    def _abrir_arquivo(self, caminho: str) -> None:
        try:
            if sys.platform == "win32":
                os.startfile(caminho)
            else:
                subprocess.Popen(["xdg-open", caminho])
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    def _abrir_docx(self) -> None:
        c = self._contrato_selecionado()
        if not c or not c.caminho_docx:
            QMessageBox.information(self, "Sem DOCX", "Nenhum arquivo DOCX associado.")
            return
        if not os.path.exists(c.caminho_docx):
            QMessageBox.warning(self, "Arquivo não encontrado",
                                f"O arquivo não existe mais:\n{c.caminho_docx}")
            return
        self._abrir_arquivo(c.caminho_docx)

    def _abrir_pdf(self) -> None:
        c = self._contrato_selecionado()
        if not c or not c.caminho_pdf:
            QMessageBox.information(self, "Sem PDF", "Nenhum arquivo PDF associado.")
            return
        if not os.path.exists(c.caminho_pdf):
            QMessageBox.warning(self, "Arquivo não encontrado",
                                f"O arquivo não existe mais:\n{c.caminho_pdf}")
            return
        self._abrir_arquivo(c.caminho_pdf)

    def _regerar_pdf(self) -> None:
        c = self._contrato_selecionado()
        if not c:
            return
        if not c.caminho_docx:
            QMessageBox.warning(self, "Sem DOCX",
                                "Gere o documento DOCX primeiro antes de converter para PDF.")
            return
        if self._worker_pdf and self._worker_pdf.isRunning():
            QMessageBox.information(self, "Aguarde", "Já existe uma conversão em andamento.")
            return
        self.btn_regerar_pdf.setEnabled(False)
        self.btn_regerar_pdf.setText("Gerando PDF…")
        self._worker_pdf = _RegerarPdfWorker(c.id, c.caminho_docx)
        self._worker_pdf.concluido.connect(self._on_pdf_concluido)
        self._worker_pdf.erro.connect(self._on_pdf_erro)
        self._worker_pdf.start()

    def _on_pdf_concluido(self, caminho: str) -> None:
        self.btn_regerar_pdf.setText("Regerar PDF")
        self._carregar()
        QMessageBox.information(self, "PDF gerado", f"PDF salvo em:\n{caminho}")

    def _on_pdf_erro(self, msg: str) -> None:
        self.btn_regerar_pdf.setText("Regerar PDF")
        self.btn_regerar_pdf.setEnabled(True)
        QMessageBox.critical(self, "Erro ao gerar PDF", msg)

    def _enviar_whatsapp(self) -> None:
        c = self._contrato_selecionado()
        if not c:
            return

        telefone = ""
        parte = next((p for p in c.partes if p.ordem == 1 and p.papel not in ("fiador",)), None)
        if parte and parte.cliente_id:
            try:
                from atalaia.modules.clientes.service import buscar_cliente_por_id
                cliente = buscar_cliente_por_id(parte.cliente_id)
                if cliente:
                    telefone = getattr(cliente, "telefone", "") or ""
            except Exception:
                pass

        if not telefone:
            telefone, ok = QInputDialog.getText(
                self, "Número de WhatsApp",
                "Informe o número de WhatsApp (com DDD):",
            )
            if not ok or not telefone.strip():
                return

        # Limpar número
        digitos = "".join(c for c in telefone if c.isdigit())
        if not digitos.startswith("55"):
            digitos = "55" + digitos

        mensagem = f"Olá! Segue o contrato {c.numero} para sua apreciação."
        if c.caminho_pdf and os.path.exists(c.caminho_pdf):
            try:
                from PySide6.QtWidgets import QApplication
                QApplication.clipboard().setText(c.caminho_pdf)
                mensagem += "\n(Caminho do PDF copiado para a área de transferência)"
            except Exception:
                pass

        import urllib.parse
        url = f"https://wa.me/{digitos}?text={urllib.parse.quote(mensagem)}"
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    def _enviar_email(self) -> None:
        c = self._contrato_selecionado()
        if not c:
            return

        try:
            from atalaia.modules.configuracoes.service import obter_config
            smtp_host = obter_config("smtp_host") or ""
            if not smtp_host:
                QMessageBox.warning(
                    self, "E-mail não configurado",
                    "Configure o servidor SMTP em Configurações antes de enviar e-mails.",
                )
                return
        except Exception:
            pass

        try:
            from atalaia.ui.dialogo_envio_email import DialogoEnvioEmail
            anexo = c.caminho_pdf or c.caminho_docx or None
            assunto = f"Contrato {c.numero}"
            dlg = DialogoEnvioEmail(
                assunto=assunto,
                corpo=f"Segue em anexo o {assunto}.",
                anexo=anexo,
                parent=self,
            )
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao abrir e-mail", str(e))

    def _editar_dados(self) -> None:
        c = self._contrato_selecionado()
        if not c:
            return
        try:
            from atalaia.modules.contratos import service as _svc
            contrato_completo = _svc.buscar_contrato(c.id)
            from atalaia.modules.contratos.ui.wizard_contrato import WizardContrato
            wizard = WizardContrato(c.tipo, c.subtipo, parent=self)
            if contrato_completo:
                wizard.carregar_dados(contrato_completo)
            if wizard.exec() == wizard.Accepted:
                # Zerar caminhos — dados mudaram, arquivos antigos inválidos
                service.atualizar_caminhos(c.id, caminho_docx=None, caminho_pdf=None)
                self._carregar()
                QMessageBox.information(
                    self, "Contrato atualizado",
                    "Contrato atualizado. Os arquivos anteriores foram removidos do registro.\n"
                    "Use 'Gerar Documento' para criar o novo arquivo.",
                )
        except Exception as e:
            QMessageBox.critical(self, "Erro ao editar", str(e))

    def _desativar(self) -> None:
        c = self._contrato_selecionado()
        if not c:
            return
        resp = QMessageBox.question(
            self, "Confirmar",
            f"Desativar o contrato {c.numero}?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if resp == QMessageBox.Yes:
            try:
                service.desativar_contrato(c.id)
                self._carregar()
            except Exception as e:
                QMessageBox.critical(self, "Erro", str(e))
