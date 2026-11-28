from __future__ import annotations

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from atalaia.paths import get_assets_dir
from atalaia.ui.icon_loader import load_icon
from atalaia.modules.dashboard.ui.tela_dashboard import TelaDashboard
from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
from atalaia.modules.produtos.ui.tela_produtos import TelaProdutos
from atalaia.modules.produtos.ui.tela_historico import TelaHistoricoMovimentacao
from atalaia.modules.clientes.ui.tela_clientes import TelaClientes
from atalaia.modules.entrada_mercadorias.ui.tela_fornecedores import TelaFornecedores
from atalaia.modules.entrada_mercadorias.ui.tela_entradas import TelaEntradas
from atalaia.modules.financeiro.ui.tela_financeiro import TelaFinanceiro
from atalaia.modules.orcamentos.ui.tela_orcamentos import TelaOrcamentos
from atalaia.modules.relatorios.ui.tela_relatorios import TelaRelatorios
from atalaia.modules.servicos.ui.tela_servicos import TelaServicos
from atalaia.modules.contratos.ui.tela_contratos import TelaContratos
from atalaia.modules.configuracoes.ui.tela_configuracoes import TelaConfiguracoes
from atalaia.modules.configuracoes.service import inicializar_configs_padrao
from atalaia.modules.configuracoes.backup_service import agendar_backup_automatico

_ICONS = get_assets_dir() / "icons"

_SIDEBAR_QSS = """
    QWidget#Sidebar {
        background-color: #1e1e2e;
    }
    QWidget#Sidebar QPushButton {
        background: transparent;
        color: #ffffff;
        padding: 12px;
        text-align: left;
        border: none;
        border-left: 3px solid transparent;
        font-size: 13px;
    }
    QWidget#Sidebar QPushButton:hover {
        background: #2a2a3e;
    }
    QWidget#Sidebar QPushButton:checked {
        background: #313244;
        border-left: 3px solid #00B89A;
        font-weight: bold;
    }
"""

_MENU = [
    ("Dashboard",    "dashboard.svg"),
    ("PDV",          "pdv.svg"),
    ("Produtos",     "produtos.svg"),
    ("Clientes",     "clientes.svg"),
    ("Fornecedores", "fornecedor.svg"),
    ("Entradas",     "entrada.svg"),
    ("Financeiro",   "financeiro.svg"),
    ("Docs",         "config.svg"),
    ("Contratos",    "docs.svg"),
    ("Orçamentos",   "orcamento.svg"),
    ("Histórico",    "relatorios.svg"),
    ("Relatórios",   "relatorios.svg"),
]

_NOMES_PAGINA = ["Dashboard", "PDV", "Produtos", "Clientes", "Fornecedores",
                 "Entradas", "Financeiro", "Docs", "Contratos", "Orçamentos", "Histórico", "Relatórios", "Configurações"]


def _placeholder(texto: str) -> QLabel:
    lbl = QLabel(texto)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet("font-size: 22px; color: #888888;")
    return lbl


class MainWindow(QMainWindow):

    def __init__(self, usuario=None):
        super().__init__()
        self._usuario = usuario
        titulo = f"Atalaia — {usuario.nome}" if usuario else "Atalaia — Cyber e Papelaria"
        self.setWindowTitle(titulo)
        self.setMinimumSize(1024, 600)
        self.setStyleSheet(_SIDEBAR_QSS)
        self._nav_buttons: list[QPushButton] = []
        self._info_atualizacao: dict | None = None
        self._banner_update = self._criar_banner_atualizacao()

        self._setup_ui()
        self._navegar(0, self.btn_dashboard)

        try:
            inicializar_configs_padrao()
        except Exception:
            pass
        self._backup_timer = agendar_backup_automatico(QApplication.instance())
        QTimer.singleShot(2000, self._iniciar_verificacao_atualizacao)

    # ------------------------------------------------------------------
    # Construção da UI
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._banner_update)

        inner = QWidget()
        root = QHBoxLayout(inner)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._criar_sidebar())

        self._stack = QStackedWidget()
        self._criar_paginas()
        root.addWidget(self._stack)
        outer.addWidget(inner, 1)

    def _criar_banner_atualizacao(self) -> QWidget:
        banner = QWidget()
        banner.setObjectName("BannerUpdate")
        banner.setStyleSheet(
            "QWidget#BannerUpdate { background-color: #2d6a4f; }"
            "QLabel { color: #ffffff; font-size: 13px; }"
            "QPushButton { background: #52b788; color: #fff; border: none; padding: 4px 12px; border-radius: 4px; }"
            "QPushButton:hover { background: #74c69d; }"
        )
        lay = QHBoxLayout(banner)
        lay.setContentsMargins(12, 6, 12, 6)

        self._lbl_banner = QLabel()
        lay.addWidget(self._lbl_banner, 1)

        btn_atualizar = QPushButton("Atualizar agora")
        btn_atualizar.clicked.connect(self._on_clicar_atualizar)
        btn_ignorar = QPushButton("Ignorar")
        btn_ignorar.clicked.connect(lambda: banner.setVisible(False))
        lay.addWidget(btn_atualizar)
        lay.addWidget(btn_ignorar)

        banner.setVisible(False)
        return banner

    def _criar_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(200)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(0)

        for label, icon_file in _MENU:
            btn = self._criar_nav_btn(label, _ICONS / icon_file)
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        (
            self.btn_dashboard,
            self.btn_pdv,
            self.btn_produtos,
            self.btn_clientes,
            self.btn_fornecedores,
            self.btn_entradas,
            self.btn_financeiro,
            self.btn_docs,
            self.btn_contratos,
            self.btn_orcamentos,
            self.btn_historico,
            self.btn_relatorios,
        ) = self._nav_buttons

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #44445a; margin: 4px 0;")
        layout.addWidget(sep)

        self.btn_configuracoes = self._criar_nav_btn("Configurações", _ICONS / "config.svg")
        self._nav_buttons.append(self.btn_configuracoes)
        layout.addWidget(self.btn_configuracoes)

        layout.addStretch()

        self.btn_sair = QPushButton("  Sair")
        self.btn_sair.setIcon(load_icon(_ICONS / "desligar.svg"))
        self.btn_sair.setIconSize(QSize(24, 24))
        self.btn_sair.clicked.connect(self._confirmar_saida)
        layout.addWidget(self.btn_sair)

        return sidebar

    def _criar_nav_btn(self, label: str, icon_path: Path) -> QPushButton:
        idx = len(self._nav_buttons)
        btn = QPushButton(f"  {label}")
        btn.setIcon(load_icon(icon_path))
        btn.setIconSize(QSize(24, 24))
        btn.setCheckable(True)
        btn.setFlat(True)
        btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn.clicked.connect(lambda _checked, i=idx, b=btn: self._navegar(i, b))
        return btn

    def _criar_paginas(self) -> None:
        self._stack.addWidget(TelaDashboard())                                          # 0
        self._stack.addWidget(_placeholder("🖥️ PDV"))                                  # 1 placeholder (PDV abre fullscreen)
        self._stack.addWidget(TelaProdutos())                                           # 2
        self._stack.addWidget(TelaClientes())                                           # 3
        self._stack.addWidget(TelaFornecedores())                                       # 4
        self._stack.addWidget(TelaEntradas())                                           # 5
        self._stack.addWidget(TelaFinanceiro())                                          # 6
        self._stack.addWidget(TelaServicos())                                            # 7 — Docs
        self._stack.addWidget(TelaContratos())                                           # 8
        self._stack.addWidget(TelaOrcamentos())                                          # 9
        self._stack.addWidget(TelaHistoricoMovimentacao())                               # 10
        self._stack.addWidget(TelaRelatorios())                                          # 11
        self._stack.addWidget(TelaConfiguracoes())                                       # 12

    # ------------------------------------------------------------------
    # Navegação
    # ------------------------------------------------------------------

    def _navegar(self, index: int, btn: QPushButton) -> None:
        if index == 1:
            self._abrir_pdv()
            return
        for b in self._nav_buttons:
            b.setChecked(False)
        btn.setChecked(True)
        self._stack.setCurrentIndex(index)
        nome = _NOMES_PAGINA[index] if index < len(_NOMES_PAGINA) else ""
        self.statusBar().showMessage(nome)

    def _abrir_pdv(self) -> None:
        self._pdv_window = TelaPDV()
        self._pdv_window.closed.connect(lambda: self.btn_pdv.setChecked(False))
        self._pdv_window.showFullScreen()

    # ------------------------------------------------------------------
    # Verificação de caixa pendente
    # ------------------------------------------------------------------

    def _iniciar_verificacao_atualizacao(self) -> None:
        try:
            from atalaia.config_local import get_config_atualizacao
            cfg = get_config_atualizacao()
            if cfg.get("verificar_ao_iniciar", "true") != "true":
                return
            if not cfg.get("owner") or not cfg.get("repo"):
                return
            from atalaia.ui.update_checker import UpdateCheckerWorker
            self._update_worker = UpdateCheckerWorker()
            self._update_worker.atualizacao_disponivel.connect(self._on_atualizacao_disponivel)
            self._update_worker.start()
        except Exception:
            pass

    def _on_atualizacao_disponivel(self, info: dict) -> None:
        self._info_atualizacao = info
        self._lbl_banner.setText(
            f"Nova versao disponivel: {info['versao']}  —  {info['nome_arquivo']}"
        )
        self._banner_update.setVisible(True)

    def _on_clicar_atualizar(self) -> None:
        if not self._info_atualizacao:
            return
        info = self._info_atualizacao
        tamanho_mb = info["tamanho_bytes"] / 1024 / 1024
        resp = QMessageBox.question(
            self, "Atualizar Atalaia",
            f"Nova versao: {info['versao']}\n"
            f"Tamanho do download: {tamanho_mb:.1f} MB\n\n"
            f"O sistema sera fechado durante a instalacao.\n"
            f"Deseja continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return

        progresso = QProgressDialog("Baixando atualizacao...", "Cancelar", 0, 100, self)
        progresso.setWindowModality(Qt.WindowModality.WindowModal)
        progresso.show()

        def on_progresso(baixado: int, total: int) -> None:
            if total > 0:
                progresso.setValue(int(baixado / total * 100))
                QApplication.processEvents()

        try:
            from atalaia.utils.atualizacao import baixar_e_instalar
            baixar_e_instalar(info, callback_progresso=on_progresso)
        except Exception as e:
            progresso.close()
            QMessageBox.critical(self, "Erro na atualizacao", f"Nao foi possivel baixar a atualizacao.\n\nErro: {e}")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not getattr(self, "_verificacao_caixa_feita", False):
            self._verificacao_caixa_feita = True
            QTimer.singleShot(500, self._verificar_caixa_pendente)

    def _verificar_caixa_pendente(self) -> None:
        try:
            from atalaia.modules.financeiro.caixa_service import get_caixa_aberto_dia_anterior
            from atalaia.modules.financeiro.ui.tela_fechamento_caixa import TelaFechamentoCaixa
        except Exception:
            return

        try:
            caixa = get_caixa_aberto_dia_anterior()
        except Exception:
            return

        if not caixa:
            return

        self.setEnabled(False)
        QMessageBox.warning(
            self,
            "Caixa Não Fechado",
            f"O caixa do dia {caixa.aberto_em.strftime('%d/%m/%Y')} não foi fechado.\n\n"
            "É necessário fechar o caixa antes de continuar.\n"
            "A tela de fechamento será aberta agora.",
        )

        dlg = TelaFechamentoCaixa(caixa=caixa, forcado=True, parent=self)
        dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
        dlg.exec()

        # Verificar se ainda há caixa pendente (operador pode ter fechado o dialog)
        try:
            caixa_ainda_aberto = get_caixa_aberto_dia_anterior()
        except Exception:
            caixa_ainda_aberto = None

        if caixa_ainda_aberto:
            QTimer.singleShot(100, self._verificar_caixa_pendente)
        else:
            self.setEnabled(True)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_F11:
            self._abrir_pdv()
        else:
            super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Saída
    # ------------------------------------------------------------------

    def _confirmar_saida(self) -> None:
        resp = QMessageBox.question(
            self,
            "Sair",
            "Deseja fechar o Atalaia?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resp == QMessageBox.Yes:
            QApplication.quit()
