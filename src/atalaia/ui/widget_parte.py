"""Widget reutilizável de dados de uma parte contratual (PF ou PJ)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from atalaia.ui.widget_endereco import WidgetEndereco


def validar_cpf(cpf: str) -> bool:
    """Valida CPF pelos dígitos verificadores."""
    nums = [int(c) for c in cpf if c.isdigit()]
    if len(nums) != 11 or len(set(nums)) == 1:
        return False
    s = sum(nums[i] * (10 - i) for i in range(9))
    d1 = 0 if (s * 10 % 11) >= 10 else (s * 10 % 11)
    s = sum(nums[i] * (11 - i) for i in range(10))
    d2 = 0 if (s * 10 % 11) >= 10 else (s * 10 % 11)
    return nums[9] == d1 and nums[10] == d2


def validar_cnpj(cnpj: str) -> bool:
    """Valida CNPJ pelos dígitos verificadores."""
    nums = [int(c) for c in cnpj if c.isdigit()]
    if len(nums) != 14 or len(set(nums)) == 1:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = 11 - (sum(n * p for n, p in zip(nums[:12], pesos1)) % 11)
    d1 = 0 if d1 >= 10 else d1
    d2 = 11 - (sum(n * p for n, p in zip(nums[:13], pesos2)) % 11)
    d2 = 0 if d2 >= 10 else d2
    return nums[12] == d1 and nums[13] == d2


class _DialogoBuscarCliente(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Buscar Cliente")
        self.setMinimumWidth(520)
        self.cliente_selecionado = None
        self._clientes: list = []
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        self.ed_busca = QLineEdit()
        self.ed_busca.setPlaceholderText("Nome ou CPF/CNPJ...")
        self.ed_busca.textChanged.connect(self._buscar)
        lay.addWidget(self.ed_busca)

        self.tabela = QTableWidget(0, 3)
        self.tabela.setHorizontalHeaderLabels(["Nome", "CPF/Doc.", "Telefone"])
        self.tabela.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela.doubleClicked.connect(self._selecionar)
        lay.addWidget(self.tabela)

        btns = QDialogButtonBox(QDialogButtonBox.Cancel | QDialogButtonBox.Ok)
        btns.button(QDialogButtonBox.Ok).setText("Selecionar")
        btns.accepted.connect(self._selecionar)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

        self._buscar("")

    def _buscar(self, termo: str) -> None:
        try:
            from atalaia.modules.clientes.service import buscar_clientes_por_termo
            self._clientes = buscar_clientes_por_termo(termo)
            self.tabela.setRowCount(len(self._clientes))
            for i, c in enumerate(self._clientes):
                self.tabela.setItem(i, 0, QTableWidgetItem(c.nome))
                self.tabela.setItem(i, 1, QTableWidgetItem(c.documento or ""))
                self.tabela.setItem(i, 2, QTableWidgetItem(getattr(c, "telefone", "") or ""))
        except Exception:
            self._clientes = []

    def _selecionar(self) -> None:
        row = self.tabela.currentRow()
        if 0 <= row < len(self._clientes):
            self.cliente_selecionado = self._clientes[row]
            self.accept()


class WidgetParte(QWidget):
    """
    Widget de cadastro de uma parte contratual (Pessoa Física ou Jurídica).

    Parâmetros:
        papel: chave do papel (ex: 'locador', 'locatario')
        ordem: número da parte (1 = principal, 2+ = cônjuge/sócio)
        removivel: se True, mostra botão de remoção
        endereco_opcional: repassa para WidgetEndereco interno
    """

    def __init__(self, papel: str, ordem: int = 1, removivel: bool = False,
                 endereco_opcional: bool = False, parent=None):
        super().__init__(parent)
        self._papel = papel
        self._ordem = ordem
        self._cliente_id: int | None = None
        self._build(removivel, endereco_opcional)

    def _build(self, removivel: bool, endereco_opcional: bool) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        # Cabeçalho
        topo = QHBoxLayout()
        label_texto = "Cônjuge/Sócio" if self._ordem > 1 else self._papel.replace("_", " ").capitalize()
        lbl = QLabel(f"<b>{label_texto}</b>")
        topo.addWidget(lbl)

        btn_buscar = QPushButton("🔍 Buscar no cadastro de clientes")
        btn_buscar.setFlat(True)
        btn_buscar.setStyleSheet("color: #00B89A; text-decoration: underline;")
        btn_buscar.clicked.connect(self._buscar_cliente)
        topo.addWidget(btn_buscar)
        topo.addStretch()

        if removivel:
            btn_rem = QPushButton("✕ Remover")
            btn_rem.setStyleSheet("color: #e74c3c;")
            btn_rem.clicked.connect(lambda: self.setParent(None))
            topo.addWidget(btn_rem)

        lay.addLayout(topo)

        # Seletor PF / PJ
        tipo_row = QHBoxLayout()
        tipo_row.addWidget(QLabel("Tipo:"))
        self._bg_tipo = QButtonGroup(self)
        self.rb_pf = QRadioButton("Pessoa Física")
        self.rb_pj = QRadioButton("Pessoa Jurídica")
        self.rb_pf.setChecked(True)
        self._bg_tipo.addButton(self.rb_pf)
        self._bg_tipo.addButton(self.rb_pj)
        tipo_row.addWidget(self.rb_pf)
        tipo_row.addWidget(self.rb_pj)
        tipo_row.addStretch()
        lay.addLayout(tipo_row)

        # Formulário PF
        self._form_pf = QWidget()
        form_pf = QFormLayout(self._form_pf)
        form_pf.setContentsMargins(0, 0, 0, 0)
        form_pf.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.ed_nome = QLineEdit()
        self.ed_nome.setPlaceholderText("Nome completo *")
        self.ed_nacionalidade = QLineEdit("Brasileira")
        self.combo_estado_civil = QComboBox()
        self.combo_estado_civil.addItems(["Solteiro(a)", "Casado(a)", "Divorciado(a)", "Viúvo(a)", "União Estável", "Outro"])
        self.ed_profissao = QLineEdit()
        self.ed_rg = QLineEdit()
        self.ed_rg.setMaxLength(20)
        self.ed_orgao_emissor = QLineEdit("SSP/MS")
        self.ed_orgao_emissor.setMaximumWidth(100)

        self.ed_cpf = QLineEdit()
        self.ed_cpf.setInputMask("000.000.000-00")
        self.ed_cpf.setMaximumWidth(150)
        self._lbl_cpf_status = QLabel()
        self._lbl_cpf_status.setMinimumWidth(24)
        self.ed_cpf.textChanged.connect(self._validar_cpf_live)

        row_cpf = QHBoxLayout()
        row_cpf.addWidget(self.ed_cpf)
        row_cpf.addWidget(self._lbl_cpf_status)
        row_cpf.addStretch()

        row_rg = QHBoxLayout()
        row_rg.addWidget(self.ed_rg)
        row_rg.addWidget(QLabel("Órgão:"))
        row_rg.addWidget(self.ed_orgao_emissor)

        form_pf.addRow("Nome *:", self.ed_nome)
        form_pf.addRow("Nacionalidade:", self.ed_nacionalidade)
        form_pf.addRow("Estado civil:", self.combo_estado_civil)
        form_pf.addRow("Profissão:", self.ed_profissao)
        form_pf.addRow("RG:", row_rg)
        form_pf.addRow("CPF *:", row_cpf)

        lay.addWidget(self._form_pf)

        # Formulário PJ
        self._form_pj = QWidget()
        form_pj = QFormLayout(self._form_pj)
        form_pj.setContentsMargins(0, 0, 0, 0)
        form_pj.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.ed_razao_social = QLineEdit()
        self.ed_razao_social.setPlaceholderText("Razão Social *")
        self.ed_cnpj = QLineEdit()
        self.ed_cnpj.setInputMask("00.000.000/0000-00")
        self.ed_cnpj.setMaximumWidth(180)
        self._lbl_cnpj_status = QLabel()
        self._lbl_cnpj_status.setMinimumWidth(24)
        self.ed_cnpj.textChanged.connect(self._validar_cnpj_live)

        row_cnpj = QHBoxLayout()
        row_cnpj.addWidget(self.ed_cnpj)
        row_cnpj.addWidget(self._lbl_cnpj_status)
        row_cnpj.addStretch()

        form_pj.addRow("Razão Social *:", self.ed_razao_social)
        form_pj.addRow("CNPJ *:", row_cnpj)

        self._form_pj.setVisible(False)
        lay.addWidget(self._form_pj)

        # Conectar seletor PF/PJ
        self.rb_pf.toggled.connect(self._on_tipo_pessoa)

        # Endereço
        self.wgt_endereco = WidgetEndereco(endereco_opcional=endereco_opcional)
        lay.addWidget(self.wgt_endereco)

    def _on_tipo_pessoa(self, pf: bool) -> None:
        self._form_pf.setVisible(pf)
        self._form_pj.setVisible(not pf)

    def _validar_cpf_live(self, texto: str) -> None:
        digitos = "".join(c for c in texto if c.isdigit())
        if not digitos or len(digitos) < 11:
            self._lbl_cpf_status.setText("")
            self.ed_cpf.setStyleSheet("")
            return
        if validar_cpf(texto):
            self._lbl_cpf_status.setText("✓")
            self._lbl_cpf_status.setStyleSheet("color: #27ae60; font-weight: bold;")
            self.ed_cpf.setStyleSheet("border: 1px solid #27ae60;")
        else:
            self._lbl_cpf_status.setText("✗")
            self._lbl_cpf_status.setStyleSheet("color: #e74c3c; font-weight: bold;")
            self.ed_cpf.setStyleSheet("border: 1px solid #e74c3c;")

    def _validar_cnpj_live(self, texto: str) -> None:
        digitos = "".join(c for c in texto if c.isdigit())
        if not digitos or len(digitos) < 14:
            self._lbl_cnpj_status.setText("")
            self.ed_cnpj.setStyleSheet("")
            return
        if validar_cnpj(texto):
            self._lbl_cnpj_status.setText("✓")
            self._lbl_cnpj_status.setStyleSheet("color: #27ae60; font-weight: bold;")
            self.ed_cnpj.setStyleSheet("border: 1px solid #27ae60;")
        else:
            self._lbl_cnpj_status.setText("✗")
            self._lbl_cnpj_status.setStyleSheet("color: #e74c3c; font-weight: bold;")
            self.ed_cnpj.setStyleSheet("border: 1px solid #e74c3c;")

    def _buscar_cliente(self) -> None:
        dlg = _DialogoBuscarCliente(self)
        if dlg.exec() == QDialog.Accepted and dlg.cliente_selecionado:
            c = dlg.cliente_selecionado
            self._cliente_id = c.id
            doc = c.documento or ""
            digitos = "".join(x for x in doc if x.isdigit())
            if len(digitos) == 14:
                self.rb_pj.setChecked(True)
                self.ed_razao_social.setText(c.nome)
                self.ed_cnpj.setText(doc)
            else:
                self.rb_pf.setChecked(True)
                self.ed_nome.setText(c.nome)
                if len(digitos) == 11:
                    self.ed_cpf.setText(doc)
                elif digitos:
                    self.ed_rg.setText(doc)

    # --- API pública --------------------------------------------------------

    def eh_pj(self) -> bool:
        return self.rb_pj.isChecked()

    def dados(self) -> dict:
        end = self.wgt_endereco.dados()
        base = {
            "cliente_id": self._cliente_id,
            "papel": self._papel,
            "ordem": self._ordem,
            "endereco": end.get("endereco", ""),
            "numero_end": end.get("numero", ""),
            "complemento": end.get("complemento", ""),
            "bairro": end.get("bairro", ""),
            "cidade": end.get("cidade", ""),
            "uf": end.get("uf", ""),
            "cep": end.get("cep", ""),
        }
        if self.eh_pj():
            base.update({
                "tipo_pessoa": "juridica",
                "nome": self.ed_razao_social.text().strip().upper(),
                "cpf": self.ed_cnpj.text().strip(),
                "nacionalidade": "",
                "estado_civil": "",
                "profissao": "",
                "rg": "",
                "orgao_emissor_rg": "",
            })
        else:
            base.update({
                "tipo_pessoa": "fisica",
                "nome": self.ed_nome.text().strip().upper(),
                "nacionalidade": self.ed_nacionalidade.text().strip(),
                "estado_civil": self.combo_estado_civil.currentText(),
                "profissao": self.ed_profissao.text().strip(),
                "rg": self.ed_rg.text().strip(),
                "orgao_emissor_rg": self.ed_orgao_emissor.text().strip(),
                "cpf": self.ed_cpf.text().strip(),
            })
        return base

    def preencher(self, dados: dict) -> None:
        self._cliente_id = dados.get("cliente_id")
        tipo = dados.get("tipo_pessoa", "fisica")
        if tipo == "juridica":
            self.rb_pj.setChecked(True)
            self.ed_razao_social.setText(dados.get("nome", ""))
            self.ed_cnpj.setText(dados.get("cpf", ""))
        else:
            self.rb_pf.setChecked(True)
            self.ed_nome.setText(dados.get("nome", ""))
            self.ed_nacionalidade.setText(dados.get("nacionalidade", "Brasileira"))
            ec = dados.get("estado_civil", "")
            idx = self.combo_estado_civil.findText(ec)
            if idx >= 0:
                self.combo_estado_civil.setCurrentIndex(idx)
            self.ed_profissao.setText(dados.get("profissao", ""))
            self.ed_rg.setText(dados.get("rg", ""))
            self.ed_orgao_emissor.setText(dados.get("orgao_emissor_rg", "SSP/MS"))
            self.ed_cpf.setText(dados.get("cpf", ""))
        self.wgt_endereco.preencher(dados)

    def dados_endereco(self) -> dict:
        """Retorna apenas os campos de endereço, para cópia em 'mesmo endereço'."""
        end = self.wgt_endereco.dados()
        return {
            "endereco": end.get("endereco", ""),
            "numero_end": end.get("numero", ""),
            "complemento": end.get("complemento", ""),
            "bairro": end.get("bairro", ""),
            "cidade": end.get("cidade", ""),
            "uf": end.get("uf", ""),
            "cep": end.get("cep", ""),
        }

    def _validar_identidade(self) -> list[str]:
        """Valida nome/documento (PF ou PJ), sem incluir validação de endereço."""
        erros: list[str] = []
        if self.eh_pj():
            if not self.ed_razao_social.text().strip():
                erros.append(f"Razão Social obrigatória ({self._papel} {self._ordem}).")
            cnpj = self.ed_cnpj.text().strip()
            if not "".join(c for c in cnpj if c.isdigit()):
                erros.append(f"CNPJ obrigatório ({self._papel} {self._ordem}).")
            elif not validar_cnpj(cnpj):
                erros.append(f"CNPJ inválido ({self._papel} {self._ordem}).")
        else:
            if not self.ed_nome.text().strip():
                erros.append(f"Nome obrigatório ({self._papel} {self._ordem}).")
            cpf = self.ed_cpf.text().strip()
            digitos_cpf = "".join(c for c in cpf if c.isdigit())
            if not digitos_cpf:
                erros.append(f"CPF obrigatório ({self._papel} {self._ordem}).")
            elif len(digitos_cpf) == 11 and not validar_cpf(cpf):
                erros.append(f"CPF inválido ({self._papel} {self._ordem}).")
        return erros

    def validar(self) -> list[str]:
        erros = self._validar_identidade()
        erros.extend(self.wgt_endereco.validar())
        return erros
