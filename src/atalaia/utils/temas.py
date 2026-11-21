from __future__ import annotations

TEMAS: dict[str, dict[str, str]] = {
    "Escuro Padrão": {
        "id": "escuro_padrao",
        "fundo_principal":    "#1a1a2e",
        "fundo_secundario":   "#16213e",
        "fundo_widget":       "#0f3460",
        "fundo_input":        "#1a1a2e",
        "fundo_hover":        "#e94560",
        "destaque":           "#FF6600",
        "destaque_hover":     "#ff8533",
        "texto_principal":    "#ffffff",
        "texto_secundario":   "#aaaaaa",
        "texto_desabilitado": "#555555",
        "borda":              "#333355",
        "borda_foco":         "#FF6600",
        "cabecalho_tabela":   "#0f3460",
        "linha_alternada":    "#1e1e3e",
        "selecao":            "#FF6600",
        "sucesso":            "#44FF44",
        "erro":               "#FF4444",
        "aviso":              "#FF8800",
        "sidebar_fundo":      "#0f3460",
        "sidebar_texto":      "#ffffff",
        "sidebar_ativo":      "#FF6600",
    },
    "Escuro Azul": {
        "id": "escuro_azul",
        "fundo_principal":    "#0d1117",
        "fundo_secundario":   "#161b22",
        "fundo_widget":       "#21262d",
        "fundo_input":        "#0d1117",
        "fundo_hover":        "#30363d",
        "destaque":           "#58a6ff",
        "destaque_hover":     "#79bbff",
        "texto_principal":    "#e6edf3",
        "texto_secundario":   "#8b949e",
        "texto_desabilitado": "#484f58",
        "borda":              "#30363d",
        "borda_foco":         "#58a6ff",
        "cabecalho_tabela":   "#161b22",
        "linha_alternada":    "#161b22",
        "selecao":            "#388bfd33",
        "sucesso":            "#3fb950",
        "erro":               "#f85149",
        "aviso":              "#d29922",
        "sidebar_fundo":      "#161b22",
        "sidebar_texto":      "#e6edf3",
        "sidebar_ativo":      "#58a6ff",
    },
    "Escuro Verde": {
        "id": "escuro_verde",
        "fundo_principal":    "#1a1a1a",
        "fundo_secundario":   "#222222",
        "fundo_widget":       "#2d2d2d",
        "fundo_input":        "#1a1a1a",
        "fundo_hover":        "#333333",
        "destaque":           "#00b894",
        "destaque_hover":     "#00cda8",
        "texto_principal":    "#dfe6e9",
        "texto_secundario":   "#b2bec3",
        "texto_desabilitado": "#636e72",
        "borda":              "#3d3d3d",
        "borda_foco":         "#00b894",
        "cabecalho_tabela":   "#2d2d2d",
        "linha_alternada":    "#222222",
        "selecao":            "#00b89455",
        "sucesso":            "#00b894",
        "erro":               "#d63031",
        "aviso":              "#fdcb6e",
        "sidebar_fundo":      "#222222",
        "sidebar_texto":      "#dfe6e9",
        "sidebar_ativo":      "#00b894",
    },
    "Claro": {
        "id": "claro",
        "fundo_principal":    "#f5f5f5",
        "fundo_secundario":   "#ffffff",
        "fundo_widget":       "#ffffff",
        "fundo_input":        "#ffffff",
        "fundo_hover":        "#e8e8e8",
        "destaque":           "#FF6600",
        "destaque_hover":     "#cc5200",
        "texto_principal":    "#1a1a1a",
        "texto_secundario":   "#555555",
        "texto_desabilitado": "#aaaaaa",
        "borda":              "#dddddd",
        "borda_foco":         "#FF6600",
        "cabecalho_tabela":   "#eeeeee",
        "linha_alternada":    "#f9f9f9",
        "selecao":            "#ffe0cc",
        "sucesso":            "#27ae60",
        "erro":               "#e74c3c",
        "aviso":              "#f39c12",
        "sidebar_fundo":      "#2c3e50",
        "sidebar_texto":      "#ecf0f1",
        "sidebar_ativo":      "#FF6600",
    },
}

TEMA_PADRAO = "Escuro Padrão"


def get_tema(nome: str) -> dict:
    """Retorna o dict de cores do tema. Fallback para o padrão se o nome não existir."""
    return TEMAS.get(nome, TEMAS[TEMA_PADRAO])


def gerar_stylesheet(tema: dict) -> str:
    """Gera o stylesheet Qt completo a partir das variáveis do tema."""
    c = tema
    return f"""
    /* === BASE === */
    QMainWindow, QDialog, QWidget {{
        background-color: {c['fundo_principal']};
        color: {c['texto_principal']};
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
    }}

    /* === INPUTS === */
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox,
    QDateEdit, QTimeEdit, QComboBox {{
        background-color: {c['fundo_input']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
        border-radius: 4px;
        padding: 4px 8px;
        min-height: 26px;
    }}
    QLineEdit:focus, QTextEdit:focus, QSpinBox:focus,
    QDoubleSpinBox:focus, QDateEdit:focus, QTimeEdit:focus, QComboBox:focus {{
        border: 1px solid {c['borda_foco']};
    }}
    QLineEdit:read-only {{
        background-color: {c['fundo_secundario']};
        color: {c['texto_secundario']};
    }}
    QLineEdit:disabled, QTextEdit:disabled, QSpinBox:disabled,
    QDoubleSpinBox:disabled, QComboBox:disabled {{
        color: {c['texto_desabilitado']};
        background-color: {c['fundo_secundario']};
    }}

    /* === COMBOBOX === */
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {c['fundo_widget']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
        selection-background-color: {c['destaque']};
    }}

    /* === BOTÕES === */
    QPushButton {{
        background-color: {c['fundo_widget']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
        border-radius: 4px;
        padding: 6px 14px;
        min-height: 28px;
    }}
    QPushButton:hover {{
        background-color: {c['fundo_hover']};
        border-color: {c['destaque']};
    }}
    QPushButton:pressed {{
        background-color: {c['destaque']};
        color: white;
    }}
    QPushButton:disabled {{
        color: {c['texto_desabilitado']};
        border-color: {c['borda']};
    }}

    /* === TABELAS === */
    QTableWidget, QTableView {{
        background-color: {c['fundo_principal']};
        color: {c['texto_principal']};
        gridline-color: {c['borda']};
        border: 1px solid {c['borda']};
        alternate-background-color: {c['linha_alternada']};
    }}
    QTableWidget::item:selected, QTableView::item:selected {{
        background-color: {c['selecao']};
        color: {c['texto_principal']};
    }}
    QHeaderView::section {{
        background-color: {c['cabecalho_tabela']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
        padding: 4px 8px;
        font-weight: bold;
    }}

    /* === ABAS === */
    QTabWidget::pane {{
        border: 1px solid {c['borda']};
        background-color: {c['fundo_secundario']};
    }}
    QTabBar::tab {{
        background-color: {c['fundo_widget']};
        color: {c['texto_secundario']};
        border: 1px solid {c['borda']};
        padding: 6px 16px;
        margin-right: 2px;
    }}
    QTabBar::tab:selected {{
        background-color: {c['fundo_secundario']};
        color: {c['destaque']};
        border-bottom: 2px solid {c['destaque']};
    }}
    QTabBar::tab:hover {{
        color: {c['texto_principal']};
    }}

    /* === SCROLL === */
    QScrollBar:vertical {{
        background: {c['fundo_secundario']};
        width: 10px;
        border-radius: 5px;
    }}
    QScrollBar::handle:vertical {{
        background: {c['borda']};
        border-radius: 5px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {c['destaque']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background: {c['fundo_secundario']};
        height: 10px;
        border-radius: 5px;
    }}
    QScrollBar::handle:horizontal {{
        background: {c['borda']};
        border-radius: 5px;
        min-width: 30px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}

    /* === GROUPBOX === */
    QGroupBox {{
        border: 1px solid {c['borda']};
        border-radius: 6px;
        margin-top: 12px;
        padding-top: 8px;
        color: {c['texto_secundario']};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 6px;
        color: {c['destaque']};
    }}

    /* === CHECKBOX E RADIO === */
    QCheckBox, QRadioButton {{
        color: {c['texto_principal']};
        spacing: 6px;
    }}
    QCheckBox::indicator {{
        width: 14px;
        height: 14px;
        border: 1px solid {c['borda']};
        border-radius: 3px;
        background: {c['fundo_input']};
    }}
    QCheckBox::indicator:checked {{
        background: {c['destaque']};
        border-color: {c['destaque']};
    }}
    QRadioButton::indicator {{
        width: 14px;
        height: 14px;
        border: 1px solid {c['borda']};
        border-radius: 7px;
        background: {c['fundo_input']};
    }}
    QRadioButton::indicator:checked {{
        background: {c['destaque']};
        border-color: {c['destaque']};
    }}

    /* === LABEL === */
    QLabel {{
        color: {c['texto_principal']};
        background: transparent;
    }}

    /* === LISTWIDGET === */
    QListWidget {{
        background-color: {c['fundo_input']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
        border-radius: 4px;
    }}
    QListWidget::item:selected {{
        background-color: {c['selecao']};
        color: {c['texto_principal']};
    }}
    QListWidget::item:hover {{
        background-color: {c['fundo_hover']};
    }}

    /* === SPLITTER === */
    QSplitter::handle {{
        background: {c['borda']};
    }}

    /* === TOOLTIP === */
    QToolTip {{
        background-color: {c['fundo_widget']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
        padding: 4px;
        font-size: 12px;
    }}

    /* === MENU === */
    QMenuBar {{
        background-color: {c['fundo_secundario']};
        color: {c['texto_principal']};
    }}
    QMenuBar::item:selected {{
        background-color: {c['fundo_hover']};
    }}
    QMenu {{
        background-color: {c['fundo_widget']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
    }}
    QMenu::item:selected {{
        background-color: {c['destaque']};
        color: white;
    }}

    /* === SCROLLAREA === */
    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    QScrollArea > QWidget > QWidget {{
        background-color: {c['fundo_principal']};
    }}

    /* === FRAME === */
    QFrame[frameShape="4"], QFrame[frameShape="5"] {{
        color: {c['borda']};
    }}

    /* === DIALOG BUTTONBOX === */
    QDialogButtonBox QPushButton {{
        min-width: 80px;
    }}

    /* === PROGRESSBAR === */
    QProgressBar {{
        background-color: {c['fundo_secundario']};
        border: 1px solid {c['borda']};
        border-radius: 4px;
        text-align: center;
        color: {c['texto_principal']};
    }}
    QProgressBar::chunk {{
        background-color: {c['destaque']};
        border-radius: 3px;
    }}
    """
