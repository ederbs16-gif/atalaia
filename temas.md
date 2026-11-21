# PROMPT — Configurações: Temas de Cores + Layout Aba Sistema + Atualização

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição:
- `src/atalaia/modules/configuracoes/ui/tela_configuracoes.py`
- `src/atalaia/config_local.py`
- `src/atalaia/main.py` (onde QApplication e stylesheet são criados)

**DIAGNÓSTICO OBRIGATÓRIO ANTES DE QUALQUER EDIÇÃO:**
1. Como o stylesheet global atual está sendo aplicado? (QApplication.setStyleSheet, arquivo .qss, inline?)
2. A aba "Sistema" já existe com proteção por senha? Como a proteção funciona?
3. As configurações de atualização (owner, repo, token) já existem em config.ini?
4. Qual a estrutura atual da aba Sistema (quais campos/widgets existem)?
Documentar antes de editar qualquer arquivo.

---

## PARTE 1 — Sistema de temas de cores

### 1.1 Definição dos 4 temas

Criar `src/atalaia/utils/temas.py`:

```python
"""
Temas visuais do sistema Atalaia.
Cada tema é um dict com todas as variáveis de cor usadas no stylesheet.
"""

TEMAS = {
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
    """Retorna o dict de cores do tema pelo nome. Fallback para o padrão."""
    return TEMAS.get(nome, TEMAS[TEMA_PADRAO])


def gerar_stylesheet(tema: dict) -> str:
    """
    Gera o stylesheet Qt completo a partir das variáveis do tema.
    Cobre todos os widgets usados no sistema.
    """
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
    QDoubleSpinBox:focus, QDateEdit:focus, QComboBox:focus {{
        border: 1px solid {c['borda_foco']};
    }}
    QLineEdit:read-only {{
        background-color: {c['fundo_secundario']};
        color: {c['texto_secundario']};
    }}
    QLineEdit:disabled, QTextEdit:disabled {{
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
    QScrollBar:horizontal {{
        background: {c['fundo_secundario']};
        height: 10px;
        border-radius: 5px;
    }}
    QScrollBar::handle:horizontal {{
        background: {c['borda']};
        border-radius: 5px;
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
    QCheckBox::indicator, QRadioButton::indicator {{
        border: 1px solid {c['borda']};
        background: {c['fundo_input']};
    }}
    QCheckBox::indicator:checked {{
        background: {c['destaque']};
        border-color: {c['destaque']};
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
    QMenu {{
        background-color: {c['fundo_widget']};
        color: {c['texto_principal']};
        border: 1px solid {c['borda']};
    }}
    QMenu::item:selected {{
        background-color: {c['destaque']};
    }}
    """
```

### 1.2 Salvar tema escolhido no config.ini

Em `config_local.py`, adicionar na seção `[interface]`:
```python
"tema": "Escuro Padrão",
```

Adicionar funções:
```python
def get_tema_atual() -> str:
    """Retorna o nome do tema salvo."""

def set_tema(nome: str) -> None:
    """Salva o tema no config.ini."""
```

### 1.3 Aplicar tema na inicialização

Em `main.py`, após criar a QApplication:
```python
from atalaia.utils.temas import get_tema, gerar_stylesheet
from atalaia.config_local import get_tema_atual

tema = get_tema(get_tema_atual())
app.setStyleSheet(gerar_stylesheet(tema))
```

### 1.4 Seletor de tema nas Configurações

Em `tela_configuracoes.py`, na aba "Interface" (ou criar aba "Aparência"):

```
┌─ Tema Visual ─────────────────────────────────────────┐
│                                                        │
│  Tema:  [Escuro Padrão ▼]    [Prévia]                 │
│                                                        │
│  ┌─────────────────────────────────────────────────┐  │
│  │  Preview do tema selecionado (QFrame com        │  │
│  │  amostras de cores: fundo, destaque, texto)     │  │
│  └─────────────────────────────────────────────────┘  │
│                                                        │
│  [Aplicar Tema]    ← aplica sem fechar Configurações  │
└────────────────────────────────────────────────────────┘
```

QComboBox com os 4 nomes de tema.

Preview: QFrame pequeno (200×80px) que mostra amostras das cores principais
do tema selecionado ao mudar o ComboBox (sem aplicar ainda):
```python
def _atualizar_preview(self, nome_tema: str):
    tema = get_tema(nome_tema)
    self._preview.setStyleSheet(f"""
        QFrame {{
            background-color: {tema['fundo_principal']};
            border: 1px solid {tema['borda']};
            border-radius: 4px;
        }}
    """)
    # Atualizar labels de amostra com as cores
```

Ao clicar "Aplicar Tema":
```python
def _aplicar_tema(self):
    nome = self._combo_tema.currentText()
    set_tema(nome)
    from atalaia.utils.temas import get_tema, gerar_stylesheet
    QApplication.instance().setStyleSheet(gerar_stylesheet(get_tema(nome)))
    QMessageBox.information(self, "Tema Aplicado",
        "O tema foi aplicado. Algumas mudanças podem exigir reiniciar o sistema.")
```

---

## PARTE 2 — Corrigir layout da aba Sistema

### 2.1 Problema
Os campos da seção "Conexão com Banco" estão encavalados (sobrepostos).
Provavelmente causado por layout mal configurado (QFormLayout dentro de
QVBoxLayout sem espaçamento correto, ou widgets com tamanhos conflitantes).

### 2.2 Correção
Leia a aba Sistema completa antes de editar.

Envolver todo o conteúdo da aba em QScrollArea para suportar conteúdo extenso:

```python
# Estrutura correta da aba Sistema:
scroll = QScrollArea()
scroll.setWidgetResizable(True)
conteudo = QWidget()
layout_conteudo = QVBoxLayout(conteudo)
layout_conteudo.setSpacing(16)
layout_conteudo.setContentsMargins(16, 16, 16, 16)

# Adicionar todos os grupos existentes ao layout_conteudo
# (conexão banco, backup, scanner rede, etc.)

scroll.setWidget(conteudo)
# Adicionar scroll como widget da aba Sistema
```

Para o grupo "Conexão com Banco", usar QFormLayout com espaçamento explícito:
```python
form = QFormLayout()
form.setVerticalSpacing(12)
form.setHorizontalSpacing(16)
form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
```

Garantir que cada QLineEdit/QSpinBox tem altura mínima definida:
```python
campo.setMinimumHeight(28)
```

### 2.3 Mover configurações de atualização para a aba Sistema

As configurações de atualização automática (owner, repo, token,
verificar ao iniciar) estão atualmente numa aba separada "🔄 Atualização".

**Remover** essa aba separada.
**Adicionar** um grupo "Atualização Automática" dentro da aba Sistema,
após os grupos já existentes:

```
┌─ Atualização Automática ─────────────────────────────┐
│                                                       │
│  Repositório GitHub:                                  │
│  Owner:   [ederbs16-gif_____________]                 │
│  Repo:    [atalaia__________________]                 │
│  Token:   [••••••••••••••••••••••••] (opcional)      │
│                                                       │
│  ☑ Verificar atualizações ao iniciar                 │
│                                                       │
│  Versão atual: 1.0.0                                 │
│  [🔍 Verificar Agora]                                │
└───────────────────────────────────────────────────────┘
```

O grupo completo fica dentro do QScrollArea da aba Sistema.
A aba Sistema já é protegida por senha, então as configurações de
atualização ficam automaticamente protegidas.

Botão "🔍 Verificar Agora": chama `verificar_atualizacao()` em QThread
e exibe resultado:
- Se há atualização: `QMessageBox.question` perguntando se quer atualizar
- Se está atualizado: `QMessageBox.information` "Você já está na versão mais recente."
- Se erro de rede: `QMessageBox.warning` "Não foi possível verificar. Verifique a conexão."

---

## Critérios de aceite
- [ ] `temas.py` com 4 temas definidos e `gerar_stylesheet` retornando CSS válido
- [ ] Tema "Escuro Padrão" aplicado por padrão se nenhum salvo
- [ ] Seletor de tema nas Configurações com preview de cores
- [ ] "Aplicar Tema" muda as cores da aplicação inteira em tempo real
- [ ] Tema salvo no config.ini e restaurado ao reiniciar o sistema
- [ ] Aba Sistema sem campos encavalados, com QScrollArea
- [ ] Grupo "Conexão com Banco" com QFormLayout e espaçamento correto
- [ ] Configurações de atualização movidas para dentro da aba Sistema protegida
- [ ] Aba "🔄 Atualização" removida do QTabWidget principal
- [ ] Botão "Verificar Agora" funciona em QThread sem bloquear a UI
- [ ] Versão atual exibida corretamente a partir de `version.py`
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_temas.py`:
- Teste de `get_tema("Escuro Padrão")`: retorna dict com todas as chaves esperadas
- Teste de `get_tema("tema_inexistente")`: retorna o tema padrão (fallback)
- Teste de `gerar_stylesheet`: retorna string não vazia contendo "background-color"
- Teste de `get_tema_atual`: retorna string não vazia
- Smoke test do seletor de temas nas Configurações

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- `gerar_stylesheet` deve cobrir TODOS os tipos de widget usados no sistema
  (verificar quais widgets existem antes de finalizar o stylesheet)
- Tema aplicado via `QApplication.instance().setStyleSheet()`, nunca por widget
- Configurações de atualização dentro da aba protegida por senha — não duplicar
  a proteção de senha, usar a que já existe
- Manter padrões do CLAUDE.md
