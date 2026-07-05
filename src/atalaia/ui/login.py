"""Fluxo de autenticação: cadastro inicial e login."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from atalaia.db.models.usuario import Usuario


def abrir_fluxo_autenticacao() -> Usuario | None:
    """
    Ponto de entrada da autenticação.
    Sem usuários → cadastro do primeiro admin.
    Com usuários → tela de login.
    """
    from atalaia.modules.usuarios.service import contar_usuarios
    if contar_usuarios() == 0:
        return _abrir_cadastro_inicial()
    return _abrir_login()


# ── Cadastro inicial ───────────────────────────────────────────────────────────

def _abrir_cadastro_inicial() -> Usuario | None:
    dlg = DialogoCadastroInicial()
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.usuario_criado
    return None


class DialogoCadastroInicial(QDialog):
    """Exibido apenas na primeira execução. Cria o usuário administrador."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Primeiro Acesso — Criar Usuário Administrador")
        self.setFixedSize(420, 300)
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self.usuario_criado: Usuario | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            "Bem-vindo ao Atalaia!\n\n"
            "Nenhum usuário foi encontrado.\n"
            "Crie o usuário administrador para continuar."
        )
        info.setWordWrap(True)
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info)

        form = QFormLayout()
        self._login = QLineEdit()
        self._login.setPlaceholderText("Nome de usuário para login")
        self._senha = QLineEdit()
        self._senha.setEchoMode(QLineEdit.EchoMode.Password)
        self._senha.setPlaceholderText("Senha (mínimo 4 caracteres)")
        self._confirmar = QLineEdit()
        self._confirmar.setEchoMode(QLineEdit.EchoMode.Password)
        self._confirmar.setPlaceholderText("Confirmar senha")
        form.addRow("Usuário:", self._login)
        form.addRow("Senha:", self._senha)
        form.addRow("Confirmar:", self._confirmar)
        layout.addLayout(form)

        self._btn_criar = QPushButton("Criar e Entrar")
        self._btn_criar.setStyleSheet(
            "background-color: #FF6600; color: white; font-weight: bold; padding: 8px;"
        )
        self._btn_criar.clicked.connect(self._criar)
        layout.addWidget(self._btn_criar)

        for campo in (self._login, self._senha, self._confirmar):
            campo.returnPressed.connect(self._criar)

    def _criar(self) -> None:
        login = self._login.text().strip()
        senha = self._senha.text()
        confirmar = self._confirmar.text()

        erros = []
        if not login:
            erros.append("Usuário obrigatório.")
        if len(senha) < 4:
            erros.append("Senha deve ter ao menos 4 caracteres.")
        if senha != confirmar:
            erros.append("As senhas não coincidem.")
        if erros:
            QMessageBox.warning(self, "Dados inválidos", "\n".join(erros))
            return

        from atalaia.modules.usuarios.service import criar_usuario
        try:
            self.usuario_criado = criar_usuario(login, senha)
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))
            return
        self.accept()


# ── Login ──────────────────────────────────────────────────────────────────────

def _abrir_login() -> Usuario | None:
    dlg = DialogoLogin()
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.usuario_autenticado
    return None


class DialogoLogin(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Atalaia — Login")
        self.setFixedSize(360, 270)
        self.usuario_autenticado: Usuario | None = None
        self._tentativas = 0
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        titulo = QLabel("ATALAIA")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 28px; font-weight: bold; color: #FF6600;")
        layout.addWidget(titulo)

        sub = QLabel("Cyber e Papelaria")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        layout.addWidget(sub)

        form = QFormLayout()
        self._login = QLineEdit()
        self._login.setPlaceholderText("Nome de usuário")
        self._senha = QLineEdit()
        self._senha.setEchoMode(QLineEdit.EchoMode.Password)
        self._senha.setPlaceholderText("Senha")
        form.addRow("Usuário:", self._login)
        form.addRow("Senha:", self._senha)
        layout.addLayout(form)

        self._lbl_erro = QLabel()
        self._lbl_erro.setStyleSheet("color: #FF4444;")
        self._lbl_erro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_erro.hide()
        layout.addWidget(self._lbl_erro)

        self._btn_entrar = QPushButton("Entrar")
        self._btn_entrar.setStyleSheet(
            "background-color: #FF6600; color: white; font-weight: bold; padding: 8px;"
        )
        self._btn_entrar.clicked.connect(self._autenticar)
        layout.addWidget(self._btn_entrar)

        self._login.returnPressed.connect(self._autenticar)
        self._senha.returnPressed.connect(self._autenticar)
        self._login.setFocus()

    def _autenticar(self) -> None:
        login = self._login.text().strip()
        senha = self._senha.text()

        if not login or not senha:
            self._lbl_erro.setText("Preencha usuário e senha.")
            self._lbl_erro.show()
            return

        from atalaia.modules.usuarios.service import autenticar
        usuario = autenticar(login, senha)
        if usuario:
            self.usuario_autenticado = usuario
            self.accept()
        else:
            self._tentativas += 1
            self._senha.clear()
            self._senha.setFocus()
            self._lbl_erro.setText(
                f"Usuário ou senha incorretos. (tentativa {self._tentativas})"
            )
            self._lbl_erro.show()
