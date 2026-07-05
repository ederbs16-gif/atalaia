"""Wizard de geração de currículo — páginas condicionais por tipo de template."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWizard,
    QWizardPage,
    QWidget,
)

from atalaia.modules.servicos import service
from atalaia.modules.servicos.utils import abrir_arquivo


# ── Helper de ícone de ajuda ──────────────────────────────────────────────────

def _icone_ajuda(texto: str) -> QPushButton:
    btn = QPushButton("?")
    btn.setFixedSize(18, 18)
    btn.setToolTip(texto)
    btn.setStyleSheet("""
        QPushButton {
            border: 1px solid #888;
            border-radius: 9px;
            color: #aaa;
            background: transparent;
            font-size: 11px;
            font-weight: bold;
        }
        QPushButton:hover { border-color: #fff; color: #fff; }
    """)
    btn.setCursor(Qt.CursorShape.WhatsThisCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    return btn


def _campo_com_ajuda(campo: QWidget, tooltip: str) -> QHBoxLayout:
    """Retorna QHBoxLayout com campo + ícone de ajuda; usar como field em addRow('Label', layout)."""
    h = QHBoxLayout()
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(4)
    h.addWidget(campo)
    h.addWidget(_icone_ajuda(tooltip))
    return h


# ══════════════════════════════════════════════════════════════════════════════
# Página 0 — Dados Pessoais
# ══════════════════════════════════════════════════════════════════════════════

_ESTADOS_CIVIS = [
    "Solteiro(a)", "Casado(a)", "União Estável",
    "Divorciado(a)", "Viúvo(a)", "Outro",
]

class PaginaDadosPessoais(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Dados Pessoais")
        self.setSubTitle("Preencha suas informações básicas.")

        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._nome = QLineEdit()

        # Telefone + Data de nascimento na mesma linha
        self._tel  = QLineEdit(); self._tel.setPlaceholderText("(67) 99999-9999")
        self._nasc = QDateEdit()
        self._nasc.setCalendarPopup(True)
        self._nasc.setDisplayFormat("dd/MM/yyyy")
        self._nasc.setMinimumDate(QDate(1930, 1, 1))
        self._nasc.setMaximumDate(QDate.currentDate())
        self._nasc.setDate(QDate(1990, 1, 1))
        linha_tel_nasc = QWidget()
        h_tel = QHBoxLayout(linha_tel_nasc)
        h_tel.setContentsMargins(0, 0, 0, 0)
        h_tel.setSpacing(8)
        h_tel.addWidget(self._tel, stretch=1)
        h_tel.addWidget(QLabel("Nascimento:"))
        h_tel.addWidget(self._nasc)

        self._email = QLineEdit(); self._email.setPlaceholderText("email@exemplo.com")

        # Endereço + Número na mesma linha
        self._endereco = QLineEdit(); self._endereco.setPlaceholderText("Rua / Avenida")
        self._numero   = QLineEdit(); self._numero.setPlaceholderText("Nº")
        self._numero.setFixedWidth(70)
        linha_end = QWidget()
        h_end = QHBoxLayout(linha_end)
        h_end.setContentsMargins(0, 0, 0, 0)
        h_end.setSpacing(4)
        h_end.addWidget(self._endereco, stretch=1)
        h_end.addWidget(QLabel("Nº"))
        h_end.addWidget(self._numero)

        self._bairro = QLineEdit(); self._bairro.setPlaceholderText("Bairro")
        self._cidade = QLineEdit(); self._cidade.setPlaceholderText("Cidade/UF")

        # Estado Civil + Nacionalidade na mesma linha
        self._estado_civil  = QComboBox()
        self._estado_civil.addItems(_ESTADOS_CIVIS)
        self._nacionalidade = QLineEdit(); self._nacionalidade.setPlaceholderText("Brasileira")
        linha_ec_nac = QWidget()
        h_ec = QHBoxLayout(linha_ec_nac)
        h_ec.setContentsMargins(0, 0, 0, 0)
        h_ec.setSpacing(8)
        h_ec.addWidget(self._estado_civil, stretch=1)
        h_ec.addWidget(QLabel("Nacionalidade:"))
        h_ec.addWidget(self._nacionalidade, stretch=1)

        self._cnh = QLineEdit(); self._cnh.setPlaceholderText("Ex: Categoria B")

        lay.addRow("Nome completo *", self._nome)
        lay.addRow("Telefone / Nascimento", linha_tel_nasc)
        lay.addRow("E-mail", self._email)
        lay.addRow("Endereço", linha_end)
        lay.addRow("Bairro", self._bairro)
        lay.addRow("Cidade/UF", self._cidade)
        lay.addRow("Estado Civil / Nacionalidade", linha_ec_nac)
        lay.addRow("CNH (opcional)", self._cnh)

        self.registerField("nome*", self._nome)

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        if d.get("nome") and not self._nome.text().strip():
            self._nome.setText(d["nome"])
        if not self._cidade.text().strip():
            self._cidade.setText(d.get("cidade", "Campo Grande – MS"))
        if not self._nacionalidade.text().strip():
            self._nacionalidade.setText(d.get("nacionalidade", "Brasileira"))
        for attr, chave in [
            ("_tel", "telefone"), ("_email", "email"),
            ("_endereco", "endereco"), ("_numero", "numero"),
            ("_bairro", "bairro"), ("_cnh", "cnh"),
        ]:
            campo = getattr(self, attr)
            if not campo.text().strip() and d.get(chave):
                campo.setText(d[chave])
        if d.get("estado_civil"):
            idx = self._estado_civil.findText(d["estado_civil"])
            if idx >= 0:
                self._estado_civil.setCurrentIndex(idx)
        if not self._nacionalidade.text().strip():
            self._nacionalidade.setText(d.get("nacionalidade", "Brasileira"))

    def dados(self) -> dict:
        return {
            "nome":            self._nome.text().strip().upper(),
            "nascimento":      self._nasc.date().toString("dd/MM/yyyy"),
            "data_nascimento": self._nasc.date().toString("dd/MM/yyyy"),
            "telefone":        self._tel.text().strip(),
            "email":           self._email.text().strip(),
            "endereco":        self._endereco.text().strip(),
            "numero":          self._numero.text().strip(),
            "bairro":          self._bairro.text().strip(),
            "cidade":          self._cidade.text().strip(),
            "estado_civil":    self._estado_civil.currentText(),
            "nacionalidade":   self._nacionalidade.text().strip(),
            "cnh":             self._cnh.text().strip(),
        }


# ══════════════════════════════════════════════════════════════════════════════
# Página 1 — Escolaridade / Formação
# ══════════════════════════════════════════════════════════════════════════════

_GRAUS = [
    "Ensino Fundamental Incompleto", "Ensino Fundamental Completo",
    "Ensino Médio Incompleto", "Ensino Médio Completo",
    "Curso Técnico", "Ensino Superior Incompleto",
    "Ensino Superior Completo – Bacharelado",
    "Ensino Superior Completo – Licenciatura",
    "Ensino Superior Completo – Tecnólogo",
    "Pós-graduação – Especialização", "Pós-graduação – MBA",
    "Mestrado", "Doutorado", "Pós-doutorado",
    "Curso Livre / Extensão", "Certificação Profissional", "Outro",
]


class _LinhaFormacao(QWidget):
    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(4)

        lay = QFormLayout()
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        lay.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self._grau   = QComboBox(); self._grau.addItems(_GRAUS)
        self._curso  = QLineEdit(); self._curso.setPlaceholderText("Curso / Área")
        self._escola = QLineEdit(); self._escola.setPlaceholderText("Escola / Instituição")
        self._ano    = QDateEdit()
        self._ano.setCalendarPopup(True)
        self._ano.setDisplayFormat("yyyy")
        self._ano.setMinimumDate(QDate(1940, 1, 1))
        self._ano.setMaximumDate(QDate(2040, 1, 1))
        self._ano.setDate(QDate.currentDate())

        lay.addRow("Grau:", self._grau)
        lay.addRow("Curso / Área:", self._curso)
        lay.addRow("Escola / Instituição:", self._escola)
        lay.addRow("Ano de conclusão:", self._ano)
        outer.addLayout(lay)

        btn_rem = QPushButton("✕ Remover")
        btn_rem.setMaximumWidth(120)
        btn_rem.clicked.connect(self.deleteLater)
        outer.addWidget(btn_rem, alignment=Qt.AlignRight)

        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #44445a;")
        outer.addWidget(sep)

    def set_dados(self, d: dict) -> None:
        idx = self._grau.findText(d.get("grau", ""))
        if idx >= 0:
            self._grau.setCurrentIndex(idx)
        self._curso.setText(d.get("curso", ""))
        self._escola.setText(d.get("escola", ""))
        ano_str = d.get("ano_conclusao", "")
        if ano_str and str(ano_str).isdigit():
            self._ano.setDate(QDate(int(ano_str), 1, 1))

    def dados(self) -> dict:
        return {
            "grau":          self._grau.currentText(),
            "curso":         self._curso.text().strip(),
            "escola":        self._escola.text().strip(),
            "ano_conclusao": self._ano.date().toString("yyyy"),
        }


class PaginaEscolaridade(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Escolaridade / Formação")
        self.setSubTitle("Adicione sua formação acadêmica e certificações.")

        root = QVBoxLayout(self)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumHeight(250)
        self._container = QWidget()
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.addStretch()
        scroll.setWidget(self._container)
        root.addWidget(scroll)

        btn_add = QPushButton("+ Adicionar formação")
        btn_add.clicked.connect(self._adicionar)
        root.addWidget(btn_add)
        self._adicionar()

    def _adicionar(self) -> None:
        self._lay.insertWidget(self._lay.count() - 1, _LinhaFormacao())

    def _limpar_blocos(self) -> None:
        indices = [
            i for i in range(self._lay.count())
            if isinstance(self._lay.itemAt(i).widget(), _LinhaFormacao)
        ]
        for i in reversed(indices):
            w = self._lay.takeAt(i).widget()
            if w:
                w.deleteLater()

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        formacoes = d.get("formacoes", [])
        if not formacoes:
            return
        self._limpar_blocos()
        for f in formacoes:
            linha = _LinhaFormacao()
            self._lay.insertWidget(self._lay.count() - 1, linha)
            linha.set_dados(f)

    def dados(self) -> dict:
        formacoes = []
        for i in range(self._lay.count()):
            item = self._lay.itemAt(i)
            if item and isinstance(item.widget(), _LinhaFormacao):
                d = item.widget().dados()
                if any(d.values()):
                    formacoes.append(d)
        escolaridade_bloco = "\n".join(
            f"{f['grau']} — {f['escola']} ({f['ano_conclusao']})"
            for f in formacoes
        )
        return {
            "formacoes":        formacoes,
            "escolaridade":     formacoes[0]["grau"] if formacoes else "",
            "escolaridade_bloco": escolaridade_bloco,
            "curso":            formacoes[0]["curso"] if formacoes else "",
            "periodo_formacao": "",
        }


# ══════════════════════════════════════════════════════════════════════════════
# Página 2 — Idiomas
# ══════════════════════════════════════════════════════════════════════════════

class PaginaIdiomas(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Idiomas")
        self.setSubTitle("Informe os idiomas que você domina.")

        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._idiomas = QTextEdit()
        self._idiomas.setMinimumHeight(120)
        self._idiomas.setPlaceholderText(
            "Ex:\nInglês – Intermediário\nEspanhol – Básico"
        )
        lay.addRow("Idiomas:", self._idiomas)

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        if d.get("idiomas") and not self._idiomas.toPlainText().strip():
            v = d["idiomas"]
            if isinstance(v, list):
                self._idiomas.setPlainText("\n".join(v))
            else:
                self._idiomas.setPlainText(str(v))

    def dados(self) -> str:
        return self._idiomas.toPlainText().strip()


# ══════════════════════════════════════════════════════════════════════════════
# Página 3 — Experiência Profissional
# ══════════════════════════════════════════════════════════════════════════════

class _GrupoExperiencia(QGroupBox):
    def __init__(self, numero: int):
        super().__init__(f"Experiência {numero}")
        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._empresa = QLineEdit()
        self._cargo   = QLineEdit()
        self._periodo = QLineEdit(); self._periodo.setPlaceholderText("Ex: Jan/2022 – Dez/2023")
        self._cidade_empresa = QLineEdit(); self._cidade_empresa.setPlaceholderText("Ex: Campo Grande/MS")

        self._descricao = QTextEdit()
        self._descricao.setMinimumHeight(60)
        self._descricao.setPlaceholderText(
            "Descreva as principais atividades e realizações nesta função. "
            "Ex: Atendimento ao público, controle de estoque, aumento de 20% nas vendas."
        )

        lay.addRow("Empresa", self._empresa)
        lay.addRow("Cargo", self._cargo)
        lay.addRow("Período", self._periodo)
        lay.addRow("Cidade", self._cidade_empresa)
        lay.addRow(
            "Atividades / Realizações",
            _campo_com_ajuda(
                self._descricao,
                "Descreva as principais atividades e realizações nesta função. "
                "Ex: Atendimento ao público, controle de estoque.",
            ),
        )

        btn_rem = QPushButton("Remover esta experiência")
        btn_rem.clicked.connect(self.deleteLater)
        lay.addRow("", btn_rem)

    def set_dados(self, d: dict) -> None:
        self._empresa.setText(d.get("empresa", ""))
        self._cargo.setText(d.get("cargo", ""))
        self._periodo.setText(d.get("periodo", ""))
        self._cidade_empresa.setText(d.get("cidade_empresa", ""))
        self._descricao.setPlainText(d.get("descricao", ""))

    def dados(self) -> dict:
        return {
            "empresa":        self._empresa.text().strip(),
            "cargo":          self._cargo.text().strip(),
            "periodo":        self._periodo.text().strip(),
            "cidade_empresa": self._cidade_empresa.text().strip(),
            "descricao":      self._descricao.toPlainText().strip(),
        }


class PaginaExperiencias(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Experiência Profissional")
        self.setSubTitle("Adicione suas experiências profissionais.")
        self._contador = 0

        root = QVBoxLayout(self)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumHeight(300)
        self._container = QWidget()
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.addStretch()
        scroll.setWidget(self._container)
        root.addWidget(scroll)

        btn_add = QPushButton("+ Adicionar experiência")
        btn_add.clicked.connect(self._adicionar)
        root.addWidget(btn_add)

    def _adicionar(self) -> None:
        self._contador += 1
        grp = _GrupoExperiencia(self._contador)
        self._lay.insertWidget(self._lay.count() - 1, grp)
        return grp

    def _limpar_blocos(self) -> None:
        indices = [
            i for i in range(self._lay.count())
            if isinstance(self._lay.itemAt(i).widget(), _GrupoExperiencia)
        ]
        for i in reversed(indices):
            w = self._lay.takeAt(i).widget()
            if w:
                w.deleteLater()
        self._contador = 0

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        experiencias = d.get("experiencias", [])
        if not experiencias:
            return
        self._limpar_blocos()
        for exp in experiencias:
            grp = self._adicionar()
            grp.set_dados(exp)

    def dados(self) -> list[dict]:
        result = []
        for i in range(self._lay.count()):
            item = self._lay.itemAt(i)
            if item and isinstance(item.widget(), _GrupoExperiencia):
                d = item.widget().dados()
                if any(d.values()):
                    result.append(d)
        return result


# ══════════════════════════════════════════════════════════════════════════════
# Página 4 — Objetivo / Disponibilidade
# ══════════════════════════════════════════════════════════════════════════════

_TEXTO_PADRAO_OBJETIVO = (
    "Produzir com afinco, procurar sempre estar atualizado com as normas da empresa. "
    "Relacionar-me sempre da melhor maneira com os colegas de trabalho e acima de tudo "
    "ser sempre honesto e pontual."
)


class PaginaObjetivo(QWizardPage):
    TEXTO_PADRAO = _TEXTO_PADRAO_OBJETIVO

    def __init__(self):
        super().__init__()
        self.setTitle("Objetivo e Disponibilidade")
        self.setSubTitle("Informe seu objetivo profissional e disponibilidade.")

        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._check_padrao = QCheckBox("Usar texto padrão")
        self._check_padrao.setChecked(True)
        lay.addRow("", self._check_padrao)

        self._objetivo = QTextEdit()
        self._objetivo.setMinimumHeight(120)
        self._objetivo.setEnabled(False)
        self._objetivo.setPlainText(self.TEXTO_PADRAO)
        self._check_padrao.stateChanged.connect(self._alternar_objetivo)
        lay.addRow("Objetivo / Resumo", self._objetivo)

        self._disponibilidade = QLineEdit()
        self._disponibilidade.setPlaceholderText("Ex: Imediata para todos os períodos")
        lay.addRow("Disponibilidade", self._disponibilidade)

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        if d.get("objetivo"):
            self._check_padrao.setChecked(False)
            self._objetivo.setPlainText(d["objetivo"])
        if d.get("disponibilidade"):
            self._disponibilidade.setText(d["disponibilidade"])

    def _alternar_objetivo(self, estado) -> None:
        usar = estado == Qt.CheckState.Checked.value
        self._objetivo.setEnabled(not usar)
        if usar:
            self._objetivo.setPlainText(self.TEXTO_PADRAO)
        else:
            self._objetivo.clear()

    def dados(self) -> dict:
        return {
            "objetivo":        self._objetivo.toPlainText().strip(),
            "resumo":          self._objetivo.toPlainText().strip(),
            "disponibilidade": self._disponibilidade.text().strip(),
        }


# ══════════════════════════════════════════════════════════════════════════════
# Página 5 — Foto
# ══════════════════════════════════════════════════════════════════════════════

class PaginaFoto(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Foto")
        self.setSubTitle("Adicione uma foto para o currículo (opcional).")
        self._foto_path: str = ""

        lay = QVBoxLayout(self)

        self._lbl_foto = QLabel("Sem foto")
        self._lbl_foto.setFixedSize(120, 150)
        self._lbl_foto.setAlignment(Qt.AlignCenter)
        self._lbl_foto.setStyleSheet(
            "border: 2px dashed #666; background: #2a2a3e; color: #888;"
        )

        btn_foto = QPushButton("Escolher foto...")
        btn_foto.setFixedWidth(140)
        btn_foto.clicked.connect(self._escolher_foto)

        btn_rem = QPushButton("Remover foto")
        btn_rem.setFixedWidth(140)
        btn_rem.clicked.connect(self._remover_foto)

        lay.addStretch()
        lay.addWidget(self._lbl_foto, alignment=Qt.AlignHCenter)
        lay.addWidget(btn_foto, alignment=Qt.AlignHCenter)
        lay.addWidget(btn_rem, alignment=Qt.AlignHCenter)
        lay.addWidget(
            QLabel("Dica: use foto 3×4, fundo branco ou neutro."),
            alignment=Qt.AlignHCenter,
        )
        lay.addStretch()

    def _escolher_foto(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Escolher foto", "", "Imagens (*.png *.jpg *.jpeg)"
        )
        if path:
            self._foto_path = path
            pix = QPixmap(path).scaled(120, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._lbl_foto.setPixmap(pix)

    def _remover_foto(self) -> None:
        self._foto_path = ""
        self._lbl_foto.clear()
        self._lbl_foto.setText("Sem foto")

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        foto_str = d.get("foto_path", "") or d.get("foto", "")
        if not foto_str:
            return
        path = Path(foto_str)
        if path.exists():
            self._foto_path = str(path)
            pix = QPixmap(str(path)).scaled(
                120, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self._lbl_foto.setPixmap(pix)
        else:
            self._lbl_foto.setText("Foto anterior\nnão encontrada.\nSelecione novamente.")
            self._foto_path = ""

    def dados(self) -> dict:
        return {"foto_path": self._foto_path}


# ══════════════════════════════════════════════════════════════════════════════
# Página 6 — Avançado: Resumo + Habilidades + Atitudes
# ══════════════════════════════════════════════════════════════════════════════

class PaginaAvancado(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Resumo, Habilidades e Atitudes")
        self.setSubTitle("Campos complementares para currículos avançados.")

        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._resumo = QTextEdit(); self._resumo.setMinimumHeight(100)
        lay.addRow(
            "Resumo Profissional",
            _campo_com_ajuda(
                self._resumo,
                "Parágrafo de 3 a 5 linhas descrevendo sua trajetória, "
                "principais competências e objetivos profissionais.",
            ),
        )

        self._habilidades = QTextEdit(); self._habilidades.setMinimumHeight(80)
        lay.addRow(
            "Habilidades e Competências",
            _campo_com_ajuda(
                self._habilidades,
                "Liste suas principais habilidades técnicas e comportamentais. "
                "Ex: Liderança, Excel avançado, Atendimento ao cliente.",
            ),
        )

        self._atitudes = QTextEdit(); self._atitudes.setMinimumHeight(80)
        lay.addRow(
            "Atitudes / Características",
            _campo_com_ajuda(
                self._atitudes,
                "Descreva características de personalidade relevantes. "
                "Ex: Proativo, organizado, trabalho em equipe.",
            ),
        )

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        for attr, chave in [
            ("_resumo", "resumo_profissional"),
            ("_habilidades", "habilidades"),
            ("_atitudes", "atitudes"),
        ]:
            campo = getattr(self, attr)
            if not campo.toPlainText().strip() and d.get(chave):
                campo.setPlainText(d[chave])

    def dados(self) -> dict:
        return {
            "resumo_profissional": self._resumo.toPlainText().strip(),
            "habilidades":         self._habilidades.toPlainText().strip(),
            "atitudes":            self._atitudes.toPlainText().strip(),
        }


# ══════════════════════════════════════════════════════════════════════════════
# Página 7 — Outras Informações
# ══════════════════════════════════════════════════════════════════════════════

class PaginaOutrasInfo(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Outras Informações")
        self.setSubTitle("Informações adicionais relevantes.")

        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._outras = QTextEdit(); self._outras.setMinimumHeight(120)
        lay.addRow(
            "Outras Informações",
            _campo_com_ajuda(
                self._outras,
                "Informações adicionais relevantes: participação em projetos "
                "voluntários, publicações, prêmios, disponibilidade para viagens, etc.",
            ),
        )

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        if d.get("outras_informacoes") and not self._outras.toPlainText().strip():
            self._outras.setPlainText(d["outras_informacoes"])

    def dados(self) -> dict:
        return {"outras_informacoes": self._outras.toPlainText().strip()}


# ══════════════════════════════════════════════════════════════════════════════
# Página 8 — Áreas de Atuação (Lattes)
# ══════════════════════════════════════════════════════════════════════════════

class _BlocoArea(QGroupBox):
    def __init__(self, numero: int):
        super().__init__(f"Área {numero}")
        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._grande = QLineEdit()
        lay.addRow(
            "Grande Área",
            _campo_com_ajuda(
                self._grande,
                "Ex: Ciências Humanas, Ciências Exatas, Engenharias. "
                "Conforme tabela do CNPq.",
            ),
        )
        self._area = QLineEdit()
        lay.addRow(
            "Área",
            _campo_com_ajuda(
                self._area,
                "Subdivisão da grande área. Ex: Educação, Matemática, Engenharia Civil.",
            ),
        )
        self._subarea = QLineEdit()
        lay.addRow(
            "Subárea",
            _campo_com_ajuda(
                self._subarea,
                "Especialização dentro da área. Ex: Educação Especial, Álgebra, Estruturas.",
            ),
        )
        btn_rem = QPushButton("Remover")
        btn_rem.setMaximumWidth(100)
        btn_rem.clicked.connect(self.deleteLater)
        lay.addRow("", btn_rem)

    def set_dados(self, d: dict) -> None:
        self._grande.setText(d.get("grande_area", ""))
        self._area.setText(d.get("area", ""))
        self._subarea.setText(d.get("subarea", ""))

    def dados(self) -> dict:
        return {
            "grande_area": self._grande.text().strip(),
            "area":        self._area.text().strip(),
            "subarea":     self._subarea.text().strip(),
        }


class PaginaAreasAtuacao(QWizardPage):
    _MAX = 5

    def __init__(self):
        super().__init__()
        self.setTitle("Áreas de Atuação")
        self.setSubTitle("Informe suas áreas de atuação conforme o CNPq (máx. 5).")
        self._contador = 0

        root = QVBoxLayout(self)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumHeight(280)
        self._container = QWidget()
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.addStretch()
        scroll.setWidget(self._container)
        root.addWidget(scroll)

        self._btn_add = QPushButton("+ Adicionar área")
        self._btn_add.clicked.connect(self._adicionar)
        root.addWidget(self._btn_add)
        self._adicionar()

    def _adicionar(self) -> "_BlocoArea | None":
        if self._contador >= self._MAX:
            return None
        self._contador += 1
        bloco = _BlocoArea(self._contador)
        self._lay.insertWidget(self._lay.count() - 1, bloco)
        if self._contador >= self._MAX:
            self._btn_add.setEnabled(False)
        return bloco

    def _limpar_blocos(self) -> None:
        indices = [
            i for i in range(self._lay.count())
            if isinstance(self._lay.itemAt(i).widget(), _BlocoArea)
        ]
        for i in reversed(indices):
            w = self._lay.takeAt(i).widget()
            if w:
                w.deleteLater()
        self._contador = 0
        self._btn_add.setEnabled(True)

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        areas = d.get("areas_atuacao", [])
        if not areas:
            return
        self._limpar_blocos()
        for a in areas[:self._MAX]:
            bloco = self._adicionar()
            if bloco:
                bloco.set_dados(a)

    def dados(self) -> list[dict]:
        result = []
        for i in range(self._lay.count()):
            item = self._lay.itemAt(i)
            if item and isinstance(item.widget(), _BlocoArea):
                d = item.widget().dados()
                if any(d.values()):
                    result.append(d)
        return result


# ══════════════════════════════════════════════════════════════════════════════
# Página 9 — Artigos Publicados (Lattes)
# ══════════════════════════════════════════════════════════════════════════════

class _BlocoArtigo(QGroupBox):
    def __init__(self, numero: int):
        super().__init__(f"Artigo {numero}")
        lay = QFormLayout(self)
        lay.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self._titulo = QLineEdit()
        lay.addRow(
            "Título",
            _campo_com_ajuda(self._titulo, "Título completo conforme publicado."),
        )
        self._autores = QLineEdit()
        lay.addRow(
            "Autores",
            _campo_com_ajuda(
                self._autores,
                "Todos os autores na ordem de publicação. "
                "Ex: SILVA, J. A.; COSTA, M. B.",
            ),
        )
        self._periodico = QLineEdit()
        lay.addRow(
            "Periódico / Evento",
            _campo_com_ajuda(
                self._periodico,
                "Nome da revista, conferência ou evento onde foi publicado.",
            ),
        )
        self._ano = QSpinBox()
        self._ano.setRange(1950, QDate.currentDate().year())
        self._ano.setValue(QDate.currentDate().year())
        lay.addRow("Ano", self._ano)

        btn_rem = QPushButton("Remover")
        btn_rem.setMaximumWidth(100)
        btn_rem.clicked.connect(self.deleteLater)
        lay.addRow("", btn_rem)

    def set_dados(self, d: dict) -> None:
        self._titulo.setText(d.get("titulo", ""))
        self._autores.setText(d.get("autores", ""))
        self._periodico.setText(d.get("periodico", ""))
        ano = d.get("ano", 0)
        if isinstance(ano, int) and ano > 0:
            self._ano.setValue(ano)

    def dados(self) -> dict:
        return {
            "titulo":    self._titulo.text().strip(),
            "autores":   self._autores.text().strip(),
            "periodico": self._periodico.text().strip(),
            "ano":       self._ano.value(),
        }


class PaginaArtigos(QWizardPage):
    _MAX = 10

    def __init__(self):
        super().__init__()
        self.setTitle("Artigos Publicados")
        self.setSubTitle("Informe seus artigos publicados (máx. 10).")
        self._contador = 0

        root = QVBoxLayout(self)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumHeight(280)
        self._container = QWidget()
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.addStretch()
        scroll.setWidget(self._container)
        root.addWidget(scroll)

        self._btn_add = QPushButton("+ Adicionar artigo")
        self._btn_add.clicked.connect(self._adicionar)
        root.addWidget(self._btn_add)

    def _adicionar(self) -> "_BlocoArtigo | None":
        if self._contador >= self._MAX:
            return None
        self._contador += 1
        bloco = _BlocoArtigo(self._contador)
        self._lay.insertWidget(self._lay.count() - 1, bloco)
        if self._contador >= self._MAX:
            self._btn_add.setEnabled(False)
        return bloco

    def _limpar_blocos(self) -> None:
        indices = [
            i for i in range(self._lay.count())
            if isinstance(self._lay.itemAt(i).widget(), _BlocoArtigo)
        ]
        for i in reversed(indices):
            w = self._lay.takeAt(i).widget()
            if w:
                w.deleteLater()
        self._contador = 0
        self._btn_add.setEnabled(True)

    def initializePage(self) -> None:
        wiz = self.wizard()
        d = wiz._dados_iniciais if wiz is not None else {}
        artigos = d.get("artigos", [])
        if not artigos:
            return
        self._limpar_blocos()
        for art in artigos[:self._MAX]:
            bloco = self._adicionar()
            if bloco:
                bloco.set_dados(art)

    def dados(self) -> list[dict]:
        result = []
        for i in range(self._lay.count()):
            item = self._lay.itemAt(i)
            if item and isinstance(item.widget(), _BlocoArtigo):
                d = item.widget().dados()
                if any(str(v) for v in d.values() if v != QDate.currentDate().year()):
                    result.append(d)
        return result


# ══════════════════════════════════════════════════════════════════════════════
# Wizard principal — páginas condicionais por tipo
# ══════════════════════════════════════════════════════════════════════════════

class WizardCurriculo(QWizard):
    PG_DADOS        = 0
    PG_ESCOLARIDADE = 1
    PG_IDIOMAS      = 2
    PG_EXPERIENCIA  = 3
    PG_OBJETIVO     = 4
    PG_FOTO         = 5
    PG_AVANCADO     = 6
    PG_OUTRAS_INFO  = 7
    PG_AREAS        = 8
    PG_ARTIGOS      = 9

    def __init__(
        self,
        tipo_template: str,
        template_id: str = "curriculo_basico_1",
        dados_iniciais: dict | None = None,
        doc_id: int | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._tipo          = tipo_template
        self._template_id   = template_id
        self._dados_iniciais: dict = dados_iniciais or {}
        self._doc_id        = doc_id

        self.setWindowTitle("Gerar Currículo — Atalaia")
        self.setMinimumSize(800, 580)
        self.setWizardStyle(QWizard.ModernStyle)
        self.setButtonText(QWizard.FinishButton, "Gerar Currículo")

        self._registrar_paginas()
        self.accepted.connect(self._gerar)

    def _paginas_ativas(self) -> list[int]:
        base = [
            self.PG_DADOS, self.PG_ESCOLARIDADE, self.PG_IDIOMAS,
            self.PG_EXPERIENCIA, self.PG_OBJETIVO,
        ]
        if self._tipo in ("basico_foto", "avancado", "lattes"):
            base.append(self.PG_FOTO)
        if self._tipo in ("avancado", "lattes"):
            base += [self.PG_AVANCADO, self.PG_OUTRAS_INFO]
        if self._tipo == "lattes":
            base += [self.PG_AREAS, self.PG_ARTIGOS]
        return base

    def _registrar_paginas(self) -> None:
        mapa = {
            self.PG_DADOS:        PaginaDadosPessoais,
            self.PG_ESCOLARIDADE: PaginaEscolaridade,
            self.PG_IDIOMAS:      PaginaIdiomas,
            self.PG_EXPERIENCIA:  PaginaExperiencias,
            self.PG_OBJETIVO:     PaginaObjetivo,
            self.PG_FOTO:         PaginaFoto,
            self.PG_AVANCADO:     PaginaAvancado,
            self.PG_OUTRAS_INFO:  PaginaOutrasInfo,
            self.PG_AREAS:        PaginaAreasAtuacao,
            self.PG_ARTIGOS:      PaginaArtigos,
        }
        for pg_id in self._paginas_ativas():
            self.setPage(pg_id, mapa[pg_id]())

    def nextId(self) -> int:
        atual  = self.currentId()
        ativas = self._paginas_ativas()
        try:
            idx = ativas.index(atual)
            return ativas[idx + 1] if idx + 1 < len(ativas) else -1
        except ValueError:
            return -1

    def coletar_dados(self) -> dict:
        ativas = self._paginas_ativas()
        dados: dict = {}

        def _pg(pg_id):
            return self.page(pg_id) if pg_id in ativas else None

        # Dados pessoais
        if p := _pg(self.PG_DADOS):
            dados.update(p.dados())

        # Escolaridade
        if p := _pg(self.PG_ESCOLARIDADE):
            dados.update(p.dados())

        # Idiomas
        if p := _pg(self.PG_IDIOMAS):
            dados["idiomas"] = p.dados()

        # Experiências
        if p := _pg(self.PG_EXPERIENCIA):
            experiencias = p.dados()
            dados["experiencias"] = experiencias
            # Aliases planos para templates antigos
            for i, exp in enumerate(experiencias[:3], 1):
                dados[f"empresa_{i}"]         = exp.get("empresa", "")
                dados[f"cargo_{i}"]           = exp.get("cargo", "")
                dados[f"periodo_{i}"]         = exp.get("periodo", "")
                dados[f"periodo_emprego_{i}"] = exp.get("periodo", "")
                dados[f"descricao_{i}"]       = exp.get("descricao", "")
                dados[f"cidade_empresa_{i}"]  = exp.get("cidade_empresa", "")
            for i in range(len(experiencias) + 1, 4):
                for ch in ("empresa", "cargo", "periodo", "periodo_emprego",
                           "descricao", "cidade_empresa"):
                    dados[f"{ch}_{i}"] = ""
            dados["experiencias_bloco"] = "\n\n".join(
                f"{e['cargo']} — {e['empresa']} ({e['periodo']})\n{e['descricao']}"
                for e in experiencias
            )

        # Objetivo
        if p := _pg(self.PG_OBJETIVO):
            dados.update(p.dados())

        # Foto
        if p := _pg(self.PG_FOTO):
            dados.update(p.dados())
        else:
            dados.setdefault("foto_path", "")

        # Avançado
        if p := _pg(self.PG_AVANCADO):
            dados.update(p.dados())

        # Outras informações
        if p := _pg(self.PG_OUTRAS_INFO):
            dados.update(p.dados())

        # Áreas de atuação (lattes)
        if p := _pg(self.PG_AREAS):
            areas = p.dados()
            dados["areas_atuacao"] = areas
            dados["areas_atuacao_bloco"] = "\n".join(
                f"{a['grande_area']} > {a['area']} > {a['subarea']}"
                for a in areas
            )

        # Artigos (lattes)
        if p := _pg(self.PG_ARTIGOS):
            artigos = p.dados()
            dados["artigos"] = artigos
            dados["artigos_bloco"] = "\n".join(
                f"{art['titulo']} — {art['autores']} ({art['periodico']}, {art['ano']})"
                for art in artigos
            )

        # Defaults para variáveis ausentes (compatibilidade)
        dados.setdefault("resumo_profissional", dados.get("resumo", ""))
        dados.setdefault("habilidades", "")
        dados.setdefault("atitudes", "")
        dados.setdefault("outras_informacoes", "")
        dados.setdefault("info_adicionais", "")
        dados.setdefault("formacoes", [])
        dados.setdefault("experiencias", [])

        # Mapear foto_path → foto para o template (utils.py converte para InlineImage)
        dados["foto"] = dados.get("foto_path", "")

        return dados

    def _gerar(self) -> None:
        from atalaia.config_local import get_pasta_docs
        from atalaia.utils.diretorios import pasta_para_tipo

        pasta_raiz = get_pasta_docs()
        if pasta_raiz is None:
            QMessageBox.warning(
                self, "Pasta não configurada",
                "Configure a pasta de documentos em Configurações → Interface "
                "antes de gerar documentos.",
            )
            return

        sub = pasta_para_tipo("curriculo")
        caminho_destino = pasta_raiz / sub
        if not caminho_destino.exists():
            QMessageBox.warning(
                self, "Subdiretório não encontrado",
                f"A pasta '{sub}' não existe em:\n{pasta_raiz}\n\n"
                "Use Configurações → Interface → Verificar / Criar Estrutura.",
            )
            return

        dados    = self.coletar_dados()
        template = f"{self._template_id}.docx"
        try:
            if self._doc_id is not None:
                resultado = service.atualizar_curriculo(
                    self._doc_id, dados, template, caminho_destino
                )
                msg_sufixo = (
                    "\n\nO PDF anterior foi removido do registro. "
                    "Use 'Regerar PDF' para gerar o novo PDF."
                )
            else:
                resultado = service.gerar_curriculo(dados, template, caminho_destino)
                msg_sufixo = ""
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar currículo", str(e))
            return

        msg = f"Currículo gerado!\n\nArquivo: {resultado['docx']}"
        if not resultado.get("pdf"):
            msg += "\n\n(Conversão PDF não disponível — Word não encontrado)"
        msg += msg_sufixo

        resp = QMessageBox.information(
            self, "Sucesso", msg + "\n\nDeseja abrir o arquivo?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if resp == QMessageBox.Yes:
            path = resultado.get("pdf") or resultado["docx"]
            try:
                abrir_arquivo(path)
            except Exception:
                pass


# Alias de compatibilidade para testes antigos
DialogoWizardCurriculo = WizardCurriculo
