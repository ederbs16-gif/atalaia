from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QThread,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from atalaia.modules.servicos import service
from atalaia.modules.servicos.utils import abrir_arquivo, TEMPLATES_CURRICULO
from atalaia.db.models.documento_gerado import DocumentoGerado, TipoDocumentoEnum


# ── Helpers de filtro (testáveis isoladamente) ───────────────────────────────

def _normalizar(texto: str) -> str:
    return unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().casefold()


def _nome_doc(doc: "DocumentoGerado") -> str:
    import json
    try:
        d = json.loads(doc.dados_json or "{}")
        return d.get("nome") or d.get("nome_cliente") or ""
    except Exception:
        return ""


def _tipo_display(doc: "DocumentoGerado") -> str:
    return "Currículo" if doc.tipo == TipoDocumentoEnum.curriculo else "Recibo"


def _data_dentro_periodo(data_doc: date, periodo: str, hoje: date) -> bool:
    if periodo == "Qualquer período":
        return True
    if periodo == "Hoje":
        return data_doc == hoje
    delta = (hoje - data_doc).days
    if periodo == "Últimos 7 dias":
        return delta <= 7
    if periodo == "Últimos 30 dias":
        return delta <= 30
    if periodo == "Últimos 3 meses":
        return delta <= 90
    if periodo == "Este ano":
        return data_doc.year == hoje.year
    return True


# ── Diálogo de troca de template ─────────────────────────────────────────────

class DialogoTrocaTemplate(QDialog):
    def __init__(self, doc: DocumentoGerado, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Trocar Template")
        self.setMinimumWidth(380)
        self._novo_template: str = ""

        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.addWidget(QLabel("Selecione o novo template:"))

        self._combo = QComboBox()
        for arquivo, rotulo, _ in TEMPLATES_CURRICULO:
            self._combo.addItem(rotulo, arquivo)
            if arquivo == doc.template_usado:
                self._combo.setCurrentIndex(self._combo.count() - 1)
        root.addWidget(self._combo)

        btns = QHBoxLayout()
        btn_aplicar  = QPushButton("Aplicar")
        btn_cancelar = QPushButton("Cancelar")
        btn_aplicar.clicked.connect(self._aplicar)
        btn_cancelar.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(btn_cancelar)
        btns.addWidget(btn_aplicar)
        root.addLayout(btns)

    def _aplicar(self) -> None:
        self._novo_template = self._combo.currentData()
        self.accept()

    def template_selecionado(self) -> str:
        return self._novo_template


# ── Worker para conversão PDF em thread ──────────────────────────────────────

class _PDFWorker(QThread):
    concluido = Signal(object)  # emite Path
    erro      = Signal(str)

    def __init__(self, caminho_docx: Path) -> None:
        super().__init__()
        self._caminho = caminho_docx

    def run(self) -> None:
        try:
            from atalaia.utils.documentos import docx_para_pdf
            pdf = docx_para_pdf(self._caminho)
            self.concluido.emit(pdf)
        except Exception as exc:
            self.erro.emit(str(exc))


# ── Model da tabela de histórico ─────────────────────────────────────────────

class _HistoricoModel(QAbstractTableModel):
    _COLUNAS = ["#", "Tipo", "Nome / Descrição", "Template", "Data", "Arquivos"]

    def __init__(self):
        super().__init__()
        self._docs: list[DocumentoGerado] = []

    def atualizar(self, docs: list[DocumentoGerado]) -> None:
        self.beginResetModel()
        self._docs = docs
        self.endResetModel()

    def doc_em_linha(self, row: int) -> DocumentoGerado:
        return self._docs[row]

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._docs)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 6

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._COLUNAS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        doc = self._docs[index.row()]
        col = index.column()
        if role == Qt.DisplayRole:
            if col == 0:
                return str(doc.id)
            if col == 1:
                return "Currículo" if doc.tipo == TipoDocumentoEnum.curriculo else "Recibo"
            if col == 2:
                import json
                try:
                    d = json.loads(doc.dados_json or "{}")
                    return d.get("nome") or d.get("nome_cliente") or "—"
                except Exception:
                    return "—"
            if col == 3:
                return (doc.template_usado or "—").replace(".docx", "")
            if col == 4:
                return doc.criado_em.strftime("%d/%m/%Y %H:%M") if doc.criado_em else "—"
            if col == 5:
                partes = []
                if doc.caminho_docx:
                    partes.append("DOCX")
                if doc.caminho_pdf:
                    partes.append("PDF")
                return " · ".join(partes) or "—"
        if role == Qt.TextAlignmentRole:
            if col in (0, 4, 5):
                return Qt.AlignCenter | Qt.AlignVCenter
        return None


# ── Tela principal ────────────────────────────────────────────────────────────

class TelaServicos(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._modelo              = _HistoricoModel()
        self._worker_pdf: _PDFWorker | None = None
        self._pending_after_pdf: "callable | None" = None
        self._dados_completos: list[DocumentoGerado] = []
        self._setup_ui()
        self._carregar()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        titulo = QLabel("Serviços — Currículos e Recibos")
        titulo.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        root.addWidget(titulo)

        # Botões de ação grandes
        acoes = QHBoxLayout()
        acoes.setSpacing(16)

        btn_curriculo = QPushButton("📄  Gerar Currículo")
        btn_curriculo.setMinimumHeight(70)
        btn_curriculo.setStyleSheet(
            "font-size: 16px; background: #313244; border-radius: 8px; color: #ffffff;"
            "border: 2px solid #00b89a;"
        )
        btn_curriculo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn_curriculo.clicked.connect(self._abrir_wizard_curriculo)
        acoes.addWidget(btn_curriculo)

        btn_recibo = QPushButton("🧾  Gerar Recibo")
        btn_recibo.setMinimumHeight(70)
        btn_recibo.setStyleSheet(
            "font-size: 16px; background: #313244; border-radius: 8px; color: #ffffff;"
            "border: 2px solid #7c7cff;"
        )
        btn_recibo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn_recibo.clicked.connect(self._abrir_dialogo_recibo)
        acoes.addWidget(btn_recibo)

        root.addLayout(acoes)

        lbl_hist = QLabel("Documentos gerados:")
        lbl_hist.setStyleSheet("color: #aaaacc; font-size: 12px;")
        root.addWidget(lbl_hist)

        # Barra de filtros
        filtros = QHBoxLayout()
        filtros.setSpacing(8)

        self._busca = QLineEdit()
        self._busca.setPlaceholderText("Buscar por nome...")
        self._busca.textChanged.connect(self._aplicar_filtros)
        filtros.addWidget(self._busca, stretch=1)

        self._filtro_tipo = QComboBox()
        self._filtro_tipo.addItems([
            "Todos os tipos", "Currículo", "Recibo",
            "Contrato", "Declaração", "Procuração",
        ])
        self._filtro_tipo.setFixedWidth(140)
        self._filtro_tipo.currentIndexChanged.connect(self._aplicar_filtros)
        filtros.addWidget(self._filtro_tipo)

        self._filtro_data = QComboBox()
        self._filtro_data.addItems([
            "Qualquer período", "Hoje", "Últimos 7 dias",
            "Últimos 30 dias", "Últimos 3 meses", "Este ano",
        ])
        self._filtro_data.setFixedWidth(150)
        self._filtro_data.currentIndexChanged.connect(self._aplicar_filtros)
        filtros.addWidget(self._filtro_data)

        btn_limpar = QPushButton("✕ Limpar")
        btn_limpar.setFixedWidth(80)
        btn_limpar.clicked.connect(self._limpar_filtros)
        filtros.addWidget(btn_limpar)

        self._label_contador = QLabel("0 documentos")
        self._label_contador.setStyleSheet("color: #888; font-size: 11px;")
        self._label_contador.setFixedWidth(140)
        filtros.addWidget(self._label_contador)

        root.addLayout(filtros)

        self._tabela = QTableView()
        self._tabela.setModel(self._modelo)
        self._tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self._tabela.verticalHeader().setVisible(False)
        hdr = self._tabela.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        hdr.setStretchLastSection(False)
        self._tabela.setColumnWidth(0, 40)
        self._tabela.setColumnWidth(1, 80)
        self._tabela.setColumnWidth(2, 220)
        self._tabela.setColumnWidth(3, 290)
        self._tabela.setColumnWidth(4, 130)
        self._tabela.setColumnWidth(5, 80)
        self._tabela.setStyleSheet(
            "background: #1e1e2e; color: #ffffff; gridline-color: #333355;"
        )
        root.addWidget(self._tabela)

        # Barra de botões inferior
        linha_btns = QHBoxLayout()

        btn_abrir_docx  = QPushButton("Abrir DOCX")
        btn_abrir_docx.clicked.connect(lambda: self._abrir_selecionado("docx"))

        btn_abrir_pdf   = QPushButton("Abrir PDF")
        btn_abrir_pdf.clicked.connect(lambda: self._abrir_selecionado("pdf"))

        self._btn_regerar = QPushButton("Regerar PDF")
        self._btn_regerar.clicked.connect(lambda: self._regerar_pdf())

        btn_whatsapp    = QPushButton("WhatsApp")
        btn_whatsapp.clicked.connect(self._whatsapp)

        btn_email       = QPushButton("E-mail")
        btn_email.clicked.connect(self._email)

        self._btn_trocar = QPushButton("Trocar Template")
        self._btn_trocar.setEnabled(False)
        self._btn_trocar.setToolTip("Disponível apenas para currículos com dados salvos.")
        self._btn_trocar.clicked.connect(self._trocar_template)

        self._btn_editar = QPushButton("✏ Editar Dados")
        self._btn_editar.setEnabled(False)
        self._btn_editar.setToolTip(
            "Disponível apenas para currículos gerados após a atualização do sistema."
        )
        self._btn_editar.clicked.connect(self._editar_curriculo)

        btn_atualizar   = QPushButton("🔄 Atualizar")
        btn_atualizar.clicked.connect(self._carregar)

        self._btns_acao = [
            btn_abrir_docx, btn_abrir_pdf,
            self._btn_regerar, btn_whatsapp, btn_email,
        ]

        for btn in self._btns_acao:
            linha_btns.addWidget(btn)
        linha_btns.addWidget(self._btn_trocar)
        linha_btns.addWidget(self._btn_editar)
        linha_btns.addStretch()
        linha_btns.addWidget(btn_atualizar)
        root.addLayout(linha_btns)

        self._tabela.selectionModel().selectionChanged.connect(
            self._atualizar_btns_selecao
        )

    # ── Carregamento e filtros ────────────────────────────────────────────────

    def _carregar(self) -> None:
        try:
            self._dados_completos = service.listar_documentos()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar histórico: {e}")
            return
        self._aplicar_filtros()

    def _aplicar_filtros(self) -> None:
        termo   = _normalizar(self._busca.text())
        tipo    = self._filtro_tipo.currentText()
        periodo = self._filtro_data.currentText()
        hoje    = date.today()

        resultado = []
        for doc in self._dados_completos:
            if termo and termo not in _normalizar(_nome_doc(doc)):
                continue
            if tipo != "Todos os tipos" and _tipo_display(doc) != tipo:
                continue
            if doc.criado_em and not _data_dentro_periodo(doc.criado_em.date(), periodo, hoje):
                continue
            resultado.append(doc)

        self._modelo.atualizar(resultado)
        total = len(self._dados_completos)
        self._label_contador.setText(f"{len(resultado)} de {total} documentos")

        if len(resultado) == 1:
            self._tabela.setCurrentIndex(self._modelo.index(0, 0))

    def _limpar_filtros(self) -> None:
        self._busca.blockSignals(True)
        self._filtro_tipo.blockSignals(True)
        self._filtro_data.blockSignals(True)
        self._busca.clear()
        self._filtro_tipo.setCurrentIndex(0)
        self._filtro_data.setCurrentIndex(0)
        self._busca.blockSignals(False)
        self._filtro_tipo.blockSignals(False)
        self._filtro_data.blockSignals(False)
        self._aplicar_filtros()

    # ── Ações principais ──────────────────────────────────────────────────────

    def _abrir_wizard_curriculo(self) -> None:
        from atalaia.modules.servicos.ui.dialogo_selecionar_template import (
            DialogoSelecionarTemplate,
        )
        from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import WizardCurriculo

        sel = DialogoSelecionarTemplate(self)
        if sel.exec() != QDialog.DialogCode.Accepted:
            return
        tmpl = sel.template_escolhido()
        if not tmpl:
            return

        wiz = WizardCurriculo(
            tipo_template=tmpl["tipo"],
            template_id=tmpl["id"],
            parent=self,
        )
        wiz.exec()
        self._carregar()

    def _abrir_dialogo_recibo(self) -> None:
        from atalaia.modules.servicos.ui.dialogo_recibo import DialogoRecibo
        dlg = DialogoRecibo(self)
        dlg.exec()
        self._carregar()

    # ── Seleção e abertura de arquivos ────────────────────────────────────────

    def _doc_selecionado(self) -> DocumentoGerado | None:
        idx = self._tabela.currentIndex()
        if not idx.isValid():
            QMessageBox.warning(self, "Atenção", "Selecione um documento.")
            return None
        return self._modelo.doc_em_linha(idx.row())

    def _abrir_selecionado(self, tipo: str) -> None:
        doc = self._doc_selecionado()
        if doc is None:
            return
        caminho = doc.caminho_pdf if tipo == "pdf" else doc.caminho_docx
        if not caminho or not Path(caminho).exists():
            QMessageBox.warning(self, "Arquivo não encontrado",
                                f"O arquivo {tipo.upper()} não existe ou foi movido.")
            return
        try:
            abrir_arquivo(Path(caminho))
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível abrir o arquivo: {e}")

    # ── Regerar PDF (QThread) ─────────────────────────────────────────────────

    def _set_btns_enabled(self, enabled: bool) -> None:
        for btn in self._btns_acao:
            btn.setEnabled(enabled)
        if not enabled:
            self._btn_trocar.setEnabled(False)

    def _regerar_pdf(self, after_callback: "callable | None" = None) -> None:
        doc = self._doc_selecionado()
        if doc is None:
            return
        if not doc.caminho_docx or not Path(doc.caminho_docx).exists():
            QMessageBox.warning(self, "Arquivo não encontrado",
                                f"O arquivo DOCX não existe:\n{doc.caminho_docx}")
            return

        doc_id = doc.id
        self._pending_after_pdf = after_callback
        self._set_btns_enabled(False)
        self._btn_regerar.setText("Convertendo...")

        self._worker_pdf = _PDFWorker(Path(doc.caminho_docx))
        self._worker_pdf.concluido.connect(lambda pdf: self._on_pdf_concluido(doc_id, pdf))
        self._worker_pdf.erro.connect(self._on_pdf_erro)
        self._worker_pdf.finished.connect(self._on_thread_finalizada)
        self._worker_pdf.start()

    def _on_thread_finalizada(self) -> None:
        self._btn_regerar.setText("Regerar PDF")
        self._worker_pdf = None
        self._atualizar_btns_selecao()

    def _on_pdf_concluido(self, doc_id: int, pdf_path: Path) -> None:
        try:
            service.atualizar_caminho_pdf(doc_id, str(pdf_path))
        except Exception:
            pass
        self._carregar()
        QMessageBox.information(self, "Sucesso", "PDF gerado com sucesso.")
        if self._pending_after_pdf:
            cb = self._pending_after_pdf
            self._pending_after_pdf = None
            cb(pdf_path)

    def _on_pdf_erro(self, mensagem: str) -> None:
        self._pending_after_pdf = None
        QMessageBox.critical(self, "Erro na conversão", mensagem)

    # ── Helper: garante PDF existe ou inicia geração ──────────────────────────

    def _resolver_pdf_ou_pedir(
        self,
        doc: DocumentoGerado,
        callback: "callable",
    ) -> "Path | None":
        """
        Se o PDF existe em disco, retorna seu Path.
        Se não, pergunta ao usuário se deseja gerar agora — se sim, inicia a conversão
        em thread e registra callback para quando terminar. Retorna None.
        """
        if doc.caminho_pdf and Path(doc.caminho_pdf).exists():
            return Path(doc.caminho_pdf)

        resp = QMessageBox.question(
            self, "PDF não gerado",
            "PDF não gerado ainda. Deseja gerar agora antes de enviar?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if resp == QMessageBox.Yes:
            self._regerar_pdf(after_callback=callback)
        return None

    # ── WhatsApp ──────────────────────────────────────────────────────────────

    def _whatsapp(self) -> None:
        doc = self._doc_selecionado()
        if doc is None:
            return

        pdf = self._resolver_pdf_ou_pedir(
            doc, callback=lambda p: self._abrir_whatsapp(doc, p)
        )
        if pdf is not None:
            self._abrir_whatsapp(doc, pdf)

    def _abrir_whatsapp(self, doc: DocumentoGerado, pdf_path: Path) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        telefone = getattr(doc.cliente, "telefone", None) if doc.cliente else None
        if not telefone:
            QMessageBox.warning(self, "Sem telefone",
                                "Este documento não tem cliente vinculado com telefone.")
            return

        numero = re.sub(r"\D", "", telefone)
        if not numero.startswith("55"):
            numero = "55" + numero

        QApplication.clipboard().setText(str(pdf_path))

        resp = QMessageBox.information(
            self, "WhatsApp Web",
            f"O WhatsApp será aberto no navegador. Anexe o PDF manualmente.\n"
            f"Arquivo: {pdf_path}\n\n"
            f"(Caminho copiado para a área de transferência)",
            QMessageBox.Ok | QMessageBox.Cancel,
        )
        if resp == QMessageBox.Ok:
            QDesktopServices.openUrl(QUrl(f"https://wa.me/{numero}"))

    # ── E-mail ────────────────────────────────────────────────────────────────

    def _email(self) -> None:
        doc = self._doc_selecionado()
        if doc is None:
            return

        from atalaia.utils.email_sender import get_config_email
        if get_config_email() is None:
            QMessageBox.warning(self, "E-mail não configurado",
                                "Configure o e-mail em Configurações → E-mail antes de enviar.")
            return

        pdf = self._resolver_pdf_ou_pedir(
            doc, callback=lambda p: self._abrir_dialogo_email(doc, p)
        )
        if pdf is not None:
            self._abrir_dialogo_email(doc, pdf)

    # ── Estado dos botões dependentes de seleção ──────────────────────────────

    def _atualizar_btns_selecao(self) -> None:
        idx = self._tabela.currentIndex()
        tem_selecao = idx.isValid()
        em_conversao = self._worker_pdf is not None

        for btn in self._btns_acao:
            btn.setEnabled(tem_selecao and not em_conversao)

        if not tem_selecao or em_conversao:
            self._btn_trocar.setEnabled(False)
            self._btn_editar.setEnabled(False)
        else:
            doc = self._modelo.doc_em_linha(idx.row())
            pode = doc.tipo == TipoDocumentoEnum.curriculo and bool(doc.dados_json)
            self._btn_trocar.setEnabled(pode)
            self._btn_editar.setEnabled(pode)

    # ── Trocar Template ───────────────────────────────────────────────────────

    def _trocar_template(self) -> None:
        doc = self._doc_selecionado()
        if doc is None:
            return
        if not doc.dados_json:
            QMessageBox.warning(
                self, "Dados não disponíveis",
                "Este documento foi gerado antes da atualização do sistema e não possui "
                "dados salvos para reaproveitamento. Gere um novo currículo.",
            )
            return

        dlg = DialogoTrocaTemplate(doc, self)
        if dlg.exec() != QDialog.Accepted:
            return

        novo_template = dlg.template_selecionado()
        if not novo_template:
            return

        try:
            service.aplicar_novo_template(doc.id, novo_template)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível trocar o template:\n{e}")
            return

        self._carregar()
        QMessageBox.information(
            self, "Template alterado",
            "Template alterado. O PDF antigo foi removido do registro.\n"
            "Use 'Regerar PDF' para gerar o novo PDF.",
        )

    # ── Editar currículo existente ────────────────────────────────────────────

    def _editar_curriculo(self) -> None:
        doc = self._doc_selecionado()
        if doc is None:
            return
        if not doc.dados_json:
            QMessageBox.warning(
                self, "Sem dados",
                "Este documento foi gerado antes da atualização do sistema e não possui "
                "dados salvos. Gere um novo currículo.",
            )
            return

        from atalaia.modules.servicos.ui.dialogo_selecionar_template import (
            TEMPLATES_CURRICULO as _TMPLS,
        )
        from atalaia.modules.servicos.ui.dialogo_wizard_curriculo import WizardCurriculo

        dados = service.recuperar_dados_wizard(doc.id)
        if not dados:
            QMessageBox.warning(self, "Erro", "Não foi possível recuperar os dados do wizard.")
            return

        template_id = (doc.template_usado or "curriculo_basico_1").replace(".docx", "")
        tipo = "basico"
        for t in _TMPLS:
            if t["id"] == template_id:
                tipo = t["tipo"]
                break

        wiz = WizardCurriculo(
            tipo_template=tipo,
            template_id=template_id,
            dados_iniciais=dados,
            doc_id=doc.id,
            parent=self,
        )
        wiz.exec()
        self._carregar()

    def _abrir_dialogo_email(self, doc: DocumentoGerado, pdf_path: Path) -> None:
        from atalaia.ui.dialogo_envio_email import DialogoEnvioEmail
        import json
        try:
            dados = json.loads(doc.dados_json or "{}")
            nome_cli = dados.get("nome") or dados.get("nome_cliente") or ""
        except Exception:
            nome_cli = ""
        email_cli = getattr(doc.cliente, "email", "") if doc.cliente else ""
        dlg = DialogoEnvioEmail(
            email_destinatario=email_cli,
            nome_cliente=nome_cli,
            pdf_path=pdf_path,
            parent=self,
        )
        dlg.exec()
