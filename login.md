# PROMPT — Splash Screen + Autenticação/Login

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição:
- `src/atalaia/main.py`
- `src/atalaia/ui/main_window.py`
- `src/atalaia/models.py` ou onde `Usuario` está definido
- `src/atalaia/config_local.py`

O model `Usuario` já existe com hash bcrypt. Este prompt implementa:
1. Splash screen durante inicialização
2. Seed do primeiro usuário admin se tabela vazia
3. Tela de login simples

---

## PARTE 1 — Splash Screen

Criar `src/atalaia/ui/splash.py` com `AtalaiaSplash`.

### Comportamento
- Exibida durante o carregamento inicial (conexão com banco, verificação de migrations)
- Mostra progresso via mensagens de texto (sem barra de progresso animada — simples e confiável)
- Fechada automaticamente ao terminar o carregamento

### Implementação

```python
from PySide6.QtWidgets import QSplashScreen, QApplication
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont
from PySide6.QtCore import Qt


def criar_splash_pixmap(largura: int = 480, altura: int = 280) -> QPixmap:
    """
    Gera o pixmap da splash screen.
    Se existir src/atalaia/assets/logo.png, usa ela.
    Caso contrário, gera um placeholder com o nome do sistema.
    """
    from pathlib import Path
    logo_path = Path(__file__).parent.parent / "assets" / "logo.png"

    if logo_path.exists():
        pixmap = QPixmap(str(logo_path)).scaled(
            largura, altura,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        return pixmap

    # Placeholder: fundo escuro com nome do sistema
    pixmap = QPixmap(largura, altura)
    pixmap.fill(QColor("#1a1a2e"))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Nome principal
    fonte_titulo = QFont("Arial", 36, QFont.Weight.Bold)
    painter.setFont(fonte_titulo)
    painter.setPen(QColor("#FF6600"))
    painter.drawText(
        pixmap.rect(), Qt.AlignmentFlag.AlignCenter,
        "ATALAIA"
    )

    # Subtítulo
    fonte_sub = QFont("Arial", 12)
    painter.setFont(fonte_sub)
    painter.setPen(QColor("#aaaaaa"))
    from PySide6.QtCore import QRect
    painter.drawText(
        QRect(0, altura // 2 + 30, largura, 30),
        Qt.AlignmentFlag.AlignCenter,
        "Cyber e Papelaria"
    )

    painter.end()
    return pixmap


class AtalaiaSplash(QSplashScreen):
    def __init__(self):
        super().__init__(criar_splash_pixmap())
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)

    def mensagem(self, texto: str) -> None:
        """Exibe mensagem de progresso na splash."""
        self.showMessage(
            texto,
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            QColor("#ffffff"),
        )
        QApplication.processEvents()
```

### Uso em `main.py`

```python
def main():
    app = QApplication(sys.argv)

    # Splash screen
    from atalaia.ui.splash import AtalaiaSplash
    splash = AtalaiaSplash()
    splash.show()
    QApplication.processEvents()

    # Carregamento
    splash.mensagem("Conectando ao banco de dados...")
    # ... inicializar conexão ...

    splash.mensagem("Verificando estrutura do banco...")
    # ... checar migrations ...

    splash.mensagem("Carregando configurações...")
    # ... carregar config.ini ...

    splash.mensagem("Pronto.")
    QApplication.processEvents()

    splash.close()  # fechar ANTES de abrir login

    # Verificar usuários e abrir login ou cadastro inicial
    from atalaia.ui.login import abrir_fluxo_autenticacao
    usuario_autenticado = abrir_fluxo_autenticacao()
    if not usuario_autenticado:
        sys.exit(0)  # usuário fechou sem logar

    # Abrir sistema principal
    window = MainWindow(usuario=usuario_autenticado)
    window.show()
    sys.exit(app.exec())
```

---

## PARTE 2 — Service de autenticação

Em `src/atalaia/modules/usuarios/service.py` (criar se não existir):

```python
import bcrypt
from sqlalchemy import select, func
from atalaia.database import get_session
# Importar o model Usuario existente — verificar o caminho real antes de importar


def contar_usuarios() -> int:
    """Retorna quantos usuários existem na tabela."""
    with get_session() as session:
        stmt = select(func.count()).select_from(Usuario)
        return session.execute(stmt).scalar_one()


def criar_usuario(nome: str, senha: str) -> Usuario:
    """
    Cria um novo usuário com senha hasheada via bcrypt.
    Usa bcrypt diretamente (não passlib).
    """
    senha_hash = bcrypt.hashpw(
        senha.encode("utf-8"),
        bcrypt.gensalt(rounds=12)
    ).decode("utf-8")

    with get_session() as session:
        usuario = Usuario(nome=nome, senha_hash=senha_hash, ativo=True)
        session.add(usuario)
        session.commit()
        session.refresh(usuario)
        session.expunge(usuario)
        return usuario


def autenticar(nome: str, senha: str) -> Usuario | None:
    """
    Verifica nome e senha. Retorna Usuario se válido, None se inválido.
    Nunca lança exceção por credencial errada.
    """
    with get_session() as session:
        stmt = (
            select(Usuario)
            .where(Usuario.nome == nome)
            .where(Usuario.ativo == True)
        )
        usuario = session.execute(stmt).scalar_one_or_none()
        if usuario is None:
            return None

        senha_valida = bcrypt.checkpw(
            senha.encode("utf-8"),
            usuario.senha_hash.encode("utf-8"),
        )
        if not senha_valida:
            return None

        session.expunge(usuario)
        return usuario
```

Verificar o model `Usuario` existente antes de implementar. Se os campos
tiverem nomes diferentes (ex: `username` em vez de `nome`, `password_hash`
em vez de `senha_hash`), adaptar para usar os nomes reais.

---

## PARTE 3 — Tela de login e cadastro inicial

Criar `src/atalaia/ui/login.py`.

### Função principal

```python
def abrir_fluxo_autenticacao() -> Usuario | None:
    """
    Ponto de entrada da autenticação.
    Se não houver usuários: abre cadastro do primeiro usuário.
    Se houver: abre tela de login.
    Retorna o Usuario autenticado ou None se o usuário fechar sem logar.
    """
    from atalaia.modules.usuarios.service import contar_usuarios

    if contar_usuarios() == 0:
        return _abrir_cadastro_inicial()
    return _abrir_login()
```

### Dialog de cadastro do primeiro usuário

```python
def _abrir_cadastro_inicial() -> Usuario | None:
    dlg = DialogoCadastroInicial()
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.usuario_criado
    return None


class DialogoCadastroInicial(QDialog):
    """
    Exibido apenas na primeira execução, quando não há nenhum usuário.
    Cria o usuário administrador do sistema.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Primeiro Acesso — Criar Usuário Administrador")
        self.setFixedSize(400, 320)
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self.usuario_criado = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        info = QLabel(
            "Bem-vindo ao Atalaia!\n\n"
            "Nenhum usuário foi encontrado.\n"
            "Crie o usuário administrador para continuar."
        )
        info.setWordWrap(True)
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info)

        form = QFormLayout()
        self._nome = QLineEdit()
        self._nome.setPlaceholderText("Nome do usuário")
        self._senha = QLineEdit()
        self._senha.setEchoMode(QLineEdit.EchoMode.Password)
        self._senha.setPlaceholderText("Senha")
        self._confirmar = QLineEdit()
        self._confirmar.setEchoMode(QLineEdit.EchoMode.Password)
        self._confirmar.setPlaceholderText("Confirmar senha")
        form.addRow("Usuário:", self._nome)
        form.addRow("Senha:", self._senha)
        form.addRow("Confirmar:", self._confirmar)
        layout.addLayout(form)

        self._btn_criar = QPushButton("Criar e Entrar")
        self._btn_criar.clicked.connect(self._criar)
        layout.addWidget(self._btn_criar)

        # Enter em qualquer campo executa criação
        for campo in [self._nome, self._senha, self._confirmar]:
            campo.returnPressed.connect(self._criar)

    def _criar(self):
        nome = self._nome.text().strip()
        senha = self._senha.text()
        confirmar = self._confirmar.text()

        erros = []
        if not nome:
            erros.append("Nome obrigatório.")
        if len(senha) < 4:
            erros.append("Senha deve ter ao menos 4 caracteres.")
        if senha != confirmar:
            erros.append("As senhas não coincidem.")
        if erros:
            QMessageBox.warning(self, "Dados inválidos", "\n".join(erros))
            return

        from atalaia.modules.usuarios.service import criar_usuario
        self.usuario_criado = criar_usuario(nome, senha)
        self.accept()
```

### Tela de login

```python
def _abrir_login() -> Usuario | None:
    dlg = DialogoLogin()
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.usuario_autenticado
    return None


class DialogoLogin(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Atalaia — Login")
        self.setFixedSize(360, 260)
        self.usuario_autenticado = None
        self._tentativas = 0
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        titulo = QLabel("ATALAIA")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet(
            "font-size: 28px; font-weight: bold; color: #FF6600;"
        )
        layout.addWidget(titulo)

        subtitulo = QLabel("Cyber e Papelaria")
        subtitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitulo.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        layout.addWidget(subtitulo)

        form = QFormLayout()
        self._usuario = QLineEdit()
        self._usuario.setPlaceholderText("Nome de usuário")
        self._senha = QLineEdit()
        self._senha.setEchoMode(QLineEdit.EchoMode.Password)
        self._senha.setPlaceholderText("Senha")
        form.addRow("Usuário:", self._usuario)
        form.addRow("Senha:", self._senha)
        layout.addLayout(form)

        self._label_erro = QLabel()
        self._label_erro.setStyleSheet("color: #FF4444;")
        self._label_erro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_erro.hide()
        layout.addWidget(self._label_erro)

        self._btn_entrar = QPushButton("Entrar")
        self._btn_entrar.setStyleSheet(
            "background-color: #FF6600; color: white; "
            "font-weight: bold; padding: 8px;"
        )
        self._btn_entrar.clicked.connect(self._autenticar)
        layout.addWidget(self._btn_entrar)

        # Enter em qualquer campo executa login
        self._usuario.returnPressed.connect(self._autenticar)
        self._senha.returnPressed.connect(self._autenticar)

        self._usuario.setFocus()

    def _autenticar(self):
        nome = self._usuario.text().strip()
        senha = self._senha.text()

        if not nome or not senha:
            self._mostrar_erro("Preencha usuário e senha.")
            return

        from atalaia.modules.usuarios.service import autenticar
        usuario = autenticar(nome, senha)

        if usuario:
            self.usuario_autenticado = usuario
            self.accept()
        else:
            self._tentativas += 1
            self._senha.clear()
            self._senha.setFocus()
            self._mostrar_erro(
                f"Usuário ou senha incorretos. "
                f"(tentativa {self._tentativas})"
            )

    def _mostrar_erro(self, texto: str):
        self._label_erro.setText(texto)
        self._label_erro.show()
```

---

## PARTE 4 — Integração com MainWindow

`MainWindow` deve receber o usuário autenticado e exibi-lo:

```python
class MainWindow(QMainWindow):
    def __init__(self, usuario=None):
        super().__init__()
        self._usuario = usuario
        # ... inicialização existente ...
        if usuario:
            self.setWindowTitle(f"Atalaia — {usuario.nome}")
```

Se `MainWindow` já tem `__init__` sem parâmetro `usuario`, adicionar com
`usuario=None` para não quebrar chamadas existentes.

---

## Critérios de aceite
- [ ] Splash screen exibida durante inicialização com mensagens de progresso
- [ ] Se `src/atalaia/assets/logo.png` existir: usada na splash
- [ ] Se não existir: placeholder com "ATALAIA" em laranja sobre fundo escuro
- [ ] Splash fecha antes de abrir qualquer dialog de autenticação
- [ ] Com tabela vazia: `DialogoCadastroInicial` exibido, sem botão fechar
- [ ] Usuário criado com senha hasheada via bcrypt (verificar no banco)
- [ ] Com usuário existente: `DialogoLogin` exibido
- [ ] Login correto: abre MainWindow com nome do usuário no título
- [ ] Login incorreto: mensagem de erro, campo senha limpo, contador de tentativas
- [ ] Enter em qualquer campo executa a ação (criar ou entrar)
- [ ] Fechar o login sem autenticar: sistema encerra (sys.exit)
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_autenticacao.py`:
- Teste de `criar_usuario` + `autenticar` com credenciais corretas
- Teste de `autenticar` com senha errada retorna None
- Teste de `autenticar` com usuário inexistente retorna None
- Teste de `contar_usuarios` com tabela vazia retorna 0
- Smoke test de `DialogoLogin`
- Smoke test de `DialogoCadastroInicial`

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- `bcrypt` direto, nunca `passlib` (já definido no CLAUDE.md)
- Hash do programador para referência:
  `$2b$12$ltnUoYWLEe9QPEzhI/P1nOJlFB.tnTBVLxEqi4yk60hnJ9wWWMGdS`
- `DialogoCadastroInicial` sem botão fechar (WindowCloseButtonHint = False)
- Verificar nomes reais dos campos do model Usuario antes de implementar
- Manter padrões do CLAUDE.md
