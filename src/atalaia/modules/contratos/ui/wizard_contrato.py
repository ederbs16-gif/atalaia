from __future__ import annotations

import json
from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QWizard,
    QWizardPage,
)

from atalaia.utils.extenso import valor_por_extenso
from atalaia.ui.widget_parte import WidgetParte
from atalaia.ui.widgets_numericos import SpinBoxSemScroll, DoubleSpinBoxSemScroll

# ---------------------------------------------------------------------------
# Mapeamentos de tipo → labels de partes
# ---------------------------------------------------------------------------

_PAPEL_LABELS: dict[str, tuple[str, str]] = {
    "locacao_residencial": ("Locador", "Locatário"),
    "locacao_comercial":   ("Locador", "Locatário"),
    "venda_imovel":        ("Vendedor", "Comprador"),
    "venda_veiculo":       ("Vendedor", "Comprador"),
    "cessao_direitos":     ("Cedente", "Cessionário"),
    "permuta":             ("Permutante 1", "Permutante 2"),
    "prestacao_servico":   ("Contratante", "Contratado"),
}

_PAPEL_KEYS: dict[str, tuple[str, str]] = {
    "locacao_residencial": ("locador", "locatario"),
    "locacao_comercial":   ("locador", "locatario"),
    "venda_imovel":        ("vendedor", "comprador"),
    "venda_veiculo":       ("vendedor", "comprador"),
    "cessao_direitos":     ("cedente", "cessionario"),
    "permuta":             ("permutante_1", "permutante_2"),
    "prestacao_servico":   ("contratante", "contratado"),
}

_TIPOS_DISPLAY = {
    "locacao_residencial": "Locação Residencial",
    "locacao_comercial":   "Locação Comercial",
    "venda_imovel":        "Venda de Imóvel",
    "venda_veiculo":       "Venda de Veículo",
    "cessao_direitos":     "Cessão de Direitos",
    "permuta":             "Permuta",
    "prestacao_servico":   "Prestação de Serviço",
}

# IDs de página
_PG_GERAL = 0
_PG_PARTE_A = 1
_PG_PARTE_B = 2
_PG_FIADOR = 3
_PG_IMOVEL = 4
_PG_VEICULO = 5
_PG_NEGOCIO = 6
_PG_VISTORIA = 7
_PG_BEM1 = 8
_PG_BEM2 = 9
_PG_TESTEMUNHAS = 10
_PG_CLAUSULAS = 11


# ===========================================================================
# Diálogo de seleção de tipo
# ===========================================================================

class DialogoSelecionarTipoContrato(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Novo Contrato — Selecionar Tipo")
        self.setMinimumWidth(400)
        self.tipo_selecionado: str = ""
        self.subtipo_selecionado: str | None = None
        self._radios: list[tuple[QRadioButton, str, str | None]] = []
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Selecione o tipo de contrato:"))

        self._grupo = QButtonGroup(self)

        def _add(label: str, tipo: str, subtipo: str | None = None, indent: int = 0):
            rb = QRadioButton(label)
            row = QHBoxLayout()
            row.setContentsMargins(indent * 20, 0, 0, 0)
            row.addWidget(rb)
            lay.addLayout(row)
            self._grupo.addButton(rb)
            self._radios.append((rb, tipo, subtipo))
            return rb

        _add("Locação Residencial", "locacao_residencial")
        _add("Locação Comercial", "locacao_comercial")

        _add("Venda de Imóvel", "venda_imovel")
        _add("Residencial (casa/apartamento)", "venda_imovel", "residencial", indent=1)
        _add("Comercial", "venda_imovel", "comercial", indent=1)
        _add("Terreno", "venda_imovel", "terreno", indent=1)
        _add("Área de posse", "venda_imovel", "area_posse", indent=1)

        _add("Venda de Veículo", "venda_veiculo")

        rb_cessao = _add("Cessão de Direitos (Em breve)", "cessao_direitos")
        rb_cessao.setEnabled(False)
        rb_cessao.setStyleSheet("color: #888;")
        rb_imov = _add("Imóvel", "cessao_direitos", "imovel", indent=1)
        rb_imov.setEnabled(False); rb_imov.setStyleSheet("color: #888;")
        rb_veic = _add("Veículo", "cessao_direitos", "veiculo", indent=1)
        rb_veic.setEnabled(False); rb_veic.setStyleSheet("color: #888;")
        rb_out = _add("Outro bem ou direito", "cessao_direitos", "outro", indent=1)
        rb_out.setEnabled(False); rb_out.setStyleSheet("color: #888;")

        _add("Permuta", "permuta")

        _add("Prestação de Serviço", "prestacao_servico")
        _add("Obra / Construção civil", "prestacao_servico", "obra", indent=1)
        _add("Manutenção / Reparo / Técnico", "prestacao_servico", "manutencao", indent=1)
        _add("Limpeza / Conservação", "prestacao_servico", "limpeza", indent=1)
        _add("Consultoria / Assessoria", "prestacao_servico", "consultoria", indent=1)
        _add("Outro", "prestacao_servico", "outro", indent=1)

        # Selecionar subtipo seleciona tipo pai automaticamente
        for rb, tipo, subtipo in self._radios:
            if subtipo:
                rb.toggled.connect(lambda checked, t=tipo: self._selecionar_tipo_pai(t) if checked else None)

        self._radios[0][0].setChecked(True)

        btns = QDialogButtonBox(QDialogButtonBox.Cancel)
        btn_continuar = QPushButton("Continuar →")
        btn_continuar.setDefault(True)
        btn_continuar.clicked.connect(self._continuar)
        btns.addButton(btn_continuar, QDialogButtonBox.AcceptRole)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _selecionar_tipo_pai(self, tipo: str) -> None:
        # Marca visualmente o tipo pai (sem alterar o grupo de botões)
        pass

    def _continuar(self) -> None:
        for rb, tipo, subtipo in self._radios:
            if rb.isChecked():
                self.tipo_selecionado = tipo
                self.subtipo_selecionado = subtipo
                self.accept()
                return




# ===========================================================================
# Bloco de pessoa — wrapper sobre WidgetParte
# ===========================================================================

class _BlocoPessoa(WidgetParte):
    """Alias de WidgetParte usado nas páginas de partes do wizard.

    Quando `ordem > 1` (cônjuge/sócio), exibe checkbox "Mesmo endereço da
    pessoa anterior" que oculta o WidgetEndereco interno e copia o endereço
    de `pessoa_anterior` em `dados()`.
    """

    def __init__(self, papel: str, ordem: int, removivel: bool = False,
                 endereco_opcional: bool = False, pessoa_anterior: "_BlocoPessoa | None" = None,
                 parent=None):
        super().__init__(papel=papel, ordem=ordem, removivel=removivel,
                         endereco_opcional=endereco_opcional, parent=parent)
        self._pessoa_anterior = pessoa_anterior
        self._chk_mesmo_end: QCheckBox | None = None
        if ordem > 1 and pessoa_anterior is not None:
            self._chk_mesmo_end = QCheckBox("Mesmo endereço da pessoa anterior")
            self._chk_mesmo_end.stateChanged.connect(self._toggle_mesmo_endereco)
            self.layout().insertWidget(self.layout().count() - 1, self._chk_mesmo_end)

    def _toggle_mesmo_endereco(self, estado: int) -> None:
        mesmo = estado == Qt.CheckState.Checked.value
        self.wgt_endereco.setVisible(not mesmo)

    def dados(self) -> dict:  # type: ignore[override]
        d = super().dados()
        # Compatibilidade: wizard usa 'numero_end' em vez de 'numero'
        d["numero_end"] = d.pop("numero", "")
        if self._chk_mesmo_end is not None and self._chk_mesmo_end.isChecked() and self._pessoa_anterior is not None:
            d.update(self._pessoa_anterior.dados_endereco())
        return d

    def validar(self) -> list[str]:  # type: ignore[override]
        if self._chk_mesmo_end is not None and self._chk_mesmo_end.isChecked():
            # Endereço será copiado da pessoa anterior — não validar o WidgetEndereco interno
            return self._validar_identidade()
        return super().validar()


# ===========================================================================
# Página 0 — Dados gerais
# ===========================================================================

class PaginaDadosGerais(QWizardPage):
    def __init__(self, tipo: str, parent=None):
        super().__init__(parent)
        self._tipo = tipo
        self.setTitle("Dados Gerais")
        self._build()

    def initializePage(self) -> None:
        try:
            from atalaia.modules.contratos.service import proximo_numero_contrato
            numero = proximo_numero_contrato(date.today().year)
            self.ed_numero.setText(numero)
        except Exception:
            pass

    def _build(self) -> None:
        lay = QFormLayout(self)
        tipo_label = _TIPOS_DISPLAY.get(self._tipo, self._tipo)
        lay.addRow(QLabel(f"<b>Tipo:</b> {tipo_label}"))

        self.ed_numero = QLineEdit()
        self.ed_numero.setPlaceholderText("Preenchido automaticamente")
        lay.addRow("Número do contrato:", self.ed_numero)

        self.dt_data = QDateEdit(QDate.currentDate())
        self.dt_data.setCalendarPopup(True)
        self.dt_data.setDisplayFormat("dd/MM/yyyy")
        lay.addRow("Data do contrato:", self.dt_data)

    def nextId(self) -> int:
        return _PG_PARTE_A

    def dados(self) -> dict:
        dt = self.dt_data.date()
        return {
            "numero_manual": self.ed_numero.text().strip(),
            "data_contrato": date(dt.year(), dt.month(), dt.day()),
        }

    def preencher(self, numero: str = "", data=None) -> None:
        self.ed_numero.setText(numero or "")
        if data:
            from PySide6.QtCore import QDate as _QDate
            if hasattr(data, "year"):
                self.dt_data.setDate(_QDate(data.year, data.month, data.day))


# ===========================================================================
# Página 1 e 2 — Partes
# ===========================================================================

class PaginaPartes(QWizardPage):
    def __init__(self, lado: str, tipo: str, parent=None):
        super().__init__(parent)
        self._lado = lado  # "a" ou "b"
        self._tipo = tipo
        self._blocos: list[_BlocoPessoa] = []
        self._papel_key = ""
        self._papel_label = ""
        self._build()

    def _resolve_papel(self) -> tuple[str, str]:
        keys = _PAPEL_KEYS.get(self._tipo, ("parte_a", "parte_b"))
        labels = _PAPEL_LABELS.get(self._tipo, ("Parte A", "Parte B"))
        if self._lado == "a":
            return keys[0], labels[0]
        return keys[1], labels[1]

    def _build(self) -> None:
        self._papel_key, self._papel_label = self._resolve_papel()
        self.setTitle(f"Partes — {self._papel_label}")

        lay = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._container = QWidget()
        self._container_lay = QVBoxLayout(self._container)
        self._container_lay.setSpacing(8)
        scroll.setWidget(self._container)
        lay.addWidget(scroll)

        btn_add = QPushButton(f"+ Adicionar {self._papel_label.lower()} (cônjuge/sócio)")
        btn_add.clicked.connect(self._adicionar_pessoa)
        lay.addWidget(btn_add)

        self._adicionar_bloco(removivel=False)

    def _end_opcional(self) -> bool:
        # Locatário em locação residencial não precisa preencher endereço
        # (morarão no próprio imóvel locado)
        return (self._lado == "b" and
                self._tipo in ("locacao_residencial", "locacao_comercial"))

    def _adicionar_bloco(self, removivel: bool = True) -> None:
        if len(self._blocos) >= 4:
            return
        ordem = len(self._blocos) + 1
        anterior = self._blocos[-1] if self._blocos else None
        bloco = _BlocoPessoa(self._papel_key, ordem, removivel=removivel,
                             endereco_opcional=self._end_opcional(),
                             pessoa_anterior=anterior)
        self._blocos.append(bloco)
        self._container_lay.addWidget(bloco)

    def _adicionar_pessoa(self) -> None:
        self._adicionar_bloco(removivel=True)

    def validatePage(self) -> bool:
        blocos_vivos = [b for b in self._blocos if b.parent() is not None]
        if not blocos_vivos:
            QMessageBox.warning(self, "Campo obrigatório",
                                f"Adicione ao menos uma pessoa no papel de {self._papel_label}.")
            return False
        erros: list[str] = []
        for b in blocos_vivos:
            erros.extend(b.validar())
        if erros:
            QMessageBox.warning(self, "Dados incompletos", "\n".join(erros))
            return False
        return True

    def nextId(self) -> int:
        tipo = self.wizard().tipo
        subtipo = self.wizard().subtipo

        if self._lado == "a":
            return _PG_PARTE_B

        # Após parte B
        if tipo in ("locacao_residencial", "locacao_comercial"):
            return _PG_FIADOR
        if tipo == "venda_imovel":
            return _PG_IMOVEL
        if tipo == "venda_veiculo":
            return _PG_VEICULO
        if tipo == "cessao_direitos":
            if subtipo == "imovel":
                return _PG_IMOVEL
            if subtipo == "veiculo":
                return _PG_VEICULO
            return _PG_NEGOCIO
        if tipo == "permuta":
            return _PG_BEM1
        return _PG_NEGOCIO

    def dados(self) -> list[dict]:
        blocos_vivos = [b for b in self._blocos if b.parent() is not None]
        return [b.dados() for b in blocos_vivos if b.ed_nome.text().strip()]

    def preencher(self, partes: list) -> None:
        """Distribui lista de objetos/dicts de partes nos blocos."""
        for i, parte in enumerate(partes):
            if i >= len(self._blocos):
                self._adicionar_bloco(removivel=True)
            bloco = self._blocos[i]
            d = parte if isinstance(parte, dict) else {
                "nome": getattr(parte, "nome", ""),
                "tipo_pessoa": getattr(parte, "tipo_pessoa", "fisica"),
                "nacionalidade": getattr(parte, "nacionalidade", ""),
                "estado_civil": getattr(parte, "estado_civil", ""),
                "profissao": getattr(parte, "profissao", ""),
                "rg": getattr(parte, "rg", ""),
                "orgao_emissor_rg": getattr(parte, "orgao_emissor_rg", ""),
                "cpf": getattr(parte, "cpf", ""),
                "endereco": getattr(parte, "endereco", ""),
                "numero_end": getattr(parte, "numero_end", ""),
                "bairro": getattr(parte, "bairro", ""),
                "cidade": getattr(parte, "cidade", ""),
                "uf": getattr(parte, "uf", ""),
                "cep": getattr(parte, "cep", ""),
                "cliente_id": getattr(parte, "cliente_id", None),
            }
            bloco.preencher(d)


# ===========================================================================
# Página 3 — Fiador
# ===========================================================================

class PaginaFiador(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Fiador")
        self._blocos: list[_BlocoPessoa] = []
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)

        # Checkbox separado do container de dados
        self.chk_incluir = QCheckBox("Incluir fiador neste contrato")
        self.chk_incluir.stateChanged.connect(self._on_toggle)
        lay.addWidget(self.chk_incluir)

        # Container de dados — oculto por padrão
        self._container = QWidget()
        container_lay = QVBoxLayout(self._container)
        container_lay.setContentsMargins(0, 4, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._area_widget = QWidget()
        self._area_lay = QVBoxLayout(self._area_widget)
        self._area_lay.setSpacing(8)
        scroll.setWidget(self._area_widget)
        container_lay.addWidget(scroll)

        self._btn_add = QPushButton("+ Adicionar fiador")
        self._btn_add.clicked.connect(self._add_fiador)
        container_lay.addWidget(self._btn_add)

        self._container.setVisible(False)
        lay.addWidget(self._container)
        lay.addStretch()

        self._add_bloco(removivel=False)

    def _on_toggle(self, estado: int) -> None:
        visivel = estado == Qt.CheckState.Checked.value
        self._container.setVisible(visivel)

    def _add_bloco(self, removivel: bool = True) -> None:
        ordem = len(self._blocos) + 1
        anterior = self._blocos[-1] if self._blocos else None
        bloco = _BlocoPessoa("fiador", ordem, removivel=removivel, pessoa_anterior=anterior)
        self._blocos.append(bloco)
        self._area_lay.addWidget(bloco)

    def _add_fiador(self) -> None:
        self._add_bloco(removivel=True)

    def tem_fiador(self) -> bool:
        return self.chk_incluir.isChecked()

    def nextId(self) -> int:
        return _PG_IMOVEL

    def dados(self) -> list[dict]:
        if not self.chk_incluir.isChecked():
            return []
        return [b.dados() for b in self._blocos
                if b.parent() is not None and b.ed_nome.text().strip()]

    def preencher(self, partes: list) -> None:
        if not partes:
            return
        self.chk_incluir.setChecked(True)
        for i, parte in enumerate(partes):
            if i >= len(self._blocos):
                self._add_bloco(removivel=True)
            d = parte if isinstance(parte, dict) else {
                "nome": getattr(parte, "nome", ""),
                "cpf": getattr(parte, "cpf", ""),
                "rg": getattr(parte, "rg", ""),
                "orgao_emissor_rg": getattr(parte, "orgao_emissor_rg", ""),
                "endereco": getattr(parte, "endereco", ""),
                "numero_end": getattr(parte, "numero_end", ""),
                "bairro": getattr(parte, "bairro", ""),
                "cidade": getattr(parte, "cidade", ""),
                "uf": getattr(parte, "uf", ""),
                "cep": getattr(parte, "cep", ""),
            }
            self._blocos[i].preencher(d)


# ===========================================================================
# Página 4 — Dados do imóvel
# ===========================================================================

class PaginaDadosImovel(QWizardPage):
    def __init__(self, tipo: str, subtipo: str | None, parent=None):
        super().__init__(parent)
        self._tipo = tipo
        self._subtipo = subtipo
        self.setTitle("Dados do Imóvel")
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        form = QFormLayout(container)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        scroll.setWidget(container)
        lay.addWidget(scroll)

        # Endereço do imóvel com busca de CEP
        from atalaia.ui.widget_endereco import WidgetEndereco as _WE
        self._endereco_imovel = _WE(endereco_opcional=False)
        form.addRow(self._endereco_imovel)

        # Tipo do imóvel (locação)
        eh_locacao = self._tipo in ("locacao_residencial", "locacao_comercial")
        eh_venda = self._tipo == "venda_imovel" or (self._tipo == "cessao_direitos" and self._subtipo == "imovel")

        if eh_locacao or eh_venda:
            self.combo_tipo_imovel = QComboBox()
            self.combo_tipo_imovel.addItems(["Casa", "Apartamento", "Sala Comercial", "Galpão", "Terreno", "Outro"])
            form.addRow("Tipo do imóvel:", self.combo_tipo_imovel)

        if eh_locacao or (eh_venda and self._subtipo not in ("terreno", "area_posse")):
            grp = QGroupBox("Descrição dos cômodos")
            g_lay = QFormLayout(grp)
            self.spin_quartos = SpinBoxSemScroll(); self.spin_quartos.setRange(0, 20)
            self.spin_sala = SpinBoxSemScroll(); self.spin_sala.setRange(0, 10)
            self.chk_cozinha = QCheckBox("Cozinha"); self.chk_cozinha.setChecked(True)
            self.spin_banheiros = SpinBoxSemScroll(); self.spin_banheiros.setRange(0, 10)
            self.chk_area_servico = QCheckBox("Área de serviço")
            self.chk_area_gourmet = QCheckBox("Área Gourmet")
            self.chk_garagem = QCheckBox("Garagem")
            self.chk_quintal = QCheckBox("Quintal")
            self.ed_comodos_desc = QLineEdit()
            g_lay.addRow("Quartos:", self.spin_quartos)
            g_lay.addRow("Sala(s):", self.spin_sala)
            g_lay.addRow("", self.chk_cozinha)
            g_lay.addRow("Banheiros:", self.spin_banheiros)
            g_lay.addRow("", self.chk_area_servico)
            g_lay.addRow("", self.chk_area_gourmet)
            g_lay.addRow("", self.chk_garagem)
            g_lay.addRow("", self.chk_quintal)
            g_lay.addRow("Descrição adicional:", self.ed_comodos_desc)
            form.addRow(grp)

        # Matrícula (venda não-posse)
        if eh_venda and self._subtipo != "area_posse":
            self.chk_matricula = QCheckBox("Com matrícula registrada")
            self.chk_matricula.toggled.connect(self._on_matricula_toggle)
            form.addRow(self.chk_matricula)

            self._grp_matricula = QGroupBox("Dados da matrícula")
            gm = QFormLayout(self._grp_matricula)
            self.ed_matricula = QLineEdit()
            self.ed_cartorio = QLineEdit()
            self.ed_inscricao_mun = QLineEdit()
            gm.addRow("Matrícula nº:", self.ed_matricula)
            gm.addRow("Cartório:", self.ed_cartorio)
            gm.addRow("Inscrição municipal:", self.ed_inscricao_mun)
            self._grp_matricula.setVisible(False)
            form.addRow(self._grp_matricula)

        # Medidas
        if eh_venda:
            sub = self._subtipo
            if sub in ("residencial", "comercial", None):
                self.spin_area_construida = DoubleSpinBoxSemScroll()
                self.spin_area_construida.setRange(0, 99999); self.spin_area_construida.setSuffix(" m²")
                self.spin_area_terreno = DoubleSpinBoxSemScroll()
                self.spin_area_terreno.setRange(0, 99999); self.spin_area_terreno.setSuffix(" m²")
                form.addRow("Área construída:", self.spin_area_construida)
                form.addRow("Área do terreno:", self.spin_area_terreno)

            elif sub in ("terreno", "area_posse"):
                for attr, lbl in [("spin_frente", "Frente (m)"), ("spin_lat_dir", "Lat. direita (m)"),
                                   ("spin_lat_esq", "Lat. esquerda (m)"), ("spin_fundo", "Fundo (m)"),
                                   ("spin_area_total", "Área total (m²)")]:
                    sp = DoubleSpinBoxSemScroll(); sp.setRange(0, 99999)
                    setattr(self, attr, sp)
                    form.addRow(lbl + ":", sp)

            if sub == "area_posse":
                self.ed_quadra = QLineEdit()
                self.ed_lote = QLineEdit()
                self.spin_posse_desde = SpinBoxSemScroll()
                self.spin_posse_desde.setRange(1900, date.today().year)
                self.spin_posse_desde.setValue(2000)
                form.addRow("Quadra:", self.ed_quadra)
                form.addRow("Lote:", self.ed_lote)
                form.addRow("Possuidor desde o ano:", self.spin_posse_desde)

            if sub not in ("terreno", "area_posse"):
                self.ed_debitos = QTextEdit()
                self.ed_debitos.setMaximumHeight(80)
                self.ed_debitos.setPlaceholderText("Débitos/ônus existentes (opcional)")
                form.addRow("Débitos/ônus:", self.ed_debitos)

    def _on_matricula_toggle(self, checked: bool) -> None:
        if hasattr(self, "_grp_matricula"):
            self._grp_matricula.setVisible(checked)

    def nextId(self) -> int:
        return _PG_NEGOCIO

    def preencher(self, dados: dict) -> None:
        """Restaura PaginaDadosImovel a partir do dict salvo em dados_objeto.

        Diagnóstico: este método só restaurava endereço, tipo de imóvel e
        matrícula — cômodos, áreas (venda) e dados de posse/terreno eram
        descartados silenciosamente ao editar, mesmo já sendo salvos por
        dados() (são campos planos, não um subdict "comodos").
        """
        self._endereco_imovel.preencher(dados)
        if hasattr(self, "combo_tipo_imovel") and dados.get("tipo_imovel"):
            idx = self.combo_tipo_imovel.findText(dados["tipo_imovel"])
            if idx >= 0:
                self.combo_tipo_imovel.setCurrentIndex(idx)
        if hasattr(self, "spin_quartos"):
            self.spin_quartos.setValue(dados.get("quartos", 0))
            self.spin_sala.setValue(dados.get("salas", 0))
            self.chk_cozinha.setChecked(dados.get("cozinha", True))
            self.spin_banheiros.setValue(dados.get("banheiros", 0))
            self.chk_area_servico.setChecked(dados.get("area_servico", False))
            self.chk_area_gourmet.setChecked(dados.get("area_gourmet", False))
            self.chk_garagem.setChecked(dados.get("garagem", False))
            self.chk_quintal.setChecked(dados.get("quintal", False))
            self.ed_comodos_desc.setText(dados.get("comodos_desc", ""))
        if hasattr(self, "ed_matricula") and dados.get("matricula"):
            self.chk_matricula.setChecked(True)
            self.ed_matricula.setText(dados.get("matricula", ""))
            self.ed_cartorio.setText(dados.get("cartorio", ""))
            self.ed_inscricao_mun.setText(dados.get("inscricao_municipal", ""))
        if hasattr(self, "spin_area_construida"):
            self.spin_area_construida.setValue(dados.get("area_construida", 0.0))
            self.spin_area_terreno.setValue(dados.get("area_terreno", 0.0))
        if hasattr(self, "spin_frente"):
            self.spin_frente.setValue(dados.get("frente", 0.0))
            self.spin_lat_dir.setValue(dados.get("lat_dir", 0.0))
            self.spin_lat_esq.setValue(dados.get("lat_esq", 0.0))
            self.spin_fundo.setValue(dados.get("fundo", 0.0))
            self.spin_area_total.setValue(dados.get("area_total", 0.0))
        if hasattr(self, "spin_posse_desde"):
            self.ed_quadra.setText(dados.get("quadra", ""))
            self.ed_lote.setText(dados.get("lote", ""))
            self.spin_posse_desde.setValue(dados.get("posse_desde", 2000))
        if hasattr(self, "ed_debitos"):
            self.ed_debitos.setPlainText(dados.get("debitos", ""))

    def dados(self) -> dict:
        end = self._endereco_imovel.dados()
        d: dict = {
            "endereco": end.get("endereco", ""),
            "numero": end.get("numero", ""),
            "complemento": end.get("complemento", ""),
            "bairro": end.get("bairro", ""),
            "cidade": end.get("cidade", ""),
            "uf": end.get("uf", ""),
            "cep": end.get("cep", ""),
        }
        if hasattr(self, "combo_tipo_imovel"):
            d["tipo_imovel"] = self.combo_tipo_imovel.currentText()
        if hasattr(self, "spin_quartos"):
            d["quartos"] = self.spin_quartos.value()
            d["salas"] = self.spin_sala.value()
            d["cozinha"] = self.chk_cozinha.isChecked()
            d["banheiros"] = self.spin_banheiros.value()
            d["area_servico"] = self.chk_area_servico.isChecked()
            d["area_gourmet"] = self.chk_area_gourmet.isChecked()
            d["garagem"] = self.chk_garagem.isChecked()
            d["quintal"] = self.chk_quintal.isChecked()
            d["comodos_desc"] = self.ed_comodos_desc.text().strip()
        if hasattr(self, "chk_matricula"):
            d["com_matricula"] = self.chk_matricula.isChecked()
            if self.chk_matricula.isChecked():
                d["matricula"] = self.ed_matricula.text().strip()
                d["cartorio"] = self.ed_cartorio.text().strip()
                d["inscricao_municipal"] = self.ed_inscricao_mun.text().strip()
        if hasattr(self, "spin_area_construida"):
            d["area_construida"] = self.spin_area_construida.value()
            d["area_terreno"] = self.spin_area_terreno.value()
        if hasattr(self, "spin_frente"):
            d["frente"] = self.spin_frente.value()
            d["lat_dir"] = self.spin_lat_dir.value()
            d["lat_esq"] = self.spin_lat_esq.value()
            d["fundo"] = self.spin_fundo.value()
            d["area_total"] = self.spin_area_total.value()
        if hasattr(self, "spin_posse_desde"):
            d["quadra"] = self.ed_quadra.text().strip()
            d["lote"] = self.ed_lote.text().strip()
            d["posse_desde"] = self.spin_posse_desde.value()
        if hasattr(self, "ed_debitos"):
            d["debitos"] = self.ed_debitos.toPlainText().strip()
        return d


# ===========================================================================
# Página 5 — Dados do veículo
# ===========================================================================

class PaginaDadosVeiculo(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Dados do Veículo")
        self._build()

    def _build(self) -> None:
        form = QFormLayout(self)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.combo_tipo_veiculo = QComboBox()
        self.combo_tipo_veiculo.addItems(["Automóvel", "Motocicleta", "Caminhão/Carga", "Ônibus", "Outro"])

        self.ed_marca = QLineEdit()
        self.ed_modelo = QLineEdit()

        ano_atual = date.today().year
        self.spin_ano_fab = SpinBoxSemScroll(); self.spin_ano_fab.setRange(1950, ano_atual + 1); self.spin_ano_fab.setValue(ano_atual)
        self.spin_ano_mod = SpinBoxSemScroll(); self.spin_ano_mod.setRange(1950, ano_atual + 1); self.spin_ano_mod.setValue(ano_atual)

        self.ed_cor = QLineEdit()
        self.ed_placa = QLineEdit()
        self.ed_renavam = QLineEdit()
        self.ed_chassi = QLineEdit()
        self.ed_proprietario_detran = QLineEdit()

        self.combo_conservacao = QComboBox()
        self.combo_conservacao.addItems(["Novo", "Seminovo", "Usado", "Sucata"])
        self.ed_obs_conservacao = QLineEdit()
        self.ed_obs_conservacao.setPlaceholderText("Observações sobre conservação")

        form.addRow("Tipo:", self.combo_tipo_veiculo)
        form.addRow("Marca:", self.ed_marca)
        form.addRow("Modelo:", self.ed_modelo)

        row_ano = QHBoxLayout()
        row_ano.addWidget(QLabel("Fabricação:")); row_ano.addWidget(self.spin_ano_fab)
        row_ano.addWidget(QLabel("Modelo:")); row_ano.addWidget(self.spin_ano_mod)
        form.addRow("Ano:", row_ano)

        form.addRow("Cor:", self.ed_cor)
        form.addRow("Placa:", self.ed_placa)
        form.addRow("RENAVAM:", self.ed_renavam)
        form.addRow("Chassi:", self.ed_chassi)
        form.addRow("Proprietário no DETRAN:", self.ed_proprietario_detran)
        form.addRow("Conservação:", self.combo_conservacao)
        form.addRow("Observações:", self.ed_obs_conservacao)

    def nextId(self) -> int:
        return _PG_NEGOCIO

    def preencher(self, dados: dict) -> None:
        if dados.get("tipo_veiculo"):
            idx = self.combo_tipo_veiculo.findText(dados["tipo_veiculo"])
            if idx >= 0:
                self.combo_tipo_veiculo.setCurrentIndex(idx)
        self.ed_marca.setText(dados.get("marca", ""))
        self.ed_modelo.setText(dados.get("modelo", ""))
        if dados.get("ano_fabricacao"):
            self.spin_ano_fab.setValue(int(dados["ano_fabricacao"]))
        if dados.get("ano_modelo"):
            self.spin_ano_mod.setValue(int(dados["ano_modelo"]))
        self.ed_cor.setText(dados.get("cor", ""))
        self.ed_placa.setText(dados.get("placa", ""))
        self.ed_renavam.setText(dados.get("renavam", ""))
        self.ed_chassi.setText(dados.get("chassi", ""))

    def dados(self) -> dict:
        return {
            "tipo_veiculo": self.combo_tipo_veiculo.currentText(),
            "marca": self.ed_marca.text().strip(),
            "modelo": self.ed_modelo.text().strip(),
            "ano_fabricacao": self.spin_ano_fab.value(),
            "ano_modelo": self.spin_ano_mod.value(),
            "cor": self.ed_cor.text().strip(),
            "placa": self.ed_placa.text().strip(),
            "renavam": self.ed_renavam.text().strip(),
            "chassi": self.ed_chassi.text().strip(),
            "proprietario_detran": self.ed_proprietario_detran.text().strip(),
            "conservacao": self.combo_conservacao.currentText(),
            "obs_conservacao": self.ed_obs_conservacao.text().strip(),
        }


# ===========================================================================
# Página 6 — Dados do negócio
# ===========================================================================

class PaginaDadosNegocio(QWizardPage):
    def __init__(self, tipo: str, parent=None):
        super().__init__(parent)
        self._tipo = tipo
        self.setTitle("Dados do Negócio")
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        form = QFormLayout(container)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        scroll.setWidget(container)
        lay.addWidget(scroll)

        eh_locacao = self._tipo in ("locacao_residencial", "locacao_comercial")
        label_valor = "Valor do aluguel (R$):" if eh_locacao else "Valor total (R$):"

        # Valor
        self.spin_valor = DoubleSpinBoxSemScroll()
        self.spin_valor.setRange(0, 999_999_999)
        self.spin_valor.setDecimals(2)
        self.spin_valor.setPrefix("R$ ")
        self.spin_valor.valueChanged.connect(self._atualizar_extenso)
        form.addRow(label_valor, self.spin_valor)

        self.ed_extenso = QLineEdit()
        self.ed_extenso.setReadOnly(True)
        self.ed_extenso.setPlaceholderText("Preenchido automaticamente")
        form.addRow("Por extenso:", self.ed_extenso)

        if not eh_locacao:
            # Forma de pagamento (apenas para não-locação)
            grp_forma = QGroupBox("Forma de pagamento")
            g_lay = QVBoxLayout(grp_forma)
            self._bg_forma = QButtonGroup(self)
            self.rb_avista = QRadioButton("À vista")
            self.rb_parcelado = QRadioButton("Parcelado")
            self.rb_misto = QRadioButton("Misto (entrada + parcelas)")
            self.rb_avista.setChecked(True)
            for rb in (self.rb_avista, self.rb_parcelado, self.rb_misto):
                self._bg_forma.addButton(rb)
                g_lay.addWidget(rb)
            self._bg_forma.buttonToggled.connect(self._on_forma_mudou)
            form.addRow(grp_forma)

            # À vista
            self._widget_avista = QWidget()
            wl = QFormLayout(self._widget_avista)
            self.combo_instrumento_avista = QComboBox()
            self.combo_instrumento_avista.addItems(["PIX", "TED/DOC", "Dinheiro", "Cheque", "Outro"])
            wl.addRow("Instrumento:", self.combo_instrumento_avista)
            form.addRow(self._widget_avista)

            # Parcelado/Misto
            self._widget_parcelas = QWidget()
            pl = QFormLayout(self._widget_parcelas)

            self._widget_entrada = QWidget()
            el = QFormLayout(self._widget_entrada)
            self.spin_entrada = DoubleSpinBoxSemScroll()
            self.spin_entrada.setRange(0, 999_999_999); self.spin_entrada.setPrefix("R$ "); self.spin_entrada.setDecimals(2)
            self.combo_instrumento_entrada = QComboBox()
            self.combo_instrumento_entrada.addItems(["PIX", "TED/DOC", "Dinheiro", "Cheque", "Outro"])
            el.addRow("Valor entrada (R$):", self.spin_entrada)
            el.addRow("Instrumento entrada:", self.combo_instrumento_entrada)
            self._widget_entrada.setVisible(False)
            pl.addRow(self._widget_entrada)

            self.spin_parcela = DoubleSpinBoxSemScroll()
            self.spin_parcela.setRange(0, 999_999_999); self.spin_parcela.setPrefix("R$ "); self.spin_parcela.setDecimals(2)
            self.spin_qtd_parcelas = SpinBoxSemScroll(); self.spin_qtd_parcelas.setRange(1, 360)
            self.dt_primeira_parcela = QDateEdit(QDate.currentDate())
            self.dt_primeira_parcela.setCalendarPopup(True)
            self.dt_primeira_parcela.setDisplayFormat("dd/MM/yyyy")
            self.spin_dia_venc = SpinBoxSemScroll(); self.spin_dia_venc.setRange(1, 31); self.spin_dia_venc.setValue(10)
            self.combo_instrumento_parcela = QComboBox()
            self.combo_instrumento_parcela.addItems(["Nota Promissória", "Boleto", "PIX", "Outro"])

            pl.addRow("Valor da parcela (R$):", self.spin_parcela)
            pl.addRow("Quantidade de parcelas:", self.spin_qtd_parcelas)
            pl.addRow("Primeira parcela:", self.dt_primeira_parcela)
            pl.addRow("Dia de vencimento:", self.spin_dia_venc)
            pl.addRow("Instrumento:", self.combo_instrumento_parcela)
            self._widget_parcelas.setVisible(False)
            form.addRow(self._widget_parcelas)

        # Campos específicos por tipo
        if eh_locacao:
            grp_loc = QGroupBox("Dados da Locação")
            ll = QFormLayout(grp_loc)
            self.spin_dia_venc_aluguel = SpinBoxSemScroll(); self.spin_dia_venc_aluguel.setRange(1, 31); self.spin_dia_venc_aluguel.setValue(10)
            self.dt_inicio = QDateEdit(QDate.currentDate()); self.dt_inicio.setCalendarPopup(True); self.dt_inicio.setDisplayFormat("dd/MM/yyyy")
            self.dt_termino = QDateEdit(); self.dt_termino.setCalendarPopup(True); self.dt_termino.setDisplayFormat("dd/MM/yyyy")
            self.spin_prazo_meses = SpinBoxSemScroll(); self.spin_prazo_meses.setRange(1, 120); self.spin_prazo_meses.setValue(12)
            self.combo_indice = QComboBox(); self.combo_indice.addItems(["IGPM", "IPCA", "INPC", "Outro"])
            self.ed_outro_indice = QLineEdit(); self.ed_outro_indice.setVisible(False)
            self.combo_indice.currentTextChanged.connect(lambda t: self.ed_outro_indice.setVisible(t == "Outro"))
            # Caução em meses (calculado automaticamente)
            self.spin_caucao_meses = SpinBoxSemScroll()
            self.spin_caucao_meses.setRange(0, 6)
            self.spin_caucao_meses.setSuffix(" meses")
            self.spin_caucao_meses.setValue(2)
            self.ed_caucao_valor = QLineEdit()
            self.ed_caucao_valor.setReadOnly(True)
            self.ed_caucao_valor.setPlaceholderText("Calculado automaticamente")
            self.spin_caucao_meses.valueChanged.connect(self._atualizar_caucao)
            self.spin_valor.valueChanged.connect(self._atualizar_caucao)
            # Multa em meses de aluguel
            self.spin_multa_meses = SpinBoxSemScroll()
            self.spin_multa_meses.setRange(1, 6)
            self.spin_multa_meses.setSuffix(" meses")
            self.spin_multa_meses.setValue(3)

            self.dt_inicio.dateChanged.connect(self._calcular_termino)
            self.spin_prazo_meses.valueChanged.connect(self._calcular_termino)
            self.dt_termino.dateChanged.connect(self._calcular_prazo)

            self.combo_instrumento_locacao = QComboBox()
            self.combo_instrumento_locacao.addItems(["PIX", "Depósito bancário", "Boleto", "Dinheiro", "Outro"])

            ll.addRow("Vencimento do aluguel (dia):", self.spin_dia_venc_aluguel)
            ll.addRow("Data de início:", self.dt_inicio)
            ll.addRow("Prazo (meses):", self.spin_prazo_meses)
            ll.addRow("Data de término:", self.dt_termino)
            ll.addRow("Instrumento de pagamento:", self.combo_instrumento_locacao)
            ll.addRow("Índice de reajuste:", self.combo_indice)
            ll.addRow("Outro índice:", self.ed_outro_indice)
            row_caucao = QHBoxLayout()
            row_caucao.addWidget(self.spin_caucao_meses)
            row_caucao.addWidget(QLabel("="))
            row_caucao.addWidget(self.ed_caucao_valor)
            ll.addRow("Caução:", row_caucao)
            ll.addRow("Multa rescisória:", self.spin_multa_meses)
            form.addRow(grp_loc)

        elif self._tipo in ("venda_imovel", "cessao_direitos"):
            self.chk_financiamento = QCheckBox("Há financiamento existente assumido pelo comprador")
            self.chk_financiamento.toggled.connect(lambda v: self._grp_fin.setVisible(v))
            form.addRow(self.chk_financiamento)

            self._grp_fin = QGroupBox("Dados do Financiamento")
            fl = QFormLayout(self._grp_fin)
            self.ed_banco_fin = QLineEdit()
            self.ed_contrato_fin = QLineEdit()
            self.spin_parcela_fin = DoubleSpinBoxSemScroll(); self.spin_parcela_fin.setRange(0, 99999); self.spin_parcela_fin.setPrefix("R$ "); self.spin_parcela_fin.setDecimals(2)
            self.spin_qtd_fin = SpinBoxSemScroll(); self.spin_qtd_fin.setRange(1, 500)
            self.spin_saldo_fin = DoubleSpinBoxSemScroll(); self.spin_saldo_fin.setRange(0, 99999999); self.spin_saldo_fin.setReadOnly(True); self.spin_saldo_fin.setPrefix("R$ "); self.spin_saldo_fin.setDecimals(2)
            self.chk_assume_parcelas = QCheckBox("Comprador assume integralmente as parcelas")

            self.spin_parcela_fin.valueChanged.connect(self._calc_saldo_fin)
            self.spin_qtd_fin.valueChanged.connect(self._calc_saldo_fin)

            fl.addRow("Banco/Financeira:", self.ed_banco_fin)
            fl.addRow("Nº do contrato:", self.ed_contrato_fin)
            fl.addRow("Valor da parcela:", self.spin_parcela_fin)
            fl.addRow("Parcelas restantes:", self.spin_qtd_fin)
            fl.addRow("Saldo devedor (aprox.):", self.spin_saldo_fin)
            fl.addRow("", self.chk_assume_parcelas)
            self._grp_fin.setVisible(False)
            form.addRow(self._grp_fin)

        elif self._tipo == "prestacao_servico":
            grp_ps = QGroupBox("Prestação de Serviço")
            pl2 = QFormLayout(grp_ps)
            self._bg_modalidade = QButtonGroup(self)
            self.rb_fixo = QRadioButton("Valor fixo total"); self.rb_fixo.setChecked(True)
            self.rb_m2 = QRadioButton("Por m²")
            self.rb_hora = QRadioButton("Por hora")
            self.rb_combinar = QRadioButton("A combinar")
            for rb in (self.rb_fixo, self.rb_m2, self.rb_hora, self.rb_combinar):
                self._bg_modalidade.addButton(rb)
                pl2.addRow(rb)
            self._bg_modalidade.buttonToggled.connect(self._on_modalidade_ps)

            self._widget_m2 = QWidget()
            wm = QFormLayout(self._widget_m2)
            self.spin_valor_m2 = DoubleSpinBoxSemScroll(); self.spin_valor_m2.setRange(0, 99999); self.spin_valor_m2.setPrefix("R$ ")
            self.spin_area_m2 = DoubleSpinBoxSemScroll(); self.spin_area_m2.setRange(0, 99999); self.spin_area_m2.setSuffix(" m²")
            self.spin_valor_m2.valueChanged.connect(self._calc_total_m2)
            self.spin_area_m2.valueChanged.connect(self._calc_total_m2)
            wm.addRow("Valor por m²:", self.spin_valor_m2)
            wm.addRow("Área (m²):", self.spin_area_m2)
            self._widget_m2.setVisible(False)
            pl2.addRow(self._widget_m2)

            self.spin_prazo_ps = SpinBoxSemScroll(); self.spin_prazo_ps.setRange(1, 120)
            self.spin_garantia_ps = SpinBoxSemScroll(); self.spin_garantia_ps.setRange(0, 3650); self.spin_garantia_ps.setValue(90); self.spin_garantia_ps.setSuffix(" dias")
            pl2.addRow("Prazo (meses):", self.spin_prazo_ps)
            pl2.addRow("Garantia:", self.spin_garantia_ps)
            form.addRow(grp_ps)

    def initializePage(self) -> None:
        if hasattr(self, "dt_inicio"):
            self._calcular_termino()
        if hasattr(self, "spin_caucao_meses"):
            self._atualizar_caucao()

    def _atualizar_caucao(self) -> None:
        if not hasattr(self, "spin_caucao_meses"):
            return
        meses = self.spin_caucao_meses.value()
        valor_aluguel = self.spin_valor.value()
        valor_caucao = meses * valor_aluguel
        s = f"{valor_caucao:,.2f}"
        self.ed_caucao_valor.setText(
            "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")
        )

    def _atualizar_extenso(self, valor: float) -> None:
        self.ed_extenso.setText(valor_por_extenso(valor))

    def _on_forma_mudou(self) -> None:
        avista = self.rb_avista.isChecked()
        parcelado = self.rb_parcelado.isChecked()
        misto = self.rb_misto.isChecked()
        self._widget_avista.setVisible(avista)
        self._widget_parcelas.setVisible(parcelado or misto)
        if hasattr(self, "_widget_entrada"):
            self._widget_entrada.setVisible(misto)

    def _calcular_termino(self) -> None:
        if not hasattr(self, "dt_inicio"):
            return
        inicio = self.dt_inicio.date()
        meses = self.spin_prazo_meses.value()
        mes = inicio.month() - 1 + meses
        ano = inicio.year() + mes // 12
        mes = mes % 12 + 1
        dia = min(inicio.day(), 28)
        self.dt_termino.blockSignals(True)
        self.dt_termino.setDate(QDate(ano, mes, dia))
        self.dt_termino.blockSignals(False)

    def _calcular_prazo(self) -> None:
        if not hasattr(self, "dt_inicio"):
            return
        inicio = self.dt_inicio.date()
        termino = self.dt_termino.date()
        if termino <= inicio:
            return
        meses = (termino.year() - inicio.year()) * 12 + (termino.month() - inicio.month())
        self.spin_prazo_meses.blockSignals(True)
        self.spin_prazo_meses.setValue(max(1, meses))
        self.spin_prazo_meses.blockSignals(False)

    def _calc_saldo_fin(self) -> None:
        if hasattr(self, "spin_parcela_fin"):
            self.spin_saldo_fin.setValue(self.spin_parcela_fin.value() * self.spin_qtd_fin.value())

    def _on_modalidade_ps(self) -> None:
        if hasattr(self, "_widget_m2"):
            self._widget_m2.setVisible(self.rb_m2.isChecked())

    def _calc_total_m2(self) -> None:
        if hasattr(self, "spin_valor_m2"):
            total = self.spin_valor_m2.value() * self.spin_area_m2.value()
            self.spin_valor.setValue(total)

    def nextId(self) -> int:
        tipo = self.wizard().tipo
        if tipo in ("locacao_residencial", "locacao_comercial"):
            return _PG_VISTORIA
        return _PG_CLAUSULAS

    def preencher(self, dados: dict) -> None:
        """Restaura PaginaDadosNegocio a partir do dict salvo em dados_negocio.

        Diagnóstico: este método não existia. `WizardContrato.carregar_dados`
        já checava `hasattr(pg_neg, "preencher")` e pulava silenciosamente,
        então valor do negócio, caução, multa, datas e forma de pagamento
        sempre voltavam aos valores padrão ao abrir "Editar Dados".
        """
        self.spin_valor.setValue(dados.get("valor_total", 0.0))

        if hasattr(self, "dt_inicio"):
            # Bloquear sinais de data/prazo: senão _calcular_termino() recalcula
            # a data de término a partir do prazo em vez de usar a salva.
            self.dt_inicio.blockSignals(True)
            self.spin_prazo_meses.blockSignals(True)
            try:
                self.spin_dia_venc_aluguel.setValue(dados.get("dia_venc_aluguel", 10))
                data_inicio = dados.get("data_inicio")
                if data_inicio:
                    d, m, a = (int(x) for x in data_inicio.split("/"))
                    self.dt_inicio.setDate(QDate(a, m, d))
                self.spin_prazo_meses.setValue(dados.get("prazo_meses", 12))
            finally:
                self.dt_inicio.blockSignals(False)
                self.spin_prazo_meses.blockSignals(False)

            # Término: aplicar o valor SALVO, bloqueando para não disparar
            # _calcular_prazo() (que sobrescreveria spin_prazo_meses).
            data_termino = dados.get("data_termino")
            if data_termino:
                d, m, a = (int(x) for x in data_termino.split("/"))
                self.dt_termino.blockSignals(True)
                self.dt_termino.setDate(QDate(a, m, d))
                self.dt_termino.blockSignals(False)

            indice = dados.get("indice_reajuste", "IGPM")
            idx_indice = self.combo_indice.findText(indice)
            if idx_indice >= 0:
                self.combo_indice.setCurrentIndex(idx_indice)
            else:
                self.combo_indice.setCurrentText("Outro")
                self.ed_outro_indice.setText(indice)

            if hasattr(self, "combo_instrumento_locacao"):
                idx_instr = self.combo_instrumento_locacao.findText(dados.get("instrumento", "PIX"))
                if idx_instr >= 0:
                    self.combo_instrumento_locacao.setCurrentIndex(idx_instr)

            if hasattr(self, "spin_caucao_meses"):
                # Valor do aluguel já setado acima — _atualizar_caucao() usa o valor correto.
                self.spin_caucao_meses.setValue(dados.get("caucao_meses", 0))
                self._atualizar_caucao()
            if hasattr(self, "spin_multa_meses"):
                self.spin_multa_meses.setValue(dados.get("multa_meses", 3))

        elif hasattr(self, "rb_avista"):
            forma = dados.get("forma_pagamento", "avista")
            botao = {
                "avista": self.rb_avista, "parcelado": self.rb_parcelado, "misto": self.rb_misto,
            }.get(forma, self.rb_avista)
            botao.setChecked(True)
            if forma == "avista":
                idx = self.combo_instrumento_avista.findText(dados.get("instrumento", "PIX"))
                if idx >= 0:
                    self.combo_instrumento_avista.setCurrentIndex(idx)
            else:
                self.spin_parcela.setValue(dados.get("valor_parcela", 0.0))
                self.spin_qtd_parcelas.setValue(dados.get("qtd_parcelas", 1))
                self.spin_dia_venc.setValue(dados.get("dia_vencimento", 10))
                idx = self.combo_instrumento_parcela.findText(dados.get("instrumento_parcela", "Boleto"))
                if idx >= 0:
                    self.combo_instrumento_parcela.setCurrentIndex(idx)
                if forma == "misto":
                    self.spin_entrada.setValue(dados.get("valor_entrada", 0.0))
                    idx = self.combo_instrumento_entrada.findText(dados.get("instrumento_entrada", "PIX"))
                    if idx >= 0:
                        self.combo_instrumento_entrada.setCurrentIndex(idx)

        if hasattr(self, "chk_financiamento") and dados.get("financiamento"):
            fin = dados["financiamento"]
            self.chk_financiamento.setChecked(True)
            self.ed_banco_fin.setText(fin.get("banco", ""))
            self.ed_contrato_fin.setText(fin.get("contrato", ""))
            self.spin_parcela_fin.setValue(fin.get("parcela", 0.0))
            self.spin_qtd_fin.setValue(fin.get("qtd_parcelas", 1))
            self.chk_assume_parcelas.setChecked(fin.get("assume_parcelas", False))

        if hasattr(self, "rb_fixo") and dados.get("modalidade_ps"):
            modalidade = dados["modalidade_ps"]
            botao = {
                "fixo": self.rb_fixo, "m2": self.rb_m2,
                "hora": self.rb_hora, "combinar": self.rb_combinar,
            }.get(modalidade, self.rb_fixo)
            botao.setChecked(True)
            self.spin_prazo_ps.setValue(dados.get("prazo_ps", 1))
            self.spin_garantia_ps.setValue(dados.get("garantia_ps", 90))
            if modalidade == "m2":
                self.spin_valor_m2.setValue(dados.get("valor_m2", 0.0))
                self.spin_area_m2.setValue(dados.get("area_m2", 0.0))

    def dados(self) -> dict:
        eh_locacao = self._tipo in ("locacao_residencial", "locacao_comercial")
        d: dict = {
            "valor_total": self.spin_valor.value(),
            "valor_extenso": self.ed_extenso.text(),
        }
        if eh_locacao:
            d["forma_pagamento"] = "mensal"
            d["instrumento"] = self.combo_instrumento_locacao.currentText() if hasattr(self, "combo_instrumento_locacao") else "PIX"
        elif hasattr(self, "rb_avista"):
            d["forma_pagamento"] = (
                "avista" if self.rb_avista.isChecked()
                else "parcelado" if self.rb_parcelado.isChecked()
                else "misto"
            )
            if self.rb_avista.isChecked():
                d["instrumento"] = self.combo_instrumento_avista.currentText()
            else:
                d["valor_parcela"] = self.spin_parcela.value()
                d["qtd_parcelas"] = self.spin_qtd_parcelas.value()
                d["dia_vencimento"] = self.spin_dia_venc.value()
                d["instrumento_parcela"] = self.combo_instrumento_parcela.currentText()
                if self.rb_misto.isChecked():
                    d["valor_entrada"] = self.spin_entrada.value()
                    d["instrumento_entrada"] = self.combo_instrumento_entrada.currentText()

        if hasattr(self, "dt_inicio"):
            dt_i = self.dt_inicio.date()
            dt_t = self.dt_termino.date()
            d["dia_venc_aluguel"] = self.spin_dia_venc_aluguel.value()
            d["data_inicio"] = f"{dt_i.day():02d}/{dt_i.month():02d}/{dt_i.year()}"
            d["data_termino"] = f"{dt_t.day():02d}/{dt_t.month():02d}/{dt_t.year()}"
            d["prazo_meses"] = self.spin_prazo_meses.value()
            d["indice_reajuste"] = self.combo_indice.currentText()
            if self.combo_indice.currentText() == "Outro":
                d["indice_reajuste"] = self.ed_outro_indice.text().strip()
            meses_cau = self.spin_caucao_meses.value() if hasattr(self, "spin_caucao_meses") else 0
            d["caucao_meses"] = meses_cau
            d["caucao"] = meses_cau * self.spin_valor.value()
            multa_m = self.spin_multa_meses.value() if hasattr(self, "spin_multa_meses") else 3
            d["multa_meses"] = multa_m
            d["multa_rescisoria"] = multa_m

        if hasattr(self, "chk_financiamento") and self.chk_financiamento.isChecked():
            d["financiamento"] = {
                "banco": self.ed_banco_fin.text().strip(),
                "contrato": self.ed_contrato_fin.text().strip(),
                "parcela": self.spin_parcela_fin.value(),
                "qtd_parcelas": self.spin_qtd_fin.value(),
                "saldo": self.spin_saldo_fin.value(),
                "assume_parcelas": self.chk_assume_parcelas.isChecked(),
            }

        if hasattr(self, "rb_fixo"):
            d["modalidade_ps"] = (
                "fixo" if self.rb_fixo.isChecked()
                else "m2" if self.rb_m2.isChecked()
                else "hora" if self.rb_hora.isChecked()
                else "combinar"
            )
            d["prazo_ps"] = self.spin_prazo_ps.value()
            d["garantia_ps"] = self.spin_garantia_ps.value()
            if self.rb_m2.isChecked():
                d["valor_m2"] = self.spin_valor_m2.value()
                d["area_m2"] = self.spin_area_m2.value()

        return d


# ===========================================================================
# Página 7 — Vistoria (grade compacta)
# ===========================================================================

_VISTORIA_COLUNAS = ["Cômodo", "Paredes", "Piso", "Teto", "Portas",
                     "Janelas", "Elétrica", "Hidráulica", "Pintura", "Observações", ""]
_VISTORIA_OPCOES = ["Ótimo", "Bom", "Regular", "Ruim", "N/A"]
_VISTORIA_LINHAS_PADRAO = ["Sala", "Cozinha", "Banheiro", "Quarto 1"]


class PaginaVistoria(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Vistoria do Imóvel")
        self._build()

    def _build(self) -> None:
        from PySide6.QtWidgets import QTableWidget, QHeaderView
        lay = QVBoxLayout(self)

        self.chk_vistoria = QCheckBox("Realizar vistoria do imóvel")
        self.chk_vistoria.toggled.connect(self._on_toggle)
        lay.addWidget(self.chk_vistoria)

        self._area = QWidget()
        al = QVBoxLayout(self._area)
        al.setContentsMargins(0, 4, 0, 0)

        row_data = QHBoxLayout()
        row_data.addWidget(QLabel("Data da vistoria:"))
        self.dt_vistoria = QDateEdit(QDate.currentDate())
        self.dt_vistoria.setCalendarPopup(True)
        self.dt_vistoria.setDisplayFormat("dd/MM/yyyy")
        row_data.addWidget(self.dt_vistoria)
        row_data.addStretch()
        al.addLayout(row_data)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._tabela = QTableWidget(0, len(_VISTORIA_COLUNAS))
        self._tabela.setHorizontalHeaderLabels(_VISTORIA_COLUNAS)
        self._tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self._tabela.setColumnWidth(0, 120)
        for c in range(1, 9):
            self._tabela.setColumnWidth(c, 80)
        self._tabela.setColumnWidth(9, 150)
        self._tabela.setColumnWidth(10, 30)
        self._tabela.verticalHeader().setVisible(False)
        scroll.setWidget(self._tabela)
        al.addWidget(scroll)

        btn_add = QPushButton("+ Adicionar cômodo")
        btn_add.clicked.connect(lambda: self._adicionar_linha())
        al.addWidget(btn_add)

        al.addWidget(QLabel("Observações gerais:"))
        self.ed_obs_geral = QTextEdit()
        self.ed_obs_geral.setMaximumHeight(70)
        al.addWidget(self.ed_obs_geral)

        self._area.setVisible(False)
        lay.addWidget(self._area)

        # Pré-popular linhas padrão
        for nome in _VISTORIA_LINHAS_PADRAO:
            self._adicionar_linha(nome)

    def _adicionar_linha(self, nome: str = "") -> None:
        row = self._tabela.rowCount()
        self._tabela.insertRow(row)
        self._tabela.setCellWidget(row, 0, QLineEdit(nome))
        for col in range(1, 9):
            cb = QComboBox()
            cb.addItems(_VISTORIA_OPCOES)
            cb.setCurrentText("Bom")
            self._tabela.setCellWidget(row, col, cb)
        self._tabela.setCellWidget(row, 9, QLineEdit())
        btn_rem = QPushButton("✕")
        btn_rem.setFixedWidth(30)
        btn_rem.clicked.connect(lambda checked=False, r=row: self._remover_linha(r))
        self._tabela.setCellWidget(row, 10, btn_rem)

    def _remover_linha(self, row: int) -> None:
        # Encontrar a linha correta pelo botão remetente
        btn = self.sender()
        for r in range(self._tabela.rowCount()):
            w = self._tabela.cellWidget(r, 10)
            if w is btn:
                self._tabela.removeRow(r)
                return

    def _on_toggle(self, checked: bool) -> None:
        self._area.setVisible(checked)

    def nextId(self) -> int:
        return _PG_CLAUSULAS

    def dados(self) -> dict:
        if not self.chk_vistoria.isChecked():
            return {}
        dt = self.dt_vistoria.date()
        _ITENS = ["Paredes", "Piso", "Teto", "Portas", "Janelas",
                  "Elétrica", "Hidráulica", "Pintura"]
        comodos = []
        for r in range(self._tabela.rowCount()):
            nome_w = self._tabela.cellWidget(r, 0)
            obs_w = self._tabela.cellWidget(r, 9)
            nome = nome_w.text().strip() if nome_w else ""
            itens = {}
            for c, item in enumerate(_ITENS, start=1):
                cb = self._tabela.cellWidget(r, c)
                itens[item] = cb.currentText() if cb else "Bom"
            obs = obs_w.text().strip() if obs_w else ""
            comodos.append({"nome": nome, "itens": itens, "obs": obs})
        return {
            "vistoria": True,
            "data_vistoria": f"{dt.day():02d}/{dt.month():02d}/{dt.year()}",
            "comodos": comodos,
            "obs_geral": self.ed_obs_geral.toPlainText().strip(),
        }


# ===========================================================================
# Páginas 8 e 9 — Bens permutados
# ===========================================================================

class PaginaBemPermutado(QWizardPage):
    def __init__(self, numero: int, parent=None):
        super().__init__(parent)
        self._numero = numero
        self.setTitle(f"Bem Permutado {numero}")
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.combo_tipo_bem = QComboBox()
        self.combo_tipo_bem.addItems(["Imóvel", "Veículo", "Outro bem"])
        self.combo_tipo_bem.currentTextChanged.connect(self._on_tipo_mudou)
        form.addRow("Tipo do bem:", self.combo_tipo_bem)

        self.spin_valor_declarado = DoubleSpinBoxSemScroll()
        self.spin_valor_declarado.setRange(0, 999_999_999)
        self.spin_valor_declarado.setPrefix("R$ ")
        self.spin_valor_declarado.setDecimals(2)
        form.addRow("Valor declarado (R$):", self.spin_valor_declarado)
        lay.addLayout(form)

        self.ed_descricao = QTextEdit()
        self.ed_descricao.setPlaceholderText("Descrição do bem (para tipo 'Outro bem')")
        self.ed_descricao.setMaximumHeight(100)
        lay.addWidget(self.ed_descricao)

        # Subformulário de imóvel simplificado
        self._grp_imovel = QGroupBox("Dados do Imóvel")
        gi = QFormLayout(self._grp_imovel)
        self.ed_end_perm = QLineEdit()
        self.ed_bairro_perm = QLineEdit()
        self.ed_cidade_perm = QLineEdit("Campo Grande")
        gi.addRow("Endereço:", self.ed_end_perm)
        gi.addRow("Bairro:", self.ed_bairro_perm)
        gi.addRow("Cidade:", self.ed_cidade_perm)
        lay.addWidget(self._grp_imovel)

        # Subformulário de veículo simplificado
        self._grp_veiculo = QGroupBox("Dados do Veículo")
        gv = QFormLayout(self._grp_veiculo)
        self.ed_marca_perm = QLineEdit()
        self.ed_modelo_perm = QLineEdit()
        self.ed_placa_perm = QLineEdit()
        gv.addRow("Marca:", self.ed_marca_perm)
        gv.addRow("Modelo:", self.ed_modelo_perm)
        gv.addRow("Placa:", self.ed_placa_perm)
        self._grp_veiculo.setVisible(False)
        lay.addWidget(self._grp_veiculo)

        self.ed_descricao.setVisible(False)
        lay.addStretch()

    def _on_tipo_mudou(self, tipo: str) -> None:
        self._grp_imovel.setVisible(tipo == "Imóvel")
        self._grp_veiculo.setVisible(tipo == "Veículo")
        self.ed_descricao.setVisible(tipo == "Outro bem")

    def nextId(self) -> int:
        if self._numero == 1:
            return _PG_BEM2
        return _PG_NEGOCIO

    def dados(self) -> dict:
        tipo = self.combo_tipo_bem.currentText()
        d: dict = {
            "tipo": tipo,
            "valor_declarado": self.spin_valor_declarado.value(),
        }
        if tipo == "Imóvel":
            d["endereco"] = self.ed_end_perm.text().strip()
            d["bairro"] = self.ed_bairro_perm.text().strip()
            d["cidade"] = self.ed_cidade_perm.text().strip()
        elif tipo == "Veículo":
            d["marca"] = self.ed_marca_perm.text().strip()
            d["modelo"] = self.ed_modelo_perm.text().strip()
            d["placa"] = self.ed_placa_perm.text().strip()
        else:
            d["descricao"] = self.ed_descricao.toPlainText().strip()
        return d


# ===========================================================================
# Página 10 — Testemunhas
# ===========================================================================

class PaginaTestemunhas(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Testemunhas")
        self._build()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        self.chk_incluir = QCheckBox("Incluir testemunhas neste contrato")
        self.chk_incluir.toggled.connect(lambda v: self._area.setVisible(v))
        lay.addWidget(self.chk_incluir)

        self._area = QWidget()
        al = QFormLayout(self._area)

        self.ed_t1_nome = QLineEdit()
        self.ed_t1_rg = QLineEdit()
        self.ed_t1_cpf = QLineEdit()
        self.ed_t2_nome = QLineEdit()
        self.ed_t2_rg = QLineEdit()
        self.ed_t2_cpf = QLineEdit()

        al.addRow(QLabel("<b>Testemunha 1</b>"))
        al.addRow("Nome:", self.ed_t1_nome)
        al.addRow("RG:", self.ed_t1_rg)
        al.addRow("CPF:", self.ed_t1_cpf)
        al.addRow(QLabel("<b>Testemunha 2</b>"))
        al.addRow("Nome:", self.ed_t2_nome)
        al.addRow("RG:", self.ed_t2_rg)
        al.addRow("CPF:", self.ed_t2_cpf)

        self._area.setVisible(False)
        lay.addWidget(self._area)
        lay.addStretch()

    def nextId(self) -> int:
        return -1

    def preencher(self, testemunhas: list) -> None:
        if not testemunhas:
            return
        self.chk_incluir.setChecked(True)
        campos = [
            (self.ed_t1_nome, self.ed_t1_rg, self.ed_t1_cpf),
            (self.ed_t2_nome, self.ed_t2_rg, self.ed_t2_cpf),
        ]
        for i, t in enumerate(testemunhas[:2]):
            nome_ed, rg_ed, cpf_ed = campos[i]
            nome_ed.setText(getattr(t, "nome", "") if not isinstance(t, dict) else t.get("nome", ""))
            rg_ed.setText(getattr(t, "rg", "") if not isinstance(t, dict) else t.get("rg", ""))
            cpf_ed.setText(getattr(t, "cpf", "") if not isinstance(t, dict) else t.get("cpf", ""))

    def dados(self) -> list[dict]:
        if not self.chk_incluir.isChecked():
            return []
        result = []
        for i, (nome, rg, cpf) in enumerate([
            (self.ed_t1_nome, self.ed_t1_rg, self.ed_t1_cpf),
            (self.ed_t2_nome, self.ed_t2_rg, self.ed_t2_cpf),
        ], start=1):
            if nome.text().strip():
                result.append({
                    "ordem": i,
                    "nome": nome.text().strip(),
                    "rg": rg.text().strip(),
                    "cpf": cpf.text().strip(),
                })
        return result


# ===========================================================================
# WizardContrato
# ===========================================================================

class WizardContrato(QWizard):
    def __init__(self, tipo: str, subtipo: str | None, parent=None):
        super().__init__(parent)
        self.tipo = tipo
        self.subtipo = subtipo
        self.setWindowTitle(f"Novo Contrato — {_TIPOS_DISPLAY.get(tipo, tipo)}")
        self.setMinimumWidth(700)
        self.setMinimumHeight(600)
        self.setWizardStyle(QWizard.ModernStyle)

        self._build_pages()

        self.button(QWizard.FinishButton).clicked.connect(self._ao_concluir)

    def _build_pages(self) -> None:
        self.setPage(_PG_GERAL, PaginaDadosGerais(self.tipo))
        self.setPage(_PG_PARTE_A, PaginaPartes("a", self.tipo))
        self.setPage(_PG_PARTE_B, PaginaPartes("b", self.tipo))
        self.setPage(_PG_FIADOR, PaginaFiador())
        self.setPage(_PG_IMOVEL, PaginaDadosImovel(self.tipo, self.subtipo))
        self.setPage(_PG_VEICULO, PaginaDadosVeiculo())
        self.setPage(_PG_NEGOCIO, PaginaDadosNegocio(self.tipo))
        self.setPage(_PG_VISTORIA, PaginaVistoria())
        self.setPage(_PG_BEM1, PaginaBemPermutado(1))
        self.setPage(_PG_BEM2, PaginaBemPermutado(2))
        self.setPage(_PG_TESTEMUNHAS, PaginaTestemunhas())
        from atalaia.modules.contratos.ui.pagina_clausulas import PaginaClausulas
        self.setPage(_PG_CLAUSULAS, PaginaClausulas(self.tipo, self.subtipo))

        self.setStartId(_PG_GERAL)

    def carregar_dados(self, contrato) -> None:
        """Distribui dados do contrato persistido para cada página do wizard."""
        import json as _json
        self._modo_edicao = True
        self._contrato_id = getattr(contrato, "id", None)

        # Dados gerais
        pg_geral: PaginaDadosGerais = self.page(_PG_GERAL)
        pg_geral.preencher(numero=contrato.numero, data=contrato.data_contrato)

        # Partes por papel
        partes_por_papel: dict[str, list] = {}
        for p in contrato.partes:
            partes_por_papel.setdefault(p.papel, []).append(p)

        papel_a = _PAPEL_KEYS.get(contrato.tipo, ("parte_a", "parte_b"))[0]
        papel_b = _PAPEL_KEYS.get(contrato.tipo, ("parte_a", "parte_b"))[1]

        pg_a: PaginaPartes = self.page(_PG_PARTE_A)
        if papel_a in partes_por_papel:
            pg_a.preencher(partes_por_papel[papel_a])

        pg_b: PaginaPartes = self.page(_PG_PARTE_B)
        if papel_b in partes_por_papel:
            pg_b.preencher(partes_por_papel[papel_b])

        pg_fiador: PaginaFiador = self.page(_PG_FIADOR)
        if pg_fiador and "fiador" in partes_por_papel:
            pg_fiador.preencher(partes_por_papel["fiador"])

        # Dados objeto
        dados_obj: dict = {}
        try:
            if contrato.dados_objeto:
                dados_obj = _json.loads(contrato.dados_objeto)
        except Exception:
            pass

        if dados_obj:
            pg_imovel: PaginaDadosImovel = self.page(_PG_IMOVEL)
            if pg_imovel:
                pg_imovel.preencher(dados_obj)
            pg_veiculo: PaginaDadosVeiculo = self.page(_PG_VEICULO)
            if pg_veiculo:
                pg_veiculo.preencher(dados_obj)

        # Dados negócio
        try:
            if contrato.dados_negocio:
                dados_neg = _json.loads(contrato.dados_negocio)
                pg_neg: PaginaDadosNegocio = self.page(_PG_NEGOCIO)
                if pg_neg and hasattr(pg_neg, "preencher"):
                    pg_neg.preencher(dados_neg)
        except Exception:
            pass

        # Testemunhas
        pg_test: PaginaTestemunhas = self.page(_PG_TESTEMUNHAS)
        if pg_test and contrato.testemunhas:
            pg_test.preencher(list(contrato.testemunhas))

        # Cláusulas — diagnóstico: este método não existia, então o wizard
        # sempre reconstruía a lista do zero (só obrigatórias marcadas) ao
        # editar, perdendo as cláusulas opcionais e os parâmetros do operador.
        pg_clausulas = self.page(_PG_CLAUSULAS)
        if pg_clausulas:
            pg_clausulas.preencher(contrato)

    def _ao_concluir(self) -> None:
        try:
            dados = self._coletar_dados()
            from atalaia.modules.contratos import service
            contrato = service.criar_contrato(dados)
            QMessageBox.information(
                self,
                "Contrato criado",
                f"Contrato {contrato.numero} criado com sucesso.\n"
                "Clique em 'Gerar Documento' na listagem para criar o arquivo.",
            )
        except Exception as e:
            QMessageBox.critical(self, "Erro ao criar contrato", str(e))

    def _coletar_dados(self) -> dict:
        pg_geral: PaginaDadosGerais = self.page(_PG_GERAL)
        pg_a: PaginaPartes = self.page(_PG_PARTE_A)
        pg_b: PaginaPartes = self.page(_PG_PARTE_B)
        pg_fiador: PaginaFiador = self.page(_PG_FIADOR)
        pg_imovel: PaginaDadosImovel = self.page(_PG_IMOVEL)
        pg_veiculo: PaginaDadosVeiculo = self.page(_PG_VEICULO)
        pg_negocio: PaginaDadosNegocio = self.page(_PG_NEGOCIO)
        pg_vistoria: PaginaVistoria = self.page(_PG_VISTORIA)
        pg_bem1: PaginaBemPermutado = self.page(_PG_BEM1)
        pg_bem2: PaginaBemPermutado = self.page(_PG_BEM2)
        pg_test: PaginaTestemunhas = self.page(_PG_TESTEMUNHAS)

        d_geral = pg_geral.dados()
        data_contrato = d_geral["data_contrato"]

        # Partes
        partes: list[dict] = []
        partes.extend(pg_a.dados())
        partes.extend(pg_b.dados())
        if self.tipo in ("locacao_residencial", "locacao_comercial"):
            partes.extend(pg_fiador.dados())

        # Dados objeto
        dados_objeto: dict = {}
        tipo = self.tipo
        subtipo = self.subtipo

        if tipo in ("locacao_residencial", "locacao_comercial",
                    "venda_imovel") or (tipo == "cessao_direitos" and subtipo == "imovel"):
            dados_objeto.update(pg_imovel.dados())
            if tipo in ("locacao_residencial", "locacao_comercial"):
                dados_objeto.update(pg_vistoria.dados())

        if tipo == "venda_veiculo" or (tipo == "cessao_direitos" and subtipo == "veiculo"):
            dados_objeto.update(pg_veiculo.dados())

        if tipo == "permuta":
            dados_objeto["bem_1"] = pg_bem1.dados()
            dados_objeto["bem_2"] = pg_bem2.dados()

        dados_objeto["subtipo"] = subtipo

        dados_negocio = pg_negocio.dados()
        testemunhas = pg_test.dados()

        pg_clausulas = self.page(_PG_CLAUSULAS)
        clausulas: list[dict] = pg_clausulas.dados() if pg_clausulas else []

        return {
            "tipo": tipo,
            "subtipo": subtipo,
            "data_contrato": data_contrato,
            "dados_objeto": dados_objeto,
            "dados_negocio": dados_negocio,
            "clausula_especial": None,
            "partes": partes,
            "clausulas": clausulas,
            "testemunhas": testemunhas,
        }
