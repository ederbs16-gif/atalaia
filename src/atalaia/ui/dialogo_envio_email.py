from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)


# ── Worker de envio em thread ─────────────────────────────────────────────────

class _EmailWorker(QObject):
    concluido = Signal()
    erro      = Signal(str)

    def __init__(
        self,
        destinatario: str,
        assunto: str,
        corpo: str,
        anexo: Path | None,
    ) -> None:
        super().__init__()
        self._dest   = destinatario
        self._assunto = assunto
        self._corpo  = corpo
        self._anexo  = anexo

    def run(self) -> None:
        try:
            from atalaia.utils.email_sender import enviar_email
            enviar_email(self._dest, self._assunto, self._corpo, self._anexo)
            self.concluido.emit()
        except Exception as exc:
            self.erro.emit(str(exc))


# ── Diálogo ───────────────────────────────────────────────────────────────────

class DialogoEnvioEmail(QDialog):
    def __init__(
        self,
        email_destinatario: str = "",
        nome_cliente: str = "",
        pdf_path: Path | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Enviar por E-mail")
        self.setMinimumWidth(560)
        self._pdf_path = pdf_path
        self._thread: QThread | None = None
        self._worker: _EmailWorker | None = None
        self._build(email_destinatario, nome_cliente)

    def _build(self, email_dest: str, nome_cli: str) -> None:
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._para    = QLineEdit(email_dest)
        self._assunto = QLineEdit(f"Documento — {nome_cli}" if nome_cli else "Documento")

        nome_empresa = self._get_nome_empresa()
        self._corpo = QTextEdit()
        self._corpo.setPlainText(
            f"Segue em anexo o documento solicitado.\n\nAtenciosamente,\n{nome_empresa}"
        )
        self._corpo.setMinimumHeight(120)

        row_anexo = QHBoxLayout()
        self._anexo_campo = QLineEdit(str(self._pdf_path) if self._pdf_path else "")
        self._anexo_campo.setReadOnly(True)
        btn_trocar = QPushButton("Trocar arquivo")
        btn_trocar.clicked.connect(self._trocar_anexo)
        row_anexo.addWidget(self._anexo_campo, 1)
        row_anexo.addWidget(btn_trocar)

        form.addRow("Para:",       self._para)
        form.addRow("Assunto:",    self._assunto)
        form.addRow("Mensagem:",   self._corpo)
        form.addRow("Anexo (PDF):", row_anexo)
        lay.addLayout(form)

        row_btns = QHBoxLayout()
        row_btns.addStretch()
        self._btn_enviar = QPushButton("Enviar")
        self._btn_enviar.setDefault(True)
        self._btn_enviar.clicked.connect(self._enviar)
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        row_btns.addWidget(self._btn_enviar)
        row_btns.addWidget(btn_cancelar)
        lay.addLayout(row_btns)

    def _get_nome_empresa(self) -> str:
        try:
            from atalaia.modules.configuracoes import service as cfg
            return cfg.get_configs_empresa().get("nome_empresa", "") or "Atalaia"
        except Exception:
            return "Atalaia"

    def _trocar_anexo(self) -> None:
        inicio = str(self._pdf_path.parent) if self._pdf_path else ""
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar PDF", inicio, "PDF (*.pdf)")
        if path:
            self._pdf_path = Path(path)
            self._anexo_campo.setText(path)

    def _enviar(self) -> None:
        para = self._para.text().strip()
        if "@" not in para or "." not in para:
            QMessageBox.warning(self, "E-mail inválido",
                                "Informe um endereço de e-mail válido no campo 'Para'.")
            return

        self._btn_enviar.setEnabled(False)
        self._btn_enviar.setText("Enviando...")

        self._worker = _EmailWorker(
            destinatario=para,
            assunto=self._assunto.text().strip(),
            corpo=self._corpo.toPlainText(),
            anexo=self._pdf_path,
        )
        self._thread = QThread()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.concluido.connect(self._on_sucesso)
        self._worker.erro.connect(self._on_erro)
        self._worker.concluido.connect(self._thread.quit)
        self._worker.erro.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_sucesso(self) -> None:
        self.accept()
        QMessageBox.information(self.parent(), "E-mail enviado", "E-mail enviado com sucesso.")

    def _on_erro(self, mensagem: str) -> None:
        self._btn_enviar.setEnabled(True)
        self._btn_enviar.setText("Enviar")
        QMessageBox.critical(self, "Erro ao enviar", mensagem)
