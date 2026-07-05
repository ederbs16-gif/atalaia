import sys
from PySide6.QtWidgets import QApplication
from atalaia.config_local import ConfigLocal
from atalaia.ui.main_window import MainWindow
from atalaia.version import APP_NAME, APP_DESC, __version__


def main():
    app = QApplication(sys.argv)

    cfg = ConfigLocal.instancia()
    fonte = cfg.get("interface", "fonte_tamanho_geral", "11")
    altura = cfg.get("interface", "campo_altura_minima", "30")

    app.setStyleSheet(f"""
        QWidget {{ font-size: {fonte}px; }}
        QPushButton {{ font-size: {fonte}px; min-height: {altura}px; padding: 4px 12px; }}
        QLineEdit {{ font-size: {fonte}px; min-height: {altura}px; }}
        QComboBox {{ font-size: {fonte}px; min-height: {altura}px; }}
        QSpinBox {{ font-size: {fonte}px; min-height: {altura}px; }}
        QDoubleSpinBox {{ font-size: {fonte}px; min-height: {altura}px; }}
        QTableView {{ font-size: {int(fonte) - 1}px; }}
        QTabBar::tab {{ font-size: {fonte}px; min-height: {altura}px; padding: 4px 16px; }}
        QGroupBox {{ font-size: {fonte}px; }}
        QToolTip {{
            background-color: #2d2d2d;
            color: #ffffff;
            border: 1px solid #555;
            padding: 4px;
            font-size: 12px;
        }}
    """)

    # ── Splash screen ──────────────────────────────────────────────────────────
    from atalaia.ui.splash import AtalaiaSplash
    splash = AtalaiaSplash()
    splash.show()
    app.processEvents()

    splash.mensagem("Conectando ao banco de dados...")
    try:
        from atalaia.db.session import get_session
        with get_session() as s:
            s.execute(__import__("sqlalchemy").text("SELECT 1"))
    except Exception:
        pass

    splash.mensagem("Verificando estrutura do banco...")
    try:
        import atalaia.db.models  # noqa: F401 — registra todos os models
    except Exception:
        pass

    splash.mensagem("Carregando configurações...")
    app.processEvents()

    splash.mensagem(f"{APP_NAME} {__version__} — Pronto.")
    app.processEvents()
    splash.close()

    # ── Autenticação ───────────────────────────────────────────────────────────
    from atalaia.ui.login import abrir_fluxo_autenticacao
    usuario = abrir_fluxo_autenticacao()
    if not usuario:
        sys.exit(0)

    # ── Janela principal ───────────────────────────────────────────────────────
    window = MainWindow(usuario=usuario)
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
