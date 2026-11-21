from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTime
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from atalaia.config_local import ConfigLocal
from atalaia.modules.configuracoes import service as cfg_service
from atalaia.modules.configuracoes.backup_service import (
    gerar_backup,
    restaurar_backup,
    verificar_senha_programador,
)
from atalaia.modules.configuracoes.network_scanner import NetworkScanner

_IDX_SISTEMA = 5


# ─── Utilitários PIX ──────────────────────────────────────────────────────────

def _tlv(field_id: str, value: str) -> str:
    return f"{field_id}{len(value):02d}{value}"


def _crc16_ccitt(data: str) -> str:
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def _gerar_payload_pix(
    chave: str,
    nome: str,
    cidade: str,
    descricao: str = "",
) -> str:
    inner_26 = _tlv("00", "BR.GOV.BCB.PIX") + _tlv("01", chave)
    if descricao:
        inner_26 += _tlv("02", descricao[:72])

    payload = (
        _tlv("00", "01")
        + _tlv("26", inner_26)
        + _tlv("52", "0000")
        + _tlv("53", "986")
        + _tlv("59", nome[:25])
        + _tlv("60", cidade[:15])
        + _tlv("62", _tlv("05", "***"))
        + "6304"
    )
    return payload + _crc16_ccitt(payload)


# ─── TelaConfiguracoes ────────────────────────────────────────────────────────

class TelaConfiguracoes(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._cfg = ConfigLocal.instancia()
        self._aba_anterior = 0
        self._sistema_desbloqueada = False
        self._scanner: NetworkScanner | None = None
        self._build()
        self._carregar_todos()

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_empresa(), "🏢 Empresa")
        self.tabs.addTab(self._build_pix(), "💳 PIX")
        self.tabs.addTab(self._build_interface(), "🖥️ Interface")
        self.tabs.addTab(self._build_impressora(), "🖨️ Impressora ESC/POS")
        self.tabs.addTab(self._build_email(), "📧 E-mail")
        # Aba Sistema: QStackedWidget com página 0 = placeholder, página 1 = conteúdo real
        self._stack_sistema = QStackedWidget()
        self._stack_sistema.addWidget(self._build_sistema_placeholder())
        self._stack_sistema.addWidget(self._build_sistema())
        self.tabs.addTab(self._stack_sistema, "🔧 Sistema")
        self.tabs.addTab(self._build_clausulas(), "📋 Cláusulas")
        self.tabs.currentChanged.connect(self._on_aba_mudou)
        lay.addWidget(self.tabs)

    def _build_sistema_placeholder(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignCenter)
        lbl = QLabel("🔒  Área protegida por senha do programador")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-size: 16px; color: #666; margin-bottom: 16px;")
        btn = QPushButton("Autenticar")
        btn.setFixedWidth(160)
        btn.clicked.connect(self._autenticar_sistema)
        lay.addWidget(lbl)
        lay.addWidget(btn, alignment=Qt.AlignCenter)
        return w

    def _autenticar_sistema(self) -> None:
        senha, ok = QInputDialog.getText(
            self, "Acesso Restrito", "Senha do programador:",
            QLineEdit.Password,
        )
        if not ok:
            return
        if not verificar_senha_programador(senha):
            QMessageBox.warning(self, "Acesso negado", "Senha incorreta.")
            return
        self._sistema_desbloqueada = True
        self._stack_sistema.setCurrentIndex(1)

    def _on_aba_mudou(self, index: int) -> None:
        if index == _IDX_SISTEMA and not self._sistema_desbloqueada:
            # Garante que o placeholder está visível (nunca o conteúdo real)
            self._stack_sistema.setCurrentIndex(0)
        self._aba_anterior = index

    # ── Aba 1: Empresa ────────────────────────────────────────────────────────

    def _build_empresa(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.emp_nome = QLineEdit()
        self.emp_cnpj = QLineEdit()
        self.emp_endereco = QLineEdit()
        self.emp_telefone = QLineEdit()
        self.emp_email = QLineEdit()
        self.emp_site = QLineEdit()

        form.addRow("Nome da empresa *:", self.emp_nome)
        form.addRow("CNPJ:", self.emp_cnpj)
        form.addRow("Endereço:", self.emp_endereco)
        form.addRow("Telefone:", self.emp_telefone)
        form.addRow("E-mail:", self.emp_email)
        form.addRow("Site:", self.emp_site)
        lay.addLayout(form)

        # Logo
        grp_logo = QGroupBox("Logo")
        lay_logo = QHBoxLayout(grp_logo)
        self.emp_logo_path = QLineEdit()
        self.emp_logo_path.setReadOnly(True)
        btn_logo = QPushButton("Selecionar...")
        btn_logo.clicked.connect(self._selecionar_logo)
        self.emp_logo_preview = QLabel()
        self.emp_logo_preview.setFixedSize(200, 100)
        self.emp_logo_preview.setAlignment(Qt.AlignCenter)
        self.emp_logo_preview.setStyleSheet("border: 1px solid #ccc;")
        lay_logo.addWidget(self.emp_logo_path, 1)
        lay_logo.addWidget(btn_logo)
        lay_logo.addWidget(self.emp_logo_preview)
        lay.addWidget(grp_logo)

        btn_salvar = QPushButton("Salvar Dados da Empresa")
        btn_salvar.clicked.connect(self._salvar_empresa)
        lay.addWidget(btn_salvar)
        lay.addStretch()
        return w

    def _selecionar_logo(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Logo", "", "Imagens (*.png *.jpg *.jpeg *.svg)"
        )
        if path:
            self.emp_logo_path.setText(path)
            self._atualizar_preview_logo(path)

    def _atualizar_preview_logo(self, path: str) -> None:
        if path and Path(path).exists():
            px = QPixmap(path).scaled(200, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.emp_logo_preview.setPixmap(px)
        else:
            self.emp_logo_preview.clear()

    def _salvar_empresa(self) -> None:
        nome = self.emp_nome.text().strip()
        if not nome:
            QMessageBox.warning(self, "Campo obrigatório", "Nome da empresa é obrigatório.")
            return
        campos = {
            "nome_empresa": nome,
            "cnpj": self.emp_cnpj.text().strip(),
            "endereco": self.emp_endereco.text().strip(),
            "telefone": self.emp_telefone.text().strip(),
            "email": self.emp_email.text().strip(),
            "site": self.emp_site.text().strip(),
            "logo_path": self.emp_logo_path.text().strip(),
        }
        try:
            for k, v in campos.items():
                cfg_service.set_config(k, v)
            QMessageBox.information(self, "Salvo", "Dados da empresa salvos.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    # ── Aba 2: PIX ────────────────────────────────────────────────────────────

    def _build_pix(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.pix_tipo = QComboBox()
        self.pix_tipo.addItems(["CPF", "CNPJ", "Email", "Telefone", "Chave Aleatória"])
        self.pix_chave = QLineEdit()
        self.pix_nome = QLineEdit()
        self.pix_cidade = QLineEdit()
        self.pix_descricao = QLineEdit()

        form.addRow("Tipo de chave:", self.pix_tipo)
        form.addRow("Chave PIX:", self.pix_chave)
        form.addRow("Nome do Recebedor *:", self.pix_nome)
        form.addRow("Cidade *:", self.pix_cidade)
        form.addRow("Descrição (opcional):", self.pix_descricao)
        lay.addLayout(form)

        grp_prev = QGroupBox("Preview do Payload PIX (BR Code)")
        lay_prev = QVBoxLayout(grp_prev)
        self.pix_preview = QLabel("—")
        self.pix_preview.setWordWrap(True)
        self.pix_preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.pix_preview.setStyleSheet("font-family: monospace; font-size: 10px;")
        lay_prev.addWidget(self.pix_preview)
        lay.addWidget(grp_prev)

        for field in (self.pix_chave, self.pix_nome, self.pix_cidade, self.pix_descricao):
            field.textChanged.connect(self._atualizar_preview_pix)

        btn_salvar = QPushButton("Salvar PIX")
        btn_salvar.clicked.connect(self._salvar_pix)
        lay.addWidget(btn_salvar)
        lay.addStretch()
        return w

    def _atualizar_preview_pix(self) -> None:
        chave = self.pix_chave.text().strip()
        nome = self.pix_nome.text().strip()
        cidade = self.pix_cidade.text().strip()
        if chave and nome and cidade:
            try:
                payload = _gerar_payload_pix(chave, nome, cidade, self.pix_descricao.text().strip())
                self.pix_preview.setText(payload)
            except Exception as e:
                self.pix_preview.setText(f"Erro: {e}")
        else:
            self.pix_preview.setText("—")

    def _salvar_pix(self) -> None:
        nome = self.pix_nome.text().strip()
        cidade = self.pix_cidade.text().strip()
        if not nome or not cidade:
            QMessageBox.warning(self, "Campos obrigatórios", "Nome do Recebedor e Cidade são obrigatórios.")
            return
        campos = {
            "pix_tipo_chave": self.pix_tipo.currentText(),
            "pix_chave": self.pix_chave.text().strip(),
            "pix_nome_recebedor": nome,
            "pix_cidade": cidade,
            "pix_descricao": self.pix_descricao.text().strip(),
        }
        try:
            for k, v in campos.items():
                cfg_service.set_config(k, v)
            QMessageBox.information(self, "Salvo", "Configurações PIX salvas.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    # ── Aba 3: Interface ──────────────────────────────────────────────────────

    def _build_interface(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        # ── Grupo: Pasta de Documentos ────────────────────────────────────────
        grp_docs = QGroupBox("Pasta de Documentos")
        lay_docs = QVBoxLayout(grp_docs)

        lbl_docs = QLabel("Pasta raiz onde curriculos, recibos e contratos serão salvos")
        lbl_docs.setStyleSheet("color: #aaaacc; font-size: 11px;")
        lay_docs.addWidget(lbl_docs)

        row_pasta = QHBoxLayout()
        self.docs_pasta = QLineEdit()
        self.docs_pasta.setReadOnly(True)
        self.docs_pasta.setPlaceholderText("Nenhuma pasta configurada")
        btn_sel_docs = QPushButton("Selecionar Pasta")
        btn_sel_docs.clicked.connect(self._selecionar_pasta_docs)
        btn_criar = QPushButton("Verificar / Criar Estrutura")
        btn_criar.clicked.connect(self._verificar_criar_estrutura)
        row_pasta.addWidget(self.docs_pasta, 1)
        row_pasta.addWidget(btn_sel_docs)
        row_pasta.addWidget(btn_criar)
        lay_docs.addLayout(row_pasta)

        lay.addWidget(grp_docs)

        # ── Grupo: Tema Visual ────────────────────────────────────────────────
        from atalaia.utils.temas import TEMAS
        grp_tema = QGroupBox("Tema Visual")
        lay_tema = QVBoxLayout(grp_tema)

        row_tema = QHBoxLayout()
        row_tema.addWidget(QLabel("Tema:"))
        self.iface_tema = QComboBox()
        self.iface_tema.addItems(list(TEMAS.keys()))
        row_tema.addWidget(self.iface_tema)
        row_tema.addStretch()
        btn_aplicar_tema = QPushButton("Aplicar Tema")
        btn_aplicar_tema.clicked.connect(self._aplicar_tema)
        row_tema.addWidget(btn_aplicar_tema)
        lay_tema.addLayout(row_tema)

        self._preview_tema = QFrame()
        self._preview_tema.setFixedHeight(52)
        self._preview_tema.setFrameShape(QFrame.StyledPanel)
        self._lbl_prev_fundo = QLabel("Fundo")
        self._lbl_prev_dest  = QLabel("Destaque")
        self._lbl_prev_texto = QLabel("Texto")
        for lbl in (self._lbl_prev_fundo, self._lbl_prev_dest, self._lbl_prev_texto):
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setFixedHeight(40)
        row_prev = QHBoxLayout(self._preview_tema)
        row_prev.setContentsMargins(4, 4, 4, 4)
        row_prev.addWidget(self._lbl_prev_fundo)
        row_prev.addWidget(self._lbl_prev_dest)
        row_prev.addWidget(self._lbl_prev_texto)
        lay_tema.addWidget(self._preview_tema)
        lay.addWidget(grp_tema)

        self.iface_tema.currentTextChanged.connect(self._atualizar_preview_tema)

        form = QFormLayout()

        self.iface_fonte_geral = QSpinBox()
        self.iface_fonte_geral.setRange(8, 20)
        self.iface_fonte_pdv = QSpinBox()
        self.iface_fonte_pdv.setRange(10, 24)
        self.iface_fonte_titulo = QSpinBox()
        self.iface_fonte_titulo.setRange(10, 24)
        self.iface_altura_campo = QSpinBox()
        self.iface_altura_campo.setRange(24, 50)

        form.addRow("Fonte geral (px):", self.iface_fonte_geral)
        form.addRow("Fonte PDV (px):", self.iface_fonte_pdv)
        form.addRow("Fonte títulos (px):", self.iface_fonte_titulo)
        form.addRow("Altura mínima de campos (px):", self.iface_altura_campo)
        lay.addLayout(form)

        grp_prev = QGroupBox("Preview ao vivo")
        lay_prev = QVBoxLayout(grp_prev)
        self.iface_prev_label = QLabel("Texto de exemplo — Label")
        self.iface_prev_input = QLineEdit("Texto de exemplo — QLineEdit")
        lay_prev.addWidget(self.iface_prev_label)
        lay_prev.addWidget(self.iface_prev_input)
        lay.addWidget(grp_prev)

        for spin in (self.iface_fonte_geral, self.iface_fonte_pdv,
                     self.iface_fonte_titulo, self.iface_altura_campo):
            spin.valueChanged.connect(self._atualizar_preview_interface)

        btn_salvar = QPushButton("Salvar Interface")
        btn_salvar.clicked.connect(self._salvar_interface)
        lay.addWidget(btn_salvar)
        lay.addStretch()
        return w

    def _atualizar_preview_interface(self) -> None:
        f = self.iface_fonte_geral.value()
        h = self.iface_altura_campo.value()
        self.iface_prev_label.setStyleSheet(f"font-size: {f}px;")
        self.iface_prev_input.setStyleSheet(f"font-size: {f}px; min-height: {h}px;")

    def _atualizar_preview_tema(self, nome: str) -> None:
        from atalaia.utils.temas import get_tema
        t = get_tema(nome)
        self._preview_tema.setStyleSheet(
            f"background: {t['fundo_principal']}; border: 2px solid {t['destaque']};"
            f" border-radius: 4px;"
        )
        self._lbl_prev_fundo.setStyleSheet(
            f"background: {t['fundo_widget']}; color: {t['texto_secundario']};"
            f" border-radius: 3px; font-size: 11px;"
        )
        self._lbl_prev_dest.setStyleSheet(
            f"background: {t['destaque']}; color: white;"
            f" border-radius: 3px; font-size: 11px; font-weight: bold;"
        )
        self._lbl_prev_texto.setStyleSheet(
            f"background: {t['fundo_principal']}; color: {t['texto_principal']};"
            f" border: 1px solid {t['borda']}; border-radius: 3px; font-size: 11px;"
        )

    def _aplicar_tema(self) -> None:
        from atalaia.utils.temas import get_tema, gerar_stylesheet
        from atalaia.config_local import set_tema
        nome = self.iface_tema.currentText()
        set_tema(nome)
        QApplication.instance().setStyleSheet(gerar_stylesheet(get_tema(nome)))
        QMessageBox.information(
            self, "Tema Aplicado",
            "Tema aplicado com sucesso.\n"
            "Algumas mudanças podem requerer reiniciar o sistema.",
        )

    def _selecionar_pasta_docs(self) -> None:
        from atalaia.config_local import set_pasta_docs
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar Pasta de Documentos")
        if pasta:
            self.docs_pasta.setText(pasta)
            set_pasta_docs(pasta)

    def _verificar_criar_estrutura(self) -> None:
        from atalaia.config_local import get_pasta_docs
        from atalaia.utils.diretorios import verificar_estrutura, criar_estrutura

        pasta_raiz = get_pasta_docs()
        if pasta_raiz is None:
            QMessageBox.warning(self, "Pasta não configurada",
                                "Selecione uma pasta de documentos primeiro.")
            return

        status = verificar_estrutura(pasta_raiz)
        faltando = [k for k, ok in status.items() if not ok]

        if not faltando:
            QMessageBox.information(self, "Estrutura completa",
                                    "Estrutura já existe e está completa.")
            return

        ok, erros = criar_estrutura(pasta_raiz)
        if erros:
            QMessageBox.critical(self, "Erro ao criar estrutura",
                                 "Falha ao criar os diretórios:\n" + "\n".join(erros))
            return

        QMessageBox.information(
            self, "Estrutura criada",
            f"Criados {len(faltando)} diretório(s):\n" + "\n".join(faltando),
        )

    def _salvar_interface(self) -> None:
        self._cfg.set("interface", "fonte_tamanho_geral", str(self.iface_fonte_geral.value()))
        self._cfg.set("interface", "fonte_tamanho_pdv", str(self.iface_fonte_pdv.value()))
        self._cfg.set("interface", "fonte_tamanho_titulo", str(self.iface_fonte_titulo.value()))
        self._cfg.set("interface", "campo_altura_minima", str(self.iface_altura_campo.value()))
        self._cfg.save()
        QMessageBox.information(self, "Salvo", "Configurações de interface salvas.\nReinicie o sistema para aplicar.")

    # ── Aba 4: Impressora ─────────────────────────────────────────────────────

    def _build_impressora(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        # Modo de conexão
        self.imp_modo = QComboBox()
        self.imp_modo.addItem("Simulação (pré-visualização)",  "simulacao")
        self.imp_modo.addItem("USB",                           "usb")
        self.imp_modo.addItem("Serial (COM)",                  "serial")
        self.imp_modo.addItem("Rede (TCP/IP)",                 "network")
        self.imp_modo.addItem("Windows (impressora do SO)",    "win32")
        form.addRow("Modo de conexão:", self.imp_modo)

        # Largura
        self.imp_largura = QComboBox()
        self.imp_largura.addItem("48 colunas (papel 80mm)", "48")
        self.imp_largura.addItem("32 colunas (papel 58mm)", "32")
        form.addRow("Largura:", self.imp_largura)

        # Cortar papel
        self.imp_cortar = QCheckBox("Cortar papel ao final")
        self.imp_cortar.setChecked(True)
        form.addRow("", self.imp_cortar)

        lay.addLayout(form)

        # ── Painel USB ────────────────────────────────────────────────────────
        self._grp_usb = QGroupBox("USB")
        form_usb = QFormLayout(self._grp_usb)
        self.imp_vendor = QLineEdit()
        self.imp_vendor.setPlaceholderText("ex: 0x0416")
        self.imp_product = QLineEdit()
        self.imp_product.setPlaceholderText("ex: 0x0021")
        form_usb.addRow("Vendor ID:", self.imp_vendor)
        form_usb.addRow("Product ID:", self.imp_product)
        btn_detectar = QPushButton("🔍 Detectar impressoras USB")
        btn_detectar.clicked.connect(self._detectar_usb)
        form_usb.addRow("", btn_detectar)
        lay.addWidget(self._grp_usb)

        # ── Painel Serial ─────────────────────────────────────────────────────
        self._grp_serial = QGroupBox("Serial (COM)")
        form_ser = QFormLayout(self._grp_serial)
        self.imp_porta_com = QComboBox()
        self.imp_porta_com.addItems([f"COM{i}" for i in range(1, 21)])
        self.imp_baudrate = QComboBox()
        self.imp_baudrate.addItems(["9600", "19200", "38400", "57600", "115200"])
        form_ser.addRow("Porta COM:", self.imp_porta_com)
        form_ser.addRow("Baudrate:", self.imp_baudrate)
        lay.addWidget(self._grp_serial)

        # ── Painel Rede ───────────────────────────────────────────────────────
        self._grp_rede = QGroupBox("Rede (TCP/IP)")
        form_net = QFormLayout(self._grp_rede)
        self.imp_host = QLineEdit()
        self.imp_host.setPlaceholderText("ex: 192.168.1.100")
        self.imp_porta_tcp = QSpinBox()
        self.imp_porta_tcp.setRange(1, 65535)
        self.imp_porta_tcp.setValue(9100)
        form_net.addRow("IP da impressora:", self.imp_host)
        form_net.addRow("Porta TCP:", self.imp_porta_tcp)
        lay.addWidget(self._grp_rede)

        # ── Painel Win32 ──────────────────────────────────────────────────────
        self._grp_win32 = QGroupBox("Impressora Windows")
        form_win = QFormLayout(self._grp_win32)
        self.imp_nome_win32 = QLineEdit()
        self.imp_nome_win32.setPlaceholderText("Nome exato da impressora no Windows")
        form_win.addRow("Nome:", self.imp_nome_win32)
        lay.addWidget(self._grp_win32)

        # ── Botões ────────────────────────────────────────────────────────────
        row_btn = QHBoxLayout()
        btn_teste = QPushButton("🖨️ Imprimir Página de Teste")
        btn_teste.clicked.connect(self._imprimir_teste)
        btn_salvar = QPushButton("Salvar Impressora")
        btn_salvar.clicked.connect(self._salvar_impressora)
        row_btn.addWidget(btn_teste)
        row_btn.addWidget(btn_salvar)
        lay.addLayout(row_btn)
        lay.addStretch()

        self.imp_modo.currentIndexChanged.connect(self._atualizar_paineis_impressora)
        self._atualizar_paineis_impressora()
        return w

    def _atualizar_paineis_impressora(self) -> None:
        modo = self.imp_modo.currentData()
        self._grp_usb.setVisible(modo == "usb")
        self._grp_serial.setVisible(modo == "serial")
        self._grp_rede.setVisible(modo == "network")
        self._grp_win32.setVisible(modo == "win32")

    def _detectar_usb(self) -> None:
        try:
            import usb.core
            devs = list(usb.core.find(find_all=True))
            if not devs:
                QMessageBox.information(self, "USB", "Nenhum dispositivo USB encontrado.")
                return
            linhas = [f"VendorID=0x{d.idVendor:04X}  ProductID=0x{d.idProduct:04X}" for d in devs]
            QMessageBox.information(self, "Dispositivos USB", "\n".join(linhas))
        except Exception as e:
            QMessageBox.warning(self, "Erro USB", str(e))

    def _imprimir_teste(self) -> None:
        self._salvar_impressora()
        try:
            from atalaia.utils.impressora import imprimir_com_preview
            from atalaia.utils.cupom import imprimir_teste
            imprimir_com_preview(imprimir_teste)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    def _salvar_impressora(self) -> None:
        cfg = self._cfg
        cfg.set("impressora", "modo",            self.imp_modo.currentData())
        cfg.set("impressora", "largura_colunas", self.imp_largura.currentData())
        cfg.set("impressora", "cortar_papel",    "true" if self.imp_cortar.isChecked() else "false")
        cfg.set("impressora", "vendor_id",       self.imp_vendor.text().strip() or "0x0000")
        cfg.set("impressora", "product_id",      self.imp_product.text().strip() or "0x0000")
        cfg.set("impressora", "porta_com",       self.imp_porta_com.currentText())
        cfg.set("impressora", "baudrate",        self.imp_baudrate.currentText())
        cfg.set("impressora", "host_rede",       self.imp_host.text().strip())
        cfg.set("impressora", "porta_rede",      str(self.imp_porta_tcp.value()))
        cfg.set("impressora", "nome_win32",      self.imp_nome_win32.text().strip())
        cfg.save()
        QMessageBox.information(self, "Salvo", "Configurações de impressora salvas.")

    # ── Aba 5: E-mail ─────────────────────────────────────────────────────────

    def _build_email(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.email_smtp      = QLineEdit()
        self.email_smtp.setPlaceholderText("ex: smtp.gmail.com")
        self.email_porta     = QSpinBox()
        self.email_porta.setRange(1, 65535)
        self.email_porta.setValue(587)
        self.email_tls       = QCheckBox("Usar TLS (STARTTLS)")
        self.email_tls.setChecked(True)
        self.email_remetente = QLineEdit()
        self.email_remetente.setPlaceholderText("seu@email.com")
        self.email_nome      = QLineEdit()
        self.email_nome.setPlaceholderText("ex: Papelaria Alfa")
        self.email_senha     = QLineEdit()
        self.email_senha.setEchoMode(QLineEdit.Password)
        self.email_senha.setPlaceholderText("Senha ou senha de aplicativo")

        form.addRow("Servidor SMTP:", self.email_smtp)
        form.addRow("Porta:", self.email_porta)
        form.addRow("", self.email_tls)
        form.addRow("E-mail remetente:", self.email_remetente)
        form.addRow("Nome exibido:", self.email_nome)
        form.addRow("Senha:", self.email_senha)
        lay.addLayout(form)

        grp_atalho = QGroupBox("Atalhos de preenchimento")
        lay_atalho = QHBoxLayout(grp_atalho)
        btn_gmail = QPushButton("Usar Gmail")
        btn_gmail.clicked.connect(lambda: self._preencher_smtp("smtp.gmail.com", 587, True))
        btn_hotmail = QPushButton("Usar Hotmail / Outlook")
        btn_hotmail.clicked.connect(lambda: self._preencher_smtp("smtp.office365.com", 587, True))
        lay_atalho.addWidget(btn_gmail)
        lay_atalho.addWidget(btn_hotmail)
        lay_atalho.addStretch()
        lay.addWidget(grp_atalho)

        row_btns = QHBoxLayout()
        btn_testar  = QPushButton("Testar Conexão")
        btn_testar.clicked.connect(self._testar_conexao_email)
        btn_salvar  = QPushButton("Salvar E-mail")
        btn_salvar.clicked.connect(self._salvar_email)
        row_btns.addWidget(btn_testar)
        row_btns.addWidget(btn_salvar)
        lay.addLayout(row_btns)
        lay.addStretch()
        return w

    def _preencher_smtp(self, smtp: str, porta: int, tls: bool) -> None:
        self.email_smtp.setText(smtp)
        self.email_porta.setValue(porta)
        self.email_tls.setChecked(tls)

    def _salvar_email(self) -> None:
        from atalaia.utils.email_sender import salvar_config_email, salvar_senha_email
        smtp      = self.email_smtp.text().strip()
        remetente = self.email_remetente.text().strip()
        if not smtp or not remetente:
            QMessageBox.warning(self, "Campos obrigatórios",
                                "Servidor SMTP e E-mail remetente são obrigatórios.")
            return
        salvar_config_email(
            smtp=smtp,
            porta=self.email_porta.value(),
            tls=self.email_tls.isChecked(),
            remetente=remetente,
            nome=self.email_nome.text().strip(),
        )
        senha = self.email_senha.text()
        if senha:
            salvar_senha_email(remetente, senha)
            self.email_senha.clear()
        QMessageBox.information(self, "Salvo", "Configurações de e-mail salvas.")

    def _testar_conexao_email(self) -> None:
        import smtplib
        smtp      = self.email_smtp.text().strip()
        porta     = self.email_porta.value()
        tls       = self.email_tls.isChecked()
        remetente = self.email_remetente.text().strip()
        senha     = self.email_senha.text()

        if not smtp or not remetente or not senha:
            QMessageBox.warning(self, "Dados incompletos",
                                "Preencha SMTP, e-mail remetente e senha antes de testar.")
            return
        try:
            if tls:
                conn = smtplib.SMTP(smtp, porta, timeout=10)
                conn.starttls()
            else:
                conn = smtplib.SMTP_SSL(smtp, porta, timeout=10)
            conn.login(remetente, senha)
            conn.quit()
            QMessageBox.information(self, "Conexão OK", "Autenticação SMTP bem-sucedida.")
        except Exception as e:
            QMessageBox.critical(self, "Falha na conexão", str(e))

    def _carregar_email(self) -> None:
        cfg = self._cfg
        self.email_smtp.setText(cfg.get("email", "smtp", ""))
        porta_str = cfg.get("email", "porta", "587")
        self.email_porta.setValue(int(porta_str) if porta_str.isdigit() else 587)
        self.email_tls.setChecked(cfg.get("email", "tls", "true").lower() == "true")
        self.email_remetente.setText(cfg.get("email", "remetente", ""))
        self.email_nome.setText(cfg.get("email", "nome", ""))

    # ── Aba 6: Sistema (protegida) ────────────────────────────────────────────

    def _build_sistema(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        conteudo = QWidget()
        lay = QVBoxLayout(conteudo)
        lay.setSpacing(16)
        lay.setContentsMargins(16, 16, 16, 16)

        # ── Grupo: Conexão com Banco ──────────────────────────────────────────
        grp_banco = QGroupBox("Conexão com Banco")
        lay_banco = QVBoxLayout(grp_banco)

        form_banco = QFormLayout()
        form_banco.setVerticalSpacing(12)
        form_banco.setHorizontalSpacing(16)
        form_banco.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.sis_host = QLineEdit()
        self.sis_host.setMinimumHeight(28)
        self.sis_porta = QSpinBox()
        self.sis_porta.setRange(1, 65535)
        self.sis_porta.setValue(3306)
        self.sis_porta.setMinimumHeight(28)
        self.sis_usuario = QLineEdit()
        self.sis_usuario.setMinimumHeight(28)
        self.sis_senha_banco = QLineEdit()
        self.sis_senha_banco.setEchoMode(QLineEdit.Password)
        self.sis_senha_banco.setMinimumHeight(28)

        form_banco.addRow("Host:", self.sis_host)
        form_banco.addRow("Porta:", self.sis_porta)
        form_banco.addRow("Usuário:", self.sis_usuario)
        form_banco.addRow("Senha:", self.sis_senha_banco)
        lay_banco.addLayout(form_banco)

        self._sis_lista_ips = QListWidget()
        self._sis_lista_ips.setMaximumHeight(100)
        self._sis_lista_ips.itemDoubleClicked.connect(
            lambda item: self.sis_host.setText(item.text())
        )
        lay_banco.addWidget(QLabel("Servidores encontrados (duplo clique para preencher Host):"))
        lay_banco.addWidget(self._sis_lista_ips)

        row_banco = QHBoxLayout()
        btn_scan = QPushButton("Buscar Servidores na Rede")
        btn_scan.clicked.connect(self._buscar_servidores)
        btn_testar_conn = QPushButton("Testar Conexão")
        btn_testar_conn.clicked.connect(self._testar_conexao_banco)
        btn_salvar_conn = QPushButton("Salvar Conexão")
        btn_salvar_conn.clicked.connect(self._salvar_conexao)
        row_banco.addWidget(btn_scan)
        row_banco.addWidget(btn_testar_conn)
        row_banco.addWidget(btn_salvar_conn)
        lay_banco.addLayout(row_banco)
        lay.addWidget(grp_banco)

        # ── Grupo: Backup ─────────────────────────────────────────────────────
        grp_backup = QGroupBox("Backup")
        lay_backup = QVBoxLayout(grp_backup)

        form_backup = QFormLayout()
        form_backup.setVerticalSpacing(12)
        form_backup.setHorizontalSpacing(16)
        form_backup.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.sis_pasta_backup = QLineEdit()
        self.sis_pasta_backup.setReadOnly(True)
        self.sis_pasta_backup.setMinimumHeight(28)
        btn_pasta = QPushButton("Selecionar...")
        btn_pasta.clicked.connect(self._selecionar_pasta_backup)
        row_pasta = QHBoxLayout()
        row_pasta.addWidget(self.sis_pasta_backup, 1)
        row_pasta.addWidget(btn_pasta)

        self.sis_backup_auto = QCheckBox("Backup automático")
        self.sis_horario_backup = QTimeEdit(QTime(18, 0))
        self.sis_horario_backup.setDisplayFormat("HH:mm")
        self.sis_horario_backup.setMinimumHeight(28)

        form_backup.addRow("Pasta destino:", row_pasta)
        form_backup.addRow("", self.sis_backup_auto)
        form_backup.addRow("Horário:", self.sis_horario_backup)
        lay_backup.addLayout(form_backup)

        self.sis_lista_backups = QListWidget()
        self.sis_lista_backups.setMaximumHeight(100)
        lay_backup.addWidget(QLabel("Últimos backups:"))
        lay_backup.addWidget(self.sis_lista_backups)

        row_bk = QHBoxLayout()
        btn_backup_agora = QPushButton("Fazer Backup Agora")
        btn_backup_agora.clicked.connect(self._fazer_backup)
        btn_restaurar = QPushButton("Restaurar Backup")
        btn_restaurar.setStyleSheet("background-color: #c0392b; color: white;")
        btn_restaurar.clicked.connect(self._restaurar_backup)
        btn_salvar_backup = QPushButton("Salvar Config. Backup")
        btn_salvar_backup.clicked.connect(self._salvar_backup_config)
        row_bk.addWidget(btn_backup_agora)
        row_bk.addWidget(btn_restaurar)
        row_bk.addWidget(btn_salvar_backup)
        lay_backup.addLayout(row_bk)
        lay.addWidget(grp_backup)

        # ── Grupo: Parâmetros do Sistema ──────────────────────────────────────
        grp_params = QGroupBox("Parâmetros do Sistema")
        lay_params_v = QVBoxLayout(grp_params)

        form_params = QFormLayout()
        form_params.setVerticalSpacing(12)
        form_params.setHorizontalSpacing(16)
        form_params.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.sis_validade_orc = QSpinBox()
        self.sis_validade_orc.setRange(1, 365)
        self.sis_validade_orc.setValue(10)
        self.sis_validade_orc.setMinimumHeight(28)
        self.sis_desconto_max = QSpinBox()
        self.sis_desconto_max.setRange(0, 100)
        self.sis_desconto_max.setValue(100)
        self.sis_desconto_max.setMinimumHeight(28)
        self.sis_caixa_individual = QCheckBox("Caixa individual por PC")

        form_params.addRow("Validade padrão orçamento (dias):", self.sis_validade_orc)
        form_params.addRow("Desconto máximo global (%):", self.sis_desconto_max)
        form_params.addRow("", self.sis_caixa_individual)
        lay_params_v.addLayout(form_params)

        btn_salvar_params = QPushButton("Salvar Parâmetros")
        btn_salvar_params.clicked.connect(self._salvar_params)
        lay_params_v.addWidget(btn_salvar_params)
        lay.addWidget(grp_params)

        # ── Grupo: Atualização Automática ─────────────────────────────────────
        grp_atu = QGroupBox("Atualização Automática")
        lay_atu = QVBoxLayout(grp_atu)

        form_atu = QFormLayout()
        form_atu.setVerticalSpacing(12)
        form_atu.setHorizontalSpacing(16)
        form_atu.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form_atu.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.sis_atu_owner = QLineEdit()
        self.sis_atu_owner.setPlaceholderText("ex: meuusuario")
        self.sis_atu_owner.setMinimumHeight(28)
        self.sis_atu_repo = QLineEdit()
        self.sis_atu_repo.setPlaceholderText("ex: atalaia")
        self.sis_atu_repo.setMinimumHeight(28)
        self.sis_atu_token = QLineEdit()
        self.sis_atu_token.setEchoMode(QLineEdit.Password)
        self.sis_atu_token.setPlaceholderText("Opcional — somente para repositório privado")
        self.sis_atu_token.setMinimumHeight(28)
        self.sis_atu_verificar = QCheckBox("Verificar atualizações ao iniciar")
        self.sis_atu_verificar.setChecked(True)

        form_atu.addRow("Owner do GitHub:", self.sis_atu_owner)
        form_atu.addRow("Nome do repositório:", self.sis_atu_repo)
        form_atu.addRow("Token (opcional):", self.sis_atu_token)
        form_atu.addRow("", self.sis_atu_verificar)
        lay_atu.addLayout(form_atu)

        try:
            from atalaia.version import __version__
            lbl_versao = QLabel(f"Versão atual: {__version__}")
        except Exception:
            lbl_versao = QLabel("Versão atual: —")
        lbl_versao.setStyleSheet("color: #888; font-size: 11px;")
        lay_atu.addWidget(lbl_versao)

        row_atu = QHBoxLayout()
        btn_verificar_agora = QPushButton("🔍 Verificar Agora")
        btn_verificar_agora.clicked.connect(self._verificar_atualizacao_agora)
        btn_salvar_atu = QPushButton("Salvar")
        btn_salvar_atu.clicked.connect(self._salvar_atualizacao)
        row_atu.addWidget(btn_verificar_agora)
        row_atu.addWidget(btn_salvar_atu)
        row_atu.addStretch()
        lay_atu.addLayout(row_atu)
        lay.addWidget(grp_atu)

        lay.addStretch()
        scroll.setWidget(conteudo)
        return scroll

    def _buscar_servidores(self) -> None:
        dlg = QProgressDialog("Varrendo rede...", "Cancelar", 0, 0, self)
        dlg.setWindowModality(Qt.WindowModal)
        dlg.show()

        self._scanner = NetworkScanner(timeout=0.5, parent=self)

        def _on_resultado(ips: list[str]) -> None:
            dlg.close()
            self._sis_lista_ips.clear()
            if ips:
                self._sis_lista_ips.addItems(ips)
            else:
                self._sis_lista_ips.addItem("Nenhum servidor MySQL encontrado.")

        self._scanner.resultado.connect(_on_resultado)
        dlg.canceled.connect(self._scanner.quit)
        self._scanner.start()

    def _testar_conexao_banco(self) -> None:
        host = self.sis_host.text().strip()
        porta = self.sis_porta.value()
        usuario = self.sis_usuario.text().strip()
        senha = self.sis_senha_banco.text()
        db_name = ""
        try:
            from atalaia import config as db_config
            db_name = db_config.DB_NAME or ""
        except Exception:
            pass
        try:
            import mysql.connector
            conn = mysql.connector.connect(
                host=host, port=porta, user=usuario, password=senha, database=db_name
            )
            conn.close()
            QMessageBox.information(self, "Conexão OK", f"Conectado com sucesso a {host}:{porta}.")
        except Exception as e:
            QMessageBox.critical(self, "Falha na conexão", str(e))

    def _salvar_conexao(self) -> None:
        self._cfg.set("banco", "host", self.sis_host.text().strip())
        self._cfg.set("banco", "porta", str(self.sis_porta.value()))
        self._cfg.set("banco", "usuario", self.sis_usuario.text().strip())
        self._cfg.set("banco", "senha", self.sis_senha_banco.text())
        self._cfg.save()
        QMessageBox.information(self, "Salvo", "Configurações de conexão salvas.\nReinicie o sistema para aplicar.")

    def _selecionar_pasta_backup(self) -> None:
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar Pasta de Backup")
        if pasta:
            self.sis_pasta_backup.setText(pasta)

    def _fazer_backup(self) -> None:
        self._cfg.set("backup", "pasta_destino", self.sis_pasta_backup.text().strip())
        self._cfg.save()
        try:
            caminho = gerar_backup()
            self._atualizar_lista_backups()
            QMessageBox.information(self, "Backup concluído", f"Arquivo gerado:\n{caminho}")
        except Exception as e:
            QMessageBox.critical(self, "Erro no backup", str(e))

    def _restaurar_backup(self) -> None:
        senha, ok = QInputDialog.getText(
            self, "Confirmação", "Senha do programador:", QLineEdit.Password
        )
        if not ok or not verificar_senha_programador(senha):
            if ok:
                QMessageBox.warning(self, "Acesso negado", "Senha incorreta.")
            return

        caminho, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Backup", "", "Backup ZIP (*.zip)"
        )
        if not caminho:
            return

        resp = QMessageBox.warning(
            self, "ATENÇÃO",
            "Esta operação sobrescreve o banco de dados atual com o backup selecionado.\n"
            "Todos os dados atuais serão perdidos.\n\nDeseja continuar?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if resp != QMessageBox.Yes:
            return

        try:
            restaurar_backup(caminho, senha)
            QMessageBox.information(self, "Restaurado", "Backup restaurado com sucesso.")
        except Exception as e:
            QMessageBox.critical(self, "Erro na restauração", str(e))

    def _salvar_backup_config(self) -> None:
        self._cfg.set("backup", "pasta_destino", self.sis_pasta_backup.text().strip())
        self._cfg.set("backup", "backup_automatico", "true" if self.sis_backup_auto.isChecked() else "false")
        t = self.sis_horario_backup.time()
        self._cfg.set("backup", "horario_automatico", f"{t.hour():02d}:{t.minute():02d}")
        self._cfg.save()
        QMessageBox.information(self, "Salvo", "Configurações de backup salvas.")

    def _atualizar_lista_backups(self) -> None:
        self.sis_lista_backups.clear()
        pasta = self.sis_pasta_backup.text().strip()
        if not pasta or not Path(pasta).exists():
            return
        backups = sorted(Path(pasta).glob("atalaia_backup_*.sql.zip"), reverse=True)[:5]
        for b in backups:
            size_kb = b.stat().st_size // 1024
            self.sis_lista_backups.addItem(f"{b.name}  ({size_kb} KB)")

    def _salvar_params(self) -> None:
        try:
            cfg_service.set_config("validade_orcamento_dias", str(self.sis_validade_orc.value()))
            cfg_service.set_config("desconto_maximo_global", str(self.sis_desconto_max.value()))
            cfg_service.set_config("caixa_individual", "true" if self.sis_caixa_individual.isChecked() else "false")
            QMessageBox.information(self, "Salvo", "Parâmetros do sistema salvos.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    # ── Aba 7: Cláusulas ──────────────────────────────────────────────────────

    def _build_clausulas(self) -> QWidget:
        from atalaia.modules.contratos.ui.tela_clausulas import TelaClausulas
        self._tela_clausulas = TelaClausulas()
        return self._tela_clausulas

    def _salvar_atualizacao(self) -> None:
        cfg = self._cfg
        cfg.set("atualizacao", "owner", self.sis_atu_owner.text().strip())
        cfg.set("atualizacao", "repo", self.sis_atu_repo.text().strip())
        cfg.set("atualizacao", "token", self.sis_atu_token.text().strip())
        cfg.set("atualizacao", "verificar_ao_iniciar",
                "true" if self.sis_atu_verificar.isChecked() else "false")
        cfg.save()
        QMessageBox.information(self, "Salvo", "Configurações de atualização salvas.")

    def _verificar_atualizacao_agora(self) -> None:
        self._salvar_atualizacao()
        try:
            from atalaia.utils.atualizacao import verificar_atualizacao
            info = verificar_atualizacao()
            if info:
                QMessageBox.information(
                    self, "Atualização Disponível",
                    f"Nova versão disponível: {info['versao']}\n"
                    f"Arquivo: {info['nome_arquivo']}\n\n"
                    f"Acesse a tela principal para instalar.",
                )
            else:
                QMessageBox.information(self, "Sem Atualizações",
                                        "O sistema já está na versão mais recente.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    # ── Carregamento inicial ──────────────────────────────────────────────────

    def _carregar_todos(self) -> None:
        self._carregar_empresa()
        self._carregar_pix()
        self._carregar_interface()
        self._carregar_impressora()
        self._carregar_email()
        self._carregar_sistema()

    def _carregar_empresa(self) -> None:
        try:
            dados = cfg_service.get_configs_empresa()
            self.emp_nome.setText(dados.get("nome_empresa", ""))
            self.emp_cnpj.setText(dados.get("cnpj", ""))
            self.emp_endereco.setText(dados.get("endereco", ""))
            self.emp_telefone.setText(dados.get("telefone", ""))
            self.emp_email.setText(dados.get("email", ""))
            self.emp_site.setText(dados.get("site", ""))
            logo = dados.get("logo_path", "")
            self.emp_logo_path.setText(logo)
            self._atualizar_preview_logo(logo)
        except Exception:
            pass

    def _carregar_pix(self) -> None:
        try:
            dados = cfg_service.get_configs_pix()
            tipo = dados.get("pix_tipo_chave", "")
            idx = self.pix_tipo.findText(tipo)
            if idx >= 0:
                self.pix_tipo.setCurrentIndex(idx)
            self.pix_chave.setText(dados.get("pix_chave", ""))
            self.pix_nome.setText(dados.get("pix_nome_recebedor", ""))
            self.pix_cidade.setText(dados.get("pix_cidade", ""))
            self.pix_descricao.setText(dados.get("pix_descricao", ""))
        except Exception:
            pass

    def _carregar_interface(self) -> None:
        from atalaia.config_local import get_pasta_docs, get_tema_atual
        pasta = get_pasta_docs()
        self.docs_pasta.setText(str(pasta) if pasta else "")

        cfg = self._cfg
        self.iface_fonte_geral.setValue(int(cfg.get("interface", "fonte_tamanho_geral", "11")))
        self.iface_fonte_pdv.setValue(int(cfg.get("interface", "fonte_tamanho_pdv", "14")))
        self.iface_fonte_titulo.setValue(int(cfg.get("interface", "fonte_tamanho_titulo", "16")))
        self.iface_altura_campo.setValue(int(cfg.get("interface", "campo_altura_minima", "30")))

        tema_atual = get_tema_atual()
        idx = self.iface_tema.findText(tema_atual)
        if idx >= 0:
            self.iface_tema.setCurrentIndex(idx)
        self._atualizar_preview_tema(self.iface_tema.currentText())

    def _carregar_impressora(self) -> None:
        cfg = self._cfg
        modo = cfg.get("impressora", "modo", "simulacao")
        idx = self.imp_modo.findData(modo)
        if idx >= 0:
            self.imp_modo.setCurrentIndex(idx)

        largura = cfg.get("impressora", "largura_colunas", "48")
        idx_l = self.imp_largura.findData(largura)
        if idx_l >= 0:
            self.imp_largura.setCurrentIndex(idx_l)

        self.imp_cortar.setChecked(cfg.get("impressora", "cortar_papel", "true").lower() == "true")
        self.imp_vendor.setText(cfg.get("impressora", "vendor_id", "0x0000"))
        self.imp_product.setText(cfg.get("impressora", "product_id", "0x0000"))

        porta_com = cfg.get("impressora", "porta_com", "COM1")
        idx_c = self.imp_porta_com.findText(porta_com)
        if idx_c >= 0:
            self.imp_porta_com.setCurrentIndex(idx_c)

        baud = cfg.get("impressora", "baudrate", "9600")
        idx_b = self.imp_baudrate.findText(baud)
        if idx_b >= 0:
            self.imp_baudrate.setCurrentIndex(idx_b)

        self.imp_host.setText(cfg.get("impressora", "host_rede", "192.168.1.100"))
        try:
            self.imp_porta_tcp.setValue(int(cfg.get("impressora", "porta_rede", "9100")))
        except ValueError:
            self.imp_porta_tcp.setValue(9100)
        self.imp_nome_win32.setText(cfg.get("impressora", "nome_win32", ""))
        self._atualizar_paineis_impressora()

    def _carregar_sistema(self) -> None:
        cfg = self._cfg
        self.sis_host.setText(cfg.get("banco", "host", "localhost"))
        self.sis_porta.setValue(int(cfg.get("banco", "porta", "3306")))
        self.sis_usuario.setText(cfg.get("banco", "usuario", ""))
        self.sis_senha_banco.setText(cfg.get("banco", "senha", ""))

        pasta = cfg.get("backup", "pasta_destino", "")
        self.sis_pasta_backup.setText(pasta)
        self.sis_backup_auto.setChecked(cfg.get("backup", "backup_automatico", "true").lower() == "true")
        horario = cfg.get("backup", "horario_automatico", "18:00")
        try:
            h, m = (int(x) for x in horario.split(":"))
            self.sis_horario_backup.setTime(QTime(h, m))
        except Exception:
            self.sis_horario_backup.setTime(QTime(18, 0))

        self._atualizar_lista_backups()

        try:
            dados = cfg_service.get_configs_sistema()
            self.sis_validade_orc.setValue(int(dados.get("validade_orcamento_dias", "10")))
            self.sis_desconto_max.setValue(int(dados.get("desconto_maximo_global", "100")))
            self.sis_caixa_individual.setChecked(dados.get("caixa_individual", "false").lower() == "true")
        except Exception:
            pass

        self.sis_atu_owner.setText(cfg.get("atualizacao", "owner", ""))
        self.sis_atu_repo.setText(cfg.get("atualizacao", "repo", ""))
        self.sis_atu_verificar.setChecked(
            cfg.get("atualizacao", "verificar_ao_iniciar", "true").lower() == "true"
        )
