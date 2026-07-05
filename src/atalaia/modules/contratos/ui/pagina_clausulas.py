"""Página de seleção de cláusulas do WizardContrato."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from atalaia.ui.widgets_numericos import SpinBoxSemScroll, DoubleSpinBoxSemScroll
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QWizardPage,
)
from PySide6.QtCore import QDate

from atalaia.utils.extenso import valor_por_extenso, numero_por_extenso

# Referências a IDs de páginas do wizard (não importar wizard para evitar ciclo)
_PG_GERAL = 0
_PG_PARTE_A = 1
_PG_PARTE_B = 2
_PG_FIADOR = 3
_PG_IMOVEL = 4
_PG_VEICULO = 5
_PG_NEGOCIO = 6
_PG_TESTEMUNHAS = 10
_PG_CLAUSULAS = 11

_PAPEL_KEYS: dict[str, tuple[str, str]] = {
    "locacao_residencial": ("locador", "locatario"),
    "locacao_comercial":   ("locador", "locatario"),
    "venda_imovel":        ("vendedor", "comprador"),
    "venda_veiculo":       ("vendedor", "comprador"),
    "cessao_direitos":     ("cedente", "cessionario"),
    "permuta":             ("permutante_1", "permutante_2"),
    "prestacao_servico":   ("contratante", "contratado"),
}

_PLURAL: dict[str, str] = {
    "o LOCADOR":      "os LOCADORES",
    "o LOCATÁRIO":    "os LOCATÁRIOS",
    "o LOCATARIO":    "os LOCATARIOS",
    "o VENDEDOR":     "os VENDEDORES",
    "o COMPRADOR":    "os COMPRADORES",
    "o CEDENTE":      "os CEDENTES",
    "o CESSIONÁRIO":  "os CESSIONÁRIOS",
    "o CESSIONARIO":  "os CESSIONARIOS",
    "o CONTRATANTE":  "os CONTRATANTES",
    "o CONTRATADO":   "os CONTRATADOS",
    "a LOCADORA":     "as LOCADORAS",
    "a LOCATÁRIA":    "as LOCATÁRIAS",
    "a VENDEDORA":    "as VENDEDORAS",
    "a COMPRADORA":   "as COMPRADORAS",
}


def _ajustar_numero_gramatical(texto: str, papel: str, qtd: int) -> str:
    """Substitui singular por plural nos textos das cláusulas quando há 2+ pessoas."""
    if qtd < 2:
        return texto
    for singular, plural in _PLURAL.items():
        texto = texto.replace(singular, plural)
    return texto


def _formatar_comodos(comodos: dict) -> str:
    """
    Converte dict de cômodos (campos planos de PaginaDadosImovel.dados())
    em texto corrido para o contrato.
    Ex: "2 quartos, 1 sala, cozinha, 2 banheiros, área de serviço, garagem"
    """
    partes = []
    if comodos.get("quartos", 0) > 0:
        q = comodos["quartos"]
        partes.append(f"{q} {'quarto' if q == 1 else 'quartos'}")
    if comodos.get("salas", 0) > 0:
        s = comodos["salas"]
        partes.append(f"{s} {'sala' if s == 1 else 'salas'}")
    if comodos.get("cozinha"):
        partes.append("cozinha")
    if comodos.get("banheiros", 0) > 0:
        b = comodos["banheiros"]
        partes.append(f"{b} {'banheiro' if b == 1 else 'banheiros'}")
    if comodos.get("area_servico"):
        partes.append("área de serviço")
    if comodos.get("area_gourmet"):
        partes.append("área gourmet")
    if comodos.get("garagem"):
        partes.append("garagem")
    if comodos.get("quintal"):
        partes.append("quintal")
    if (comodos.get("comodos_desc") or "").strip():
        partes.append(comodos["comodos_desc"].strip())
    return ", ".join(partes) if partes else ""


def _formatar_moeda(valor: float) -> str:
    s = f"{valor:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def _coletar_substituicoes_auto(wizard) -> dict[str, str]:
    """Coleta substituições automáticas de placeholder das páginas anteriores do wizard."""
    subs: dict[str, str] = {}
    try:
        tipo = wizard.tipo
        pg_a = wizard.page(_PG_PARTE_A)
        pg_b = wizard.page(_PG_PARTE_B)
        pg_negocio = wizard.page(_PG_NEGOCIO)
        pg_geral = wizard.page(_PG_GERAL)
        pg_fiador = wizard.page(_PG_FIADOR)

        keys = _PAPEL_KEYS.get(tipo, ("parte_a", "parte_b"))
        papel_a, papel_b = keys

        partes_a = pg_a.dados() if pg_a else []
        partes_b = pg_b.dados() if pg_b else []

        if partes_a:
            subs[f"{{{papel_a}}}"] = partes_a[0]["nome"]
            subs[f"{{nome_{papel_a}}}"] = partes_a[0]["nome"]
        if partes_b:
            subs[f"{{{papel_b}}}"] = partes_b[0]["nome"]
            subs[f"{{nome_{papel_b}}}"] = partes_b[0]["nome"]

        # Dados do imóvel
        try:
            pg_imovel = wizard.page(_PG_IMOVEL)
            if pg_imovel and hasattr(pg_imovel, "dados"):
                d_im = pg_imovel.dados()
                end_parts = [d_im.get("endereco", ""), d_im.get("numero", "")]
                end_str = ", ".join(p for p in end_parts if p)
                subs["{endereco_imovel}"] = end_str
                subs["{numero_imovel}"] = d_im.get("numero", "")
                subs["{complemento}"] = d_im.get("complemento", "") or d_im.get("comodos_desc", "")
                subs["{bairro}"] = d_im.get("bairro", "")
                subs["{cidade}"] = d_im.get("cidade", "Campo Grande")
                subs["{uf}"] = d_im.get("uf", "MS")
                subs["{cep}"] = d_im.get("cep", "")
                subs["{tipo_imovel}"] = d_im.get("tipo_imovel", "")
                subs["{descricao_comodos}"] = _formatar_comodos(d_im)
                if d_im.get("matricula"):
                    subs["{matricula}"] = d_im["matricula"]
                if d_im.get("cartorio"):
                    subs["{cartorio}"] = d_im["cartorio"]
        except Exception:
            pass

        # Dados do veículo
        try:
            pg_veiculo = wizard.page(_PG_VEICULO)
            if pg_veiculo and hasattr(pg_veiculo, "dados"):
                d_v = pg_veiculo.dados()
                for k in ("marca", "modelo", "cor", "placa", "renavam", "chassi"):
                    if d_v.get(k):
                        subs[f"{{{k}}}"] = str(d_v[k])
                if d_v.get("ano_fabricacao"):
                    subs["{ano_fab}"] = str(d_v["ano_fabricacao"])
                if d_v.get("ano_modelo"):
                    subs["{ano_mod}"] = str(d_v["ano_modelo"])
        except Exception:
            pass

        if pg_negocio:
            d_neg = pg_negocio.dados()
            valor = d_neg.get("valor_total", 0)
            if valor:
                subs["{valor_total}"] = _formatar_moeda(valor)
                subs["{valor_total_extenso}"] = valor_por_extenso(valor)
                subs["{valor_aluguel}"] = _formatar_moeda(valor)
                subs["{valor_aluguel_extenso}"] = valor_por_extenso(valor)
                subs["{valor_extenso}"] = valor_por_extenso(valor)
                subs["{valor_venda}"] = _formatar_moeda(valor)
                subs["{valor_venda_extenso}"] = valor_por_extenso(valor)
                subs["{preco}"] = _formatar_moeda(valor)
                subs["{preco_extenso}"] = valor_por_extenso(valor)
                subs["{valor_servico}"] = _formatar_moeda(valor)
                subs["{valor_servico_extenso}"] = valor_por_extenso(valor)

            for chave in ("data_inicio", "data_termino"):
                if chave in d_neg:
                    subs[f"{{{chave}}}"] = d_neg[chave]
                    # Versão por extenso
                    try:
                        from atalaia.modules.contratos.gerador import data_por_extenso as _dpe
                        from datetime import datetime as _dt
                        partes = d_neg[chave].split("/")
                        if len(partes) == 3:
                            d_obj = _dt(int(partes[2]), int(partes[1]), int(partes[0])).date()
                            subs[f"{{{chave}_extenso}}"] = _dpe(d_obj)
                    except Exception:
                        pass
            if "prazo_meses" in d_neg:
                pm = int(d_neg["prazo_meses"])
                subs["{prazo_meses}"] = str(pm)
                subs["{prazo_meses_extenso}"] = numero_por_extenso(pm)
            if "dia_venc_aluguel" in d_neg:
                subs["{dia_vencimento}"] = str(d_neg["dia_venc_aluguel"])
            if "indice_reajuste" in d_neg:
                subs["{indice_reajuste}"] = str(d_neg["indice_reajuste"])
            if "instrumento" in d_neg:
                subs["{forma_pagamento}"] = str(d_neg["instrumento"])
            if d_neg.get("caucao"):
                val_cau = d_neg["caucao"]
                subs["{valor_caucao}"] = _formatar_moeda(val_cau)
                subs["{valor_caucao_extenso}"] = valor_por_extenso(val_cau)
            if d_neg.get("caucao_meses"):
                mc = int(d_neg["caucao_meses"])
                subs["{meses_caucao}"] = str(mc)
                subs["{meses_extenso}"] = numero_por_extenso(mc)
            if d_neg.get("multa_meses"):
                mm = int(d_neg["multa_meses"])
                subs["{multa_meses}"] = str(mm)
                subs["{multa_meses_fmt}"] = f"{mm:02d}"
                subs["{multa_meses_extenso}"] = numero_por_extenso(mm)
                subs["{multa_rescisoria}"] = str(mm)
                subs["{percentual_multa}"] = str(mm)

        # Fiador
        if pg_fiador and pg_fiador.tem_fiador():
            fiadores = pg_fiador.dados()
            if fiadores:
                subs["{nome_fiador}"] = fiadores[0].get("nome", "")

        # Foro padrão
        subs["{cidade_foro}"] = "Campo Grande"
        subs["{uf_foro}"] = "MS"

        if pg_geral:
            d_geral = pg_geral.dados()
            data = d_geral.get("data_contrato")
            if data:
                subs["{data_contrato}"] = data.strftime("%d/%m/%Y")
    except Exception:
        pass
    return subs


# ===========================================================================
# Diálogo de edição de texto de cláusula
# ===========================================================================

class DialogoEditarTextoClausula(QDialog):
    def __init__(self, titulo: str, texto_original: str, texto_atual: str,
                 substituicoes: dict[str, str], modo_custom: bool = False,
                 parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar Cláusula")
        self.setMinimumWidth(620)
        self.setMinimumHeight(450)
        self._texto_original = texto_original
        self._substituicoes = substituicoes
        self._modo_custom = modo_custom
        self.texto_resultado: str = texto_atual
        self.titulo_resultado: str = titulo
        self._build(titulo, texto_atual)

    def _build(self, titulo: str, texto_atual: str) -> None:
        lay = QVBoxLayout(self)

        if self._modo_custom:
            self.ed_titulo = QLineEdit(titulo)
            self.ed_titulo.setPlaceholderText("Título da cláusula *")
            lay.addWidget(self.ed_titulo)
        else:
            lay.addWidget(QLabel(f"<b>{titulo}</b>"))

        lay.addWidget(QLabel("Texto da cláusula:"))
        self.ed_texto = QTextEdit()
        self.ed_texto.setPlainText(texto_atual)
        self.ed_texto.setMinimumHeight(200)
        self.ed_texto.setFontFamily("Courier New")
        lay.addWidget(self.ed_texto)

        lbl_hint = QLabel(
            "<small>Placeholders não resolvidos aparecem entre chaves { }. "
            "Edite o texto livremente — apenas este contrato será afetado.</small>"
        )
        lbl_hint.setWordWrap(True)
        lbl_hint.setStyleSheet("color: #888;")
        lay.addWidget(lbl_hint)

        btns_lay = QHBoxLayout()
        if not self._modo_custom:
            btn_restaurar = QPushButton("Restaurar texto original")
            btn_restaurar.clicked.connect(self._restaurar)
            btns_lay.addWidget(btn_restaurar)
        btns_lay.addStretch()
        lay.addLayout(btns_lay)

        btns = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._salvar)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _restaurar(self) -> None:
        texto = self._texto_original
        for k, v in self._substituicoes.items():
            texto = texto.replace(k, v)
        self.ed_texto.setPlainText(texto)

    def _salvar(self) -> None:
        if self._modo_custom and hasattr(self, "ed_titulo"):
            t = self.ed_titulo.text().strip()
            if not t:
                QMessageBox.warning(self, "Campo obrigatório", "Informe o título.")
                return
            self.titulo_resultado = t
        self.texto_resultado = self.ed_texto.toPlainText()
        self.accept()


# ===========================================================================
# Widget de cláusula individual
# ===========================================================================

class _WidgetClausula(QWidget):
    """Widget que representa uma cláusula na lista: checkbox/radio + parâmetros."""

    toggled = Signal(object, bool)  # (self, marcada)

    def __init__(self, clausula, substituicoes: dict[str, str],
                 usar_radio: bool = False, grupo_btn: QButtonGroup | None = None,
                 clausula_id: int | None = None, titulo_override: str | None = None,
                 conteudo_override: str | None = None, custom: bool = False,
                 parent=None):
        super().__init__(parent)
        self._clausula = clausula  # Clausula ORM ou None para custom
        self._clausula_id = clausula_id if clausula_id is not None else (clausula.id if clausula else None)
        self._substituicoes = substituicoes
        self._custom = custom
        self._disabled_by: set[str] = set()
        self._substituida_por: str | None = None
        self._texto_editado: str | None = None
        self._usar_radio = usar_radio

        self._titulo = titulo_override or (clausula.titulo if clausula else "")
        self._conteudo_original = conteudo_override or (clausula.conteudo if clausula else "")
        self._ordem_padrao = clausula.ordem_padrao if clausula else 999

        self._build(usar_radio, grupo_btn)

    def _build(self, usar_radio: bool, grupo_btn: QButtonGroup | None) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 2, 4, 2)
        lay.setSpacing(2)

        linha = QHBoxLayout()

        if usar_radio:
            self._selector = QRadioButton(self._titulo)
        else:
            self._selector = QCheckBox(self._titulo)

        if grupo_btn is not None:
            grupo_btn.addButton(self._selector)

        if self._clausula and not self._custom:
            if self._clausula.obrigatoria and not usar_radio:
                self._selector.setChecked(True)
                self._selector.setEnabled(False)
                badge = QLabel("<small>[obrig]</small>")
                badge.setStyleSheet("color: #00B89A; font-size: 10px;")
                linha.addWidget(badge)
        elif self._custom:
            badge = QLabel("<small>[custom]</small>")
            badge.setStyleSheet("color: #f39c12; font-size: 10px;")
            linha.addWidget(badge)

        self._selector.toggled.connect(self._on_toggled)
        linha.addWidget(self._selector, 1)

        btn_editar = QPushButton("Editar")
        btn_editar.setFlat(True)
        btn_editar.setFixedWidth(56)
        btn_editar.setStyleSheet("color: #00B89A; font-size: 11px;")
        btn_editar.clicked.connect(self._abrir_edicao)
        linha.addWidget(btn_editar)

        lay.addLayout(linha)

        # Widget de parâmetros (visível só quando marcado)
        params = self._clausula.get_parametros() if self._clausula else []
        self._params_widget = self._criar_params_widget(params)
        if self._params_widget:
            self._params_widget.setVisible(self._selector.isChecked())
            lay.addWidget(self._params_widget)
            self._params_fields: list[tuple[str, QWidget]] = getattr(self._params_widget, "_fields", [])

        # Label de "substituída por"
        self._lbl_substituida = QLabel()
        self._lbl_substituida.setStyleSheet("color: #888; font-size: 10px; font-style: italic;")
        self._lbl_substituida.setVisible(False)
        lay.addWidget(self._lbl_substituida)

    def _criar_params_widget(self, params: list[dict]) -> QWidget | None:
        if not params:
            return None
        w = QWidget()
        form = QFormLayout(w)
        form.setContentsMargins(24, 0, 0, 4)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        fields: list[tuple[str, QWidget]] = []
        for p in params:
            chave = p.get("chave", "")
            label = p.get("label", chave)
            tipo = p.get("tipo", "text")
            default = p.get("default", "")
            opcoes = p.get("opcoes", [])

            if tipo == "text":
                field = QLineEdit()
                field.setPlaceholderText(label)
                if default:
                    field.setText(str(default))
            elif tipo == "number":
                field = DoubleSpinBoxSemScroll()
                field.setRange(0, 999_999)
                if default:
                    try:
                        field.setValue(float(default))
                    except (ValueError, TypeError):
                        pass
            elif tipo == "date":
                field = QDateEdit(QDate.currentDate())
                field.setCalendarPopup(True)
            elif tipo == "select":
                field = QComboBox()
                field.addItems(opcoes)
                if default in opcoes:
                    field.setCurrentText(str(default))
            else:
                field = QLineEdit()

            form.addRow(f"{label}:", field)
            fields.append((chave, field))

        w._fields = fields  # type: ignore[attr-defined]
        return w

    def _on_toggled(self, marcado: bool) -> None:
        if self._params_widget:
            self._params_widget.setVisible(marcado)
        self.toggled.emit(self, marcado)

    def _abrir_edicao(self) -> None:
        texto_atual = self._texto_editado or self._texto_com_substituicoes()
        dlg = DialogoEditarTextoClausula(
            titulo=self._titulo,
            texto_original=self._conteudo_original,
            texto_atual=texto_atual,
            substituicoes=self._substituicoes,
            modo_custom=self._custom,
            parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            self._texto_editado = dlg.texto_resultado
            if self._custom:
                self._titulo = dlg.titulo_resultado
                self._selector.setText(self._titulo)

    def _texto_com_substituicoes(self) -> str:
        texto = self._conteudo_original
        for k, v in self._substituicoes.items():
            texto = texto.replace(k, v)
        return texto

    # --- interface pública ---------------------------------------------------

    def marcada(self) -> bool:
        if self._substituida_por is not None:
            return False
        return self._selector.isChecked()

    def titulo(self) -> str:
        return self._titulo

    def texto_final(self) -> str:
        base = self._texto_editado if self._texto_editado is not None else self._texto_com_substituicoes()
        # Aplicar valores dos campos de parâmetros preenchidos pelo operador
        params_fields = getattr(self, "_params_fields", [])
        for chave, field in params_fields:
            if hasattr(field, "text"):
                valor = field.text()
            elif hasattr(field, "currentText"):
                valor = field.currentText()
            elif hasattr(field, "value"):
                valor = str(field.value())
            elif hasattr(field, "date"):
                d = field.date()
                valor = f"{d.day():02d}/{d.month():02d}/{d.year()}"
            else:
                continue
            if valor:
                base = base.replace(f"{{{chave}}}", valor)
        return base

    def marcar(self, marcada: bool) -> None:
        self._selector.setChecked(marcada)

    def valores_parametros(self) -> dict:
        """Extrai os valores brutos preenchidos pelo operador nos campos de parâmetro."""
        valores: dict = {}
        for chave, field in getattr(self, "_params_fields", []):
            if hasattr(field, "text"):
                valores[chave] = field.text()
            elif hasattr(field, "currentText"):
                valores[chave] = field.currentText()
            elif hasattr(field, "value"):
                valores[chave] = field.value()
            elif hasattr(field, "date"):
                d = field.date()
                valores[chave] = f"{d.day():02d}/{d.month():02d}/{d.year()}"
        return valores

    def definir_valores_parametros(self, valores: dict) -> None:
        """Repopula os campos de parâmetro a partir de valores salvos e força
        o texto final a ser recalculado a partir deles (em vez do texto editado)."""
        for chave, field in getattr(self, "_params_fields", []):
            if chave not in valores:
                continue
            valor = valores[chave]
            if hasattr(field, "setText"):
                field.setText(str(valor))
            elif hasattr(field, "setCurrentText"):
                field.setCurrentText(str(valor))
            elif hasattr(field, "setValue"):
                try:
                    field.setValue(float(valor))
                except (TypeError, ValueError):
                    pass
            elif hasattr(field, "setDate"):
                try:
                    d_, m_, a_ = (int(x) for x in str(valor).split("/"))
                    field.setDate(QDate(a_, m_, d_))
                except Exception:
                    pass
        self._texto_editado = None
        if self._params_widget:
            self._params_widget.setVisible(self._selector.isChecked())

    def restaurar_de_contrato(self, cc) -> None:
        """Restaura este widget a partir de uma ContratoClausula salva.

        Diagnóstico: o texto final salvo já vem com os parâmetros substituídos,
        então não dá pra extrair os valores originais de volta de forma confiável.
        Por isso a coluna `parametros_valores` (JSON) guarda os valores brutos —
        quando presente, repopula os campos e deixa texto_final() recalcular a
        partir deles; contratos antigos sem a coluna usam o texto final salvo
        diretamente, como texto editado (sem reconstrução de parâmetros).
        """
        self.marcar(True)
        valores = None
        if getattr(cc, "parametros_valores", None):
            try:
                valores = json.loads(cc.parametros_valores)
            except (TypeError, ValueError):
                valores = None
        if valores and getattr(self, "_params_fields", None):
            self.definir_valores_parametros(valores)
        else:
            self._texto_editado = cc.conteudo_final

    def ordem_atual(self) -> int:
        return self._ordem_padrao

    def clausula_id(self) -> int | None:
        return self._clausula_id

    def eh_obrigatoria(self) -> bool:
        return bool(self._clausula and self._clausula.obrigatoria and not self._usar_radio)

    def get_conflitos_com(self) -> list[str]:
        return self._clausula.get_conflitos_com() if self._clausula else []

    def get_substitui(self) -> list[str]:
        return self._clausula.get_substitui() if self._clausula else []

    # --- controle de estado externo -----------------------------------------

    def desabilitar(self, por_titulo: str) -> None:
        self._disabled_by.add(por_titulo)
        if not self.eh_obrigatoria() and not self._usar_radio:
            # Regra: QRadioButton dentro de grupo nunca recebe setEnabled(False)
            self._selector.setEnabled(False)
            self._selector.setChecked(False)
            self._selector.setToolTip(f"Incompatível com '{por_titulo}'")

    def habilitar(self, por_titulo: str) -> None:
        self._disabled_by.discard(por_titulo)
        if not self._disabled_by and self._substituida_por is None:
            self._selector.setEnabled(True)
            self._selector.setToolTip("")

    def marcar_substituida(self, por_titulo: str) -> None:
        self._substituida_por = por_titulo
        self._selector.setChecked(False)
        self._selector.setEnabled(False)
        self._lbl_substituida.setText(f"↳ Substituída por '{por_titulo}'")
        self._lbl_substituida.setVisible(True)

    def desmarcar_substituida(self) -> None:
        self._substituida_por = None
        if not self._disabled_by:
            self._selector.setEnabled(True)
        self._lbl_substituida.setVisible(False)

    def forcar_marcada(self, obrigatoria: bool = True) -> None:
        """Força o widget como marcado e, se obrigatoria, bloqueia a edição."""
        self._selector.setChecked(True)
        if obrigatoria:
            self._selector.setEnabled(False)


# ===========================================================================
# Página de cláusulas
# ===========================================================================

class PaginaClausulas(QWizardPage):
    def __init__(self, tipo: str, subtipo: str | None, parent=None):
        super().__init__(parent)
        self._tipo = tipo
        self._subtipo = subtipo
        self._iniciado = False
        self._widgets: list[_WidgetClausula] = []
        self._widgets_por_titulo: dict[str, _WidgetClausula] = {}
        self._grupos: dict[str, QButtonGroup] = {}
        self._dados_pendentes_restaurar = None
        self.setTitle("Cláusulas do Contrato")
        self._build_shell()

    def _build_shell(self) -> None:
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Marque as cláusulas que deseja incluir. "
                             "Cláusulas obrigatórias já estão marcadas."))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._container = QWidget()
        self._container_lay = QVBoxLayout(self._container)
        self._container_lay.setSpacing(2)
        self._container_lay.setContentsMargins(4, 4, 4, 4)
        self._container_lay.addStretch()
        scroll.setWidget(self._container)
        lay.addWidget(scroll)

        btn_custom = QPushButton("+ Adicionar cláusula personalizada")
        btn_custom.clicked.connect(self._adicionar_custom)
        lay.addWidget(btn_custom)

    def initializePage(self) -> None:
        if self._iniciado:
            return
        self._iniciado = True
        self._substituicoes = _coletar_substituicoes_auto(self.wizard())
        self._carregar_clausulas()
        self._verificar_torna()
        self._verificar_fiador()
        if self._dados_pendentes_restaurar is not None:
            self._aplicar_restauracao(self._dados_pendentes_restaurar)
            self._dados_pendentes_restaurar = None

    def preencher(self, contrato) -> None:
        """Agenda a restauração da lista de cláusulas a partir de um contrato salvo.

        Diagnóstico: a lista de widgets é reconstruída do zero em
        initializePage() (depende de _carregar_clausulas(), _verificar_torna()
        e _verificar_fiador(), que só fazem sentido depois que as páginas
        anteriores do wizard já têm dados). Por isso não dá pra aplicar a
        restauração aqui diretamente — guardamos o contrato e aplicamos ao
        final de initializePage(), quando os widgets já existem.
        """
        self._dados_pendentes_restaurar = contrato

    def _aplicar_restauracao(self, contrato) -> None:
        salvas = {cc.titulo.upper(): cc for cc in contrato.clausulas}
        for w in self._widgets:
            titulo_upper = w.titulo().upper()
            cc = salvas.pop(titulo_upper, None)
            if cc is not None:
                w.restaurar_de_contrato(cc)
            elif not w.eh_obrigatoria():
                w.marcar(False)

        # O que sobrou em `salvas` não tem widget correspondente na lista atual
        # (cláusula personalizada, ou cláusula mestre desativada/removida desde
        # que o contrato foi salvo) — recriar como cláusula personalizada para
        # não perder o conteúdo já gerado.
        for cc in salvas.values():
            self._recriar_clausula_personalizada(cc.titulo, cc.conteudo_final)

    def _recriar_clausula_personalizada(self, titulo: str, texto: str) -> None:
        w = _WidgetClausula(
            clausula=None,
            substituicoes=self._substituicoes,
            usar_radio=False,
            grupo_btn=None,
            clausula_id=None,
            titulo_override=titulo,
            conteudo_override=texto,
            custom=True,
            parent=self._container,
        )
        w._texto_editado = texto
        w.toggled.connect(self._on_clausula_toggled)
        w.marcar(True)
        self._widgets.append(w)
        self._widgets_por_titulo[titulo.upper()] = w
        count = self._container_lay.count()
        self._container_lay.insertWidget(count - 1, w)

    def _carregar_clausulas(self) -> None:
        from atalaia.modules.contratos import service

        clausulas = service.listar_clausulas(self._tipo)

        # Remove o stretch ao final para inserir widgets antes
        count = self._container_lay.count()
        if count > 0:
            item = self._container_lay.itemAt(count - 1)
            if item and item.spacerItem():
                self._container_lay.removeItem(item)

        grupo_atual: str | None = None
        sep_adicionado = False

        for c in clausulas:
            usar_radio = bool(c.grupo_radio)
            grp = None

            if usar_radio:
                if c.grupo_radio != grupo_atual:
                    # Separador antes de novo grupo
                    if grupo_atual is not None:
                        self._adicionar_separador()
                    self._adicionar_separador()
                    grupo_atual = c.grupo_radio
                    if c.grupo_radio not in self._grupos:
                        self._grupos[c.grupo_radio] = QButtonGroup(self)
                grp = self._grupos[c.grupo_radio]
            else:
                if grupo_atual is not None:
                    self._adicionar_separador()
                    grupo_atual = None

            w = _WidgetClausula(
                clausula=c,
                substituicoes=self._substituicoes,
                usar_radio=usar_radio,
                grupo_btn=grp,
                parent=self._container,
            )
            w.toggled.connect(self._on_clausula_toggled)
            self._widgets.append(w)
            self._widgets_por_titulo[c.titulo.upper()] = w
            self._container_lay.addWidget(w)

        self._container_lay.addStretch()

    def _adicionar_separador(self) -> None:
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #444;")
        self._container_lay.addWidget(sep)

    def _on_clausula_toggled(self, widget: _WidgetClausula, marcada: bool) -> None:
        titulo_upper = widget.titulo().upper()

        # Regra 2 — conflitos
        for titulo_conflito in widget.get_conflitos_com():
            alvo = self._widgets_por_titulo.get(titulo_conflito.upper())
            if alvo is None:
                continue
            if marcada:
                if alvo.eh_obrigatoria():
                    resp = QMessageBox.warning(
                        self, "Conflito com cláusula obrigatória",
                        f"A cláusula '{widget.titulo()}' conflita com "
                        f"'{alvo.titulo()}' (obrigatória).\n"
                        "Deseja continuar assim mesmo?",
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
                    )
                    if resp == QMessageBox.No:
                        widget._selector.blockSignals(True)
                        widget._selector.setChecked(False)
                        widget._selector.blockSignals(False)
                        return
                alvo.desabilitar(widget.titulo())
            else:
                alvo.habilitar(widget.titulo())

        # Regra 3 — substituição
        for titulo_sub in widget.get_substitui():
            alvo = self._widgets_por_titulo.get(titulo_sub.upper())
            if alvo is None:
                continue
            if marcada:
                alvo.marcar_substituida(widget.titulo())
            else:
                alvo.desmarcar_substituida()

    def _verificar_fiador(self) -> None:
        """Integração fiador: oculta ou força cláusula conforme PaginaFiador."""
        if self._tipo not in ("locacao_residencial", "locacao_comercial"):
            return
        try:
            pg_fiador = self.wizard().page(_PG_FIADOR)
            if pg_fiador is None:
                return
            tem = pg_fiador.tem_fiador()
            widget_fiador = self._widgets_por_titulo.get("FIADOR")
            if widget_fiador is None:
                return
            if tem:
                widget_fiador.forcar_marcada(obrigatoria=True)
            else:
                widget_fiador.setVisible(False)
        except Exception:
            pass

    def _verificar_torna(self) -> None:
        """Regra 5 — permuta: habilita/desabilita cláusula de torna conforme valores."""
        if self._tipo != "permuta":
            return
        try:
            pg_bem1 = self.wizard().page(8)
            pg_bem2 = self.wizard().page(9)
            if not pg_bem1 or not pg_bem2:
                return
            v1 = pg_bem1.dados().get("valor_declarado", 0)
            v2 = pg_bem2.dados().get("valor_declarado", 0)
            torna_widget = self._widgets_por_titulo.get("TORNA")
            if torna_widget is None:
                return
            if abs(v1 - v2) < 0.01:
                torna_widget.desabilitar("Valores iguais")
                torna_widget._selector.setToolTip("Valores iguais — torna não aplicável")
            else:
                torna_widget.habilitar("Valores iguais")
                diff = abs(v1 - v2)
                quem_paga = "Permutante 2" if v1 > v2 else "Permutante 1"
                torna_widget._selector.setToolTip(
                    f"{quem_paga} paga R$ {diff:,.2f} de torna (editável)"
                )
                if torna_widget._params_widget:
                    for chave, field in getattr(torna_widget._params_widget, "_fields", []):
                        if isinstance(field, QDoubleSpinBox):
                            field.setValue(diff)
                        if isinstance(field, QLineEdit) and "quem" in chave.lower():
                            field.setText(quem_paga)
        except Exception:
            pass

    def _adicionar_custom(self) -> None:
        dlg = DialogoEditarTextoClausula(
            titulo="",
            texto_original="",
            texto_atual="",
            substituicoes=self._substituicoes,
            modo_custom=True,
            parent=self,
        )
        if dlg.exec() != QDialog.Accepted:
            return
        if not dlg.titulo_resultado.strip():
            return
        w = _WidgetClausula(
            clausula=None,
            substituicoes=self._substituicoes,
            usar_radio=False,
            grupo_btn=None,
            clausula_id=None,
            titulo_override=dlg.titulo_resultado,
            conteudo_override=dlg.texto_resultado,
            custom=True,
            parent=self._container,
        )
        w.toggled.connect(self._on_clausula_toggled)
        w._selector.setChecked(True)
        self._widgets.append(w)
        # Insere antes do stretch final
        count = self._container_lay.count()
        self._container_lay.insertWidget(count - 1, w)

    def nextId(self) -> int:
        return _PG_TESTEMUNHAS

    def dados(self) -> list[dict]:
        """Retorna lista de cláusulas selecionadas com texto final."""
        # Obtém qtd de partes para ajuste gramatical
        qtds_papel: dict[str, int] = {}
        try:
            pg_a = self.wizard().page(_PG_PARTE_A)
            pg_b = self.wizard().page(_PG_PARTE_B)
            tipo = self.wizard().tipo
            keys = _PAPEL_KEYS.get(tipo, ("parte_a", "parte_b"))
            if pg_a:
                qtds_papel[keys[0]] = len(pg_a.dados())
            if pg_b:
                qtds_papel[keys[1]] = len(pg_b.dados())
        except Exception:
            pass

        tipo = getattr(self.wizard(), "tipo", "")
        keys = _PAPEL_KEYS.get(tipo, ("parte_a", "parte_b"))

        resultado = []
        for i, w in enumerate(self._widgets):
            if not w.marcada():
                continue
            texto = w.texto_final()
            # Ajuste gramatical por papel
            for papel, qtd in qtds_papel.items():
                texto = _ajustar_numero_gramatical(texto, papel, qtd)
            valores_params = w.valores_parametros()
            resultado.append({
                "clausula_id": w.clausula_id(),
                "ordem": w.ordem_atual() if not w._custom else 500 + i,
                "titulo": w.titulo(),
                "conteudo_final": texto,
                "parametros_valores": json.dumps(valores_params, ensure_ascii=False) if valores_params else None,
            })
        return resultado
