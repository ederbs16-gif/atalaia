"""Widget reutilizável de endereço com busca automática de CEP."""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class _BuscarCepWorker(QThread):
    resultado = Signal(object)   # DadosCEP ou None
    erro = Signal(str)

    def __init__(self, cep: str):
        super().__init__()
        self._cep = cep

    def run(self) -> None:
        try:
            from atalaia.utils.cep import buscar_cep
            dados = buscar_cep(self._cep)
            self.resultado.emit(dados)
        except Exception as e:
            self.erro.emit(str(e))


class WidgetEndereco(QWidget):
    """
    Widget de endereço com busca de CEP via ViaCEP.

    Parâmetros:
        endereco_opcional: quando True, validar() retorna [] sem preenchimento.
    """

    def __init__(self, endereco_opcional: bool = False, parent=None):
        super().__init__(parent)
        self._endereco_opcional = endereco_opcional
        self._worker: _BuscarCepWorker | None = None
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self.chk_sem_cep = QCheckBox("Não sei o CEP")
        self.chk_sem_cep.toggled.connect(self._on_sem_cep)
        lay.addWidget(self.chk_sem_cep)

        # Linha de CEP
        self._cep_row = QWidget()
        cep_lay = QHBoxLayout(self._cep_row)
        cep_lay.setContentsMargins(0, 0, 0, 0)
        cep_lay.addWidget(QLabel("CEP:"))
        self.ed_cep = QLineEdit()
        self.ed_cep.setInputMask("00000-000")
        self.ed_cep.setMaximumWidth(110)
        self.ed_cep.textChanged.connect(self._on_cep_digitado)
        cep_lay.addWidget(self.ed_cep)
        self.btn_buscar = QPushButton("🔍 Buscar")
        self.btn_buscar.clicked.connect(self._buscar_cep)
        cep_lay.addWidget(self.btn_buscar)
        cep_lay.addStretch()
        lay.addWidget(self._cep_row)

        # Campos de endereço
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.ed_endereco = QLineEdit()
        self.ed_numero = QLineEdit()
        self.ed_numero.setMaximumWidth(90)
        self.ed_complemento = QLineEdit()
        self.ed_bairro = QLineEdit()
        self.ed_cidade = QLineEdit("Campo Grande")
        self.ed_uf = QLineEdit("MS")
        self.ed_uf.setInputMask(">AA")
        self.ed_uf.setMaximumWidth(50)

        row_end = QHBoxLayout()
        row_end.addWidget(self.ed_endereco, 3)
        row_end.addWidget(QLabel("Nº:"))
        row_end.addWidget(self.ed_numero)
        form.addRow("Endereço:", row_end)
        form.addRow("Complemento:", self.ed_complemento)
        form.addRow("Bairro:", self.ed_bairro)

        row_cid = QHBoxLayout()
        row_cid.addWidget(self.ed_cidade, 3)
        row_cid.addWidget(QLabel("UF:"))
        row_cid.addWidget(self.ed_uf)
        form.addRow("Cidade:", row_cid)

        lay.addLayout(form)

        # Estado inicial: campos editáveis (CEP ainda não foi buscado)
        self._set_campos_readonly(False)

    _ESTILO_READONLY = (
        "background-color: #2a2a2a; color: #aaaaaa; border: 1px solid #444;"
    )

    def _set_campos_readonly(self, readonly: bool) -> None:
        estilo = self._ESTILO_READONLY if readonly else ""
        for w in (self.ed_endereco, self.ed_bairro, self.ed_cidade, self.ed_uf):
            w.setReadOnly(readonly)
            w.setStyleSheet(estilo)
        # Número SEMPRE editável
        self.ed_numero.setReadOnly(False)
        self.ed_numero.setStyleSheet("")

    def _on_sem_cep(self, checked: bool) -> None:
        self._cep_row.setVisible(not checked)
        self._set_campos_readonly(False)  # todos editáveis quando sem CEP

    def _on_cep_digitado(self, texto: str) -> None:
        digitos = "".join(c for c in texto if c.isdigit())
        if len(digitos) == 8:
            self._buscar_cep()

    def _buscar_cep(self) -> None:
        if self._worker and self._worker.isRunning():
            return
        cep_raw = self.ed_cep.text()
        digitos = "".join(c for c in cep_raw if c.isdigit())
        if len(digitos) != 8:
            return
        self.btn_buscar.setEnabled(False)
        self.btn_buscar.setText("Buscando...")
        self._worker = _BuscarCepWorker(digitos)
        self._worker.resultado.connect(self._on_resultado_cep)
        self._worker.erro.connect(self._on_erro_cep)
        self._worker.start()

    def _on_resultado_cep(self, dados) -> None:
        self.btn_buscar.setEnabled(True)
        self.btn_buscar.setText("🔍 Buscar")
        if dados is None:
            QMessageBox.warning(
                self, "CEP não encontrado",
                "CEP não encontrado. Preencha o endereço manualmente."
            )
            self._set_campos_readonly(False)
            return
        self.ed_endereco.setText(dados.logradouro)
        self.ed_bairro.setText(dados.bairro)
        self.ed_cidade.setText(dados.cidade)
        self.ed_uf.setText(dados.uf)
        # Bloquear edição após busca bem-sucedida (campo Nº permanece livre)
        self._set_campos_readonly(True)
        self.ed_numero.setFocus()
        self.ed_numero.selectAll()

    def _on_erro_cep(self, msg: str) -> None:
        self.btn_buscar.setEnabled(True)
        self.btn_buscar.setText("🔍 Buscar")
        QMessageBox.warning(
            self, "Sem conexão",
            "Sem conexão com o serviço de CEP. Preencha o endereço manualmente."
        )
        self._set_campos_readonly(False)

    # --- API pública --------------------------------------------------------

    def dados(self) -> dict:
        return {
            "cep": self.ed_cep.text() if not self.chk_sem_cep.isChecked() else "",
            "endereco": self.ed_endereco.text().strip(),
            "numero": self.ed_numero.text().strip(),
            "complemento": self.ed_complemento.text().strip(),
            "bairro": self.ed_bairro.text().strip(),
            "cidade": self.ed_cidade.text().strip(),
            "uf": self.ed_uf.text().strip(),
        }

    def preencher(self, dados: dict) -> None:
        self.ed_cep.setText(dados.get("cep", ""))
        self.ed_endereco.setText(dados.get("endereco", ""))
        # Diagnóstico C10: ContratoParte usa a coluna 'numero_end' (banco),
        # enquanto este widget usa a chave 'numero'. Os chamadores (WidgetParte,
        # PaginaPartes/PaginaFiador.preencher) já repassam o dict com a chave
        # 'numero_end' quando vêm de um ContratoParte — o fallback abaixo
        # cobre os dois casos sem exigir que cada chamador remapeie a chave.
        self.ed_numero.setText(dados.get("numero", dados.get("numero_end", "")))
        self.ed_complemento.setText(dados.get("complemento", ""))
        self.ed_bairro.setText(dados.get("bairro", ""))
        self.ed_cidade.setText(dados.get("cidade", "Campo Grande"))
        self.ed_uf.setText(dados.get("uf", "MS"))

    def validar(self) -> list[str]:
        if self._endereco_opcional:
            return []
        erros: list[str] = []
        d = self.dados()
        if not d["endereco"]:
            erros.append("Endereço obrigatório.")
        if not d["numero"]:
            erros.append("Número do endereço obrigatório.")
        if not d["bairro"]:
            erros.append("Bairro obrigatório.")
        if not d["cidade"]:
            erros.append("Cidade obrigatória.")
        if not d["uf"]:
            erros.append("UF obrigatória.")
        if not self.chk_sem_cep.isChecked() and not d["cep"].replace("-", "").strip():
            erros.append("CEP obrigatório (ou marque 'Não sei o CEP').")
        return erros
