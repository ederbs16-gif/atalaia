from __future__ import annotations

import json
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from atalaia.modules.contratos import service

_TIPOS = [
    "Todos",
    "locacao_residencial",
    "locacao_comercial",
    "locacao_todos",
    "venda_imovel",
    "venda_veiculo",
    "cessao_direitos",
    "permuta",
    "prestacao_servico",
    "todos",
]

_COR_OBRIGATORIA = QColor("#1a2a1a")
_COR_INATIVA_FG = QColor("#666666")

_COLUNAS = ["#", "Título", "Tipo", "Obrigatória", "Grupo Radio", "Ordem", "Status", "Ações"]
_COL_LARGURAS = [40, 250, 150, 90, 120, 60, 80, 120]


class TelaClausulas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._clausulas: list = []
        self._build()
        self._carregar()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        # Barra superior
        topo = QHBoxLayout()
        lbl = QLabel("Tipo:")
        self.combo_tipo = QComboBox()
        self.combo_tipo.addItems(_TIPOS)
        self.combo_tipo.currentIndexChanged.connect(self._carregar)

        self.chk_inativas = QCheckBox("Mostrar desativadas")
        self.chk_inativas.toggled.connect(self._carregar)

        btn_nova = QPushButton("+ Nova Cláusula")
        btn_nova.clicked.connect(self._nova_clausula)

        topo.addWidget(lbl)
        topo.addWidget(self.combo_tipo)
        topo.addWidget(self.chk_inativas)
        topo.addStretch()
        topo.addWidget(btn_nova)
        lay.addLayout(topo)

        # Tabela
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(len(_COLUNAS))
        self.tabela.setHorizontalHeaderLabels(_COLUNAS)
        self.tabela.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela.setAlternatingRowColors(False)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSortingEnabled(True)
        for i, w in enumerate(_COL_LARGURAS):
            self.tabela.setColumnWidth(i, w)
        lay.addWidget(self.tabela)

        # Barra inferior
        baixo = QHBoxLayout()
        self.btn_editar = QPushButton("Editar")
        self.btn_editar.clicked.connect(self._editar_selecionada)
        self.btn_desativar = QPushButton("Desativar")
        self.btn_desativar.setStyleSheet("color: #e74c3c;")
        self.btn_desativar.clicked.connect(self._desativar_selecionada)
        baixo.addStretch()
        baixo.addWidget(self.btn_editar)
        baixo.addWidget(self.btn_desativar)
        lay.addLayout(baixo)

    # ------------------------------------------------------------------
    # Carregamento
    # ------------------------------------------------------------------

    def _carregar(self) -> None:
        tipo = self.combo_tipo.currentText()
        mostrar_inativas = self.chk_inativas.isChecked()

        if tipo == "Todos":
            clausulas = service.listar_clausulas_todas(mostrar_inativas=mostrar_inativas)
        else:
            clausulas_ativas = service.listar_clausulas(tipo)
            if mostrar_inativas:
                clausulas = service.listar_clausulas_tipo_com_inativas(tipo)
            else:
                clausulas = clausulas_ativas

        self._clausulas = clausulas
        self._preencher_tabela()

    def _preencher_tabela(self) -> None:
        self.tabela.setSortingEnabled(False)
        self.tabela.setRowCount(len(self._clausulas))

        for row, c in enumerate(self._clausulas):
            ativo = c.ativo
            valores = [
                str(c.id),
                c.titulo,
                c.tipo_contrato,
                "Sim" if c.obrigatoria else "Não",
                c.grupo_radio or "",
                str(c.ordem_padrao),
                "Ativo" if ativo else "Inativo",
            ]
            for col, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)

                if not ativo:
                    item.setForeground(QBrush(_COR_INATIVA_FG))
                    font = QFont()
                    font.setStrikeOut(True)
                    item.setFont(font)
                elif c.obrigatoria:
                    item.setBackground(QBrush(_COR_OBRIGATORIA))

                self.tabela.setItem(row, col, item)

            # Coluna Ações — botões inline
            acoes_widget = QWidget()
            lay_acoes = QHBoxLayout(acoes_widget)
            lay_acoes.setContentsMargins(2, 2, 2, 2)
            lay_acoes.setSpacing(4)

            btn_edit = QPushButton("✏")
            btn_edit.setFixedWidth(30)
            btn_edit.clicked.connect(lambda _, r=row: self._editar_linha(r))

            btn_del = QPushButton("✕")
            btn_del.setFixedWidth(30)
            btn_del.setStyleSheet("color: #e74c3c;")
            btn_del.clicked.connect(lambda _, r=row: self._desativar_linha(r))
            btn_del.setEnabled(ativo)

            lay_acoes.addWidget(btn_edit)
            lay_acoes.addWidget(btn_del)
            lay_acoes.addStretch()
            self.tabela.setCellWidget(row, len(_COLUNAS) - 1, acoes_widget)

        self.tabela.setSortingEnabled(True)

    # ------------------------------------------------------------------
    # Ações
    # ------------------------------------------------------------------

    def _nova_clausula(self) -> None:
        tipo_atual = self.combo_tipo.currentText()
        dlg = DialogoClausula(tipo_inicial=tipo_atual if tipo_atual != "Todos" else None, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._carregar()

    def _editar_selecionada(self) -> None:
        row = self.tabela.currentRow()
        if row < 0:
            QMessageBox.information(self, "Seleção", "Selecione uma cláusula para editar.")
            return
        self._editar_linha(row)

    def _editar_linha(self, row: int) -> None:
        if row >= len(self._clausulas):
            return
        clausula = self._clausulas[row]
        dlg = DialogoClausula(clausula=clausula, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._carregar()

    def _desativar_selecionada(self) -> None:
        row = self.tabela.currentRow()
        if row < 0:
            QMessageBox.information(self, "Seleção", "Selecione uma cláusula para desativar.")
            return
        self._desativar_linha(row)

    def _desativar_linha(self, row: int) -> None:
        if row >= len(self._clausulas):
            return
        clausula = self._clausulas[row]
        resp = QMessageBox.question(
            self,
            "Confirmar desativação",
            f'Desativar a cláusula "{clausula.titulo}"?\n\nEla ficará oculta da lista de seleção de contratos.',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resp == QMessageBox.Yes:
            try:
                service.desativar_clausula(clausula.id)
                self._carregar()
            except Exception as e:
                QMessageBox.critical(self, "Erro", str(e))


# ──────────────────────────────────────────────────────────────────────────────
# Diálogo de criação / edição
# ──────────────────────────────────────────────────────────────────────────────

class DialogoClausula(QDialog):
    def __init__(self, clausula=None, tipo_inicial: str | None = None, parent=None):
        super().__init__(parent)
        self._clausula = clausula
        self._modo_edicao = clausula is not None
        self.setWindowTitle("Editar Cláusula" if self._modo_edicao else "Nova Cláusula")
        self.setMinimumWidth(700)
        self.setMinimumHeight(600)
        self._build(tipo_inicial)
        if self._modo_edicao:
            self._preencher(clausula)

    def _build(self, tipo_inicial: str | None) -> None:
        lay = QVBoxLayout(self)

        # Área de scroll para o formulário
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        conteiner = QWidget()
        form_lay = QVBoxLayout(conteiner)
        form_lay.setSpacing(6)
        scroll.setWidget(conteiner)
        lay.addWidget(scroll, 1)

        # Tipo
        row_tipo = QHBoxLayout()
        row_tipo.addWidget(QLabel("Tipo de contrato *:"))
        self.combo_tipo = QComboBox()
        self.combo_tipo.addItems(_TIPOS[1:])  # sem "Todos"
        if tipo_inicial and tipo_inicial in _TIPOS:
            self.combo_tipo.setCurrentText(tipo_inicial)
        row_tipo.addWidget(self.combo_tipo, 1)
        form_lay.addLayout(row_tipo)

        # Título
        row_titulo = QHBoxLayout()
        row_titulo.addWidget(QLabel("Título *:"))
        self.ed_titulo = QLineEdit()
        self.ed_titulo.setMaxLength(100)
        self.ed_titulo.setPlaceholderText("Máximo 100 caracteres")
        row_titulo.addWidget(self.ed_titulo, 1)
        form_lay.addLayout(row_titulo)

        # Conteúdo
        form_lay.addWidget(QLabel("Conteúdo *:"))
        self.ed_conteudo = QTextEdit()
        self.ed_conteudo.setMinimumHeight(150)
        mono = QFont("Courier New", 10)
        self.ed_conteudo.setFont(mono)
        self.ed_conteudo.setPlaceholderText("Use {placeholder} para campos variáveis")
        form_lay.addWidget(self.ed_conteudo)

        # Obrigatória / Ordem / Grupo Radio (linha única)
        row_opt = QHBoxLayout()
        self.chk_obrigatoria = QCheckBox("Obrigatória")
        row_opt.addWidget(self.chk_obrigatoria)
        row_opt.addSpacing(20)
        row_opt.addWidget(QLabel("Ordem padrão:"))
        self.spin_ordem = QSpinBox()
        self.spin_ordem.setRange(0, 999)
        row_opt.addWidget(self.spin_ordem)
        row_opt.addSpacing(20)
        row_opt.addWidget(QLabel("Grupo Radio:"))
        self.ed_grupo = QLineEdit()
        self.ed_grupo.setPlaceholderText("ex: garantia_veiculo")
        self.ed_grupo.setMaximumWidth(200)
        row_opt.addWidget(self.ed_grupo)
        row_opt.addStretch()
        form_lay.addLayout(row_opt)

        # Conflitos com / Substitui
        row_confl = QHBoxLayout()
        row_confl.addWidget(QLabel("Conflitos com:"))
        self.ed_conflitos = QLineEdit()
        self.ed_conflitos.setPlaceholderText("Títulos separados por ; (ponto-e-vírgula)")
        row_confl.addWidget(self.ed_conflitos, 1)
        form_lay.addLayout(row_confl)

        row_subst = QHBoxLayout()
        row_subst.addWidget(QLabel("Substitui:"))
        self.ed_substitui = QLineEdit()
        self.ed_substitui.setPlaceholderText("Títulos separados por ;")
        row_subst.addWidget(self.ed_substitui, 1)
        form_lay.addLayout(row_subst)

        # Parâmetros JSON
        form_lay.addWidget(QLabel("Parâmetros (JSON):"))
        self.ed_parametros = QTextEdit()
        self.ed_parametros.setMaximumHeight(120)
        self.ed_parametros.setFont(mono)
        self.ed_parametros.setPlaceholderText('[]')
        form_lay.addWidget(self.ed_parametros)

        # Ajuda colapsável
        self._lbl_ajuda = QLabel(
            '<b>Exemplo de parâmetro:</b><br>'
            '<code>[{"chave": "cor", "label": "Cor da pintura", "tipo": "text", "default": "BRANCA"}]</code><br>'
            'Tipos disponíveis: <b>text, number, date, select</b><br>'
            'Para select, adicionar: <code>"opcoes": ["Opção 1", "Opção 2"]</code>'
        )
        self._lbl_ajuda.setWordWrap(True)
        self._lbl_ajuda.setStyleSheet("background:#1e2a1e; padding:6px; border-radius:4px; font-size:11px;")
        self._lbl_ajuda.setVisible(False)
        btn_ajuda = QPushButton("? Ajuda para parâmetros")
        btn_ajuda.setFlat(True)
        btn_ajuda.setStyleSheet("color: #00B89A; text-decoration: underline;")
        btn_ajuda.clicked.connect(lambda: self._lbl_ajuda.setVisible(not self._lbl_ajuda.isVisible()))
        form_lay.addWidget(btn_ajuda)
        form_lay.addWidget(self._lbl_ajuda)

        form_lay.addStretch()

        # Botões do dialog
        btn_box = QDialogButtonBox()
        self.btn_preview = QPushButton("Pré-visualizar")
        self.btn_preview.clicked.connect(self._preview)
        btn_salvar = QPushButton("Salvar")
        btn_salvar.setDefault(True)
        btn_cancelar = QPushButton("Cancelar")
        btn_box.addButton(self.btn_preview, QDialogButtonBox.ActionRole)
        btn_box.addButton(btn_salvar, QDialogButtonBox.AcceptRole)
        btn_box.addButton(btn_cancelar, QDialogButtonBox.RejectRole)
        btn_box.accepted.connect(self._salvar)
        btn_box.rejected.connect(self.reject)
        lay.addWidget(btn_box)

    def _preencher(self, c) -> None:
        idx = self.combo_tipo.findText(c.tipo_contrato)
        if idx >= 0:
            self.combo_tipo.setCurrentIndex(idx)
        self.ed_titulo.setText(c.titulo)
        self.ed_conteudo.setPlainText(c.conteudo)
        self.chk_obrigatoria.setChecked(c.obrigatoria)
        self.spin_ordem.setValue(c.ordem_padrao)
        self.ed_grupo.setText(c.grupo_radio or "")
        self.ed_conflitos.setText("; ".join(c.get_conflitos_com()))
        self.ed_substitui.setText("; ".join(c.get_substitui()))
        params = c.get_parametros()
        if params:
            self.ed_parametros.setPlainText(json.dumps(params, ensure_ascii=False, indent=2))

    # ------------------------------------------------------------------
    # Ações
    # ------------------------------------------------------------------

    def _salvar(self) -> None:
        titulo = self.ed_titulo.text().strip()
        conteudo = self.ed_conteudo.toPlainText().strip()
        tipo = self.combo_tipo.currentText()
        grupo = self.ed_grupo.text().strip()
        obrigatoria = self.chk_obrigatoria.isChecked()

        # Validações
        if not titulo:
            QMessageBox.warning(self, "Campo obrigatório", "O título é obrigatório.")
            return
        if not conteudo:
            QMessageBox.warning(self, "Campo obrigatório", "O conteúdo é obrigatório.")
            return

        params_texto = self.ed_parametros.toPlainText().strip()
        params_parsed = None
        if params_texto and params_texto != "[]":
            try:
                params_parsed = json.loads(params_texto)
            except json.JSONDecodeError as e:
                QMessageBox.warning(self, "JSON inválido", f"JSON inválido: {e}")
                return

        if grupo and obrigatoria:
            resp = QMessageBox.question(
                self,
                "Atenção",
                "Cláusulas obrigatórias em grupo radio podem causar conflitos. Confirma?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if resp != QMessageBox.Yes:
                return

        # Aviso de título duplicado
        if not self._modo_edicao:
            existentes = service.listar_clausulas(tipo)
            titulos = {c.titulo.lower() for c in existentes}
            if titulo.lower() in titulos:
                resp = QMessageBox.question(
                    self,
                    "Título duplicado",
                    f'Já existe uma cláusula com o título "{titulo}" para este tipo. Deseja continuar mesmo assim?',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if resp != QMessageBox.Yes:
                    return

        conflitos = [t.strip() for t in self.ed_conflitos.text().split(";") if t.strip()]
        substitui = [t.strip() for t in self.ed_substitui.text().split(";") if t.strip()]

        dados = {
            "tipo_contrato": tipo,
            "titulo": titulo,
            "conteudo": conteudo,
            "obrigatoria": obrigatoria,
            "ordem_padrao": self.spin_ordem.value(),
            "grupo_radio": grupo or None,
            "parametros": params_parsed,
            "conflitos_com": conflitos or None,
            "substitui": substitui or None,
        }

        try:
            if self._modo_edicao:
                service.atualizar_clausula(self._clausula.id, dados)
            else:
                service.criar_clausula(dados)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao salvar", str(e))

    def _preview(self) -> None:
        conteudo = self.ed_conteudo.toPlainText()
        # Substitui {placeholder} → [placeholder]
        preview_texto = re.sub(r"\{(\w+)\}", r"[\1]", conteudo)

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Pré-visualização — {self.ed_titulo.text()}")
        dlg.setMinimumWidth(500)
        dlg.setMinimumHeight(300)
        lay = QVBoxLayout(dlg)

        lbl = QLabel(preview_texto)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lbl.setStyleSheet("font-size: 13px; padding: 12px;")

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(lbl)
        lay.addWidget(scroll)

        btn_fechar = QPushButton("Fechar")
        btn_fechar.clicked.connect(dlg.accept)
        lay.addWidget(btn_fechar, alignment=Qt.AlignRight)

        dlg.exec()
