from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from atalaia.modules.servicos import service
from atalaia.modules.servicos.utils import abrir_arquivo


def _obter_nome_empresa() -> str:
    try:
        from atalaia.modules.configuracoes.service import obter_config
        return obter_config("nome_empresa") or ""
    except Exception:
        return ""


def _obter_cnpj_empresa() -> str:
    try:
        from atalaia.modules.configuracoes.service import obter_config
        return obter_config("cnpj") or ""
    except Exception:
        return ""


def _obter_endereco_empresa() -> str:
    try:
        from atalaia.modules.configuracoes.service import obter_config
        return obter_config("endereco") or ""
    except Exception:
        return ""


def _listar_clientes() -> list[tuple[int, str]]:
    try:
        from atalaia.modules.clientes.service import listar_clientes
        clientes = listar_clientes(apenas_ativos=True)
        return [(c.id, c.nome) for c in clientes]
    except Exception:
        return []


def _numero_por_extenso(valor: str) -> str:
    """Conversão simples centavos → extenso (apenas valores inteiros até 999.999)."""
    try:
        v = float(valor.replace(",", "."))
        inteiro = int(v)
        centavos = round((v - inteiro) * 100)

        unidades = ["", "um", "dois", "três", "quatro", "cinco",
                    "seis", "sete", "oito", "nove", "dez",
                    "onze", "doze", "treze", "quatorze", "quinze",
                    "dezesseis", "dezessete", "dezoito", "dezenove"]
        dezenas = ["", "", "vinte", "trinta", "quarenta", "cinquenta",
                   "sessenta", "setenta", "oitenta", "noventa"]
        centenas_lst = ["", "cem", "duzentos", "trezentos", "quatrocentos",
                        "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"]

        def _conv(n: int) -> str:
            if n == 0:
                return "zero"
            if n < 20:
                return unidades[n]
            if n < 100:
                resto = n % 10
                return dezenas[n // 10] + (" e " + unidades[resto] if resto else "")
            if n < 1000:
                c = n // 100
                resto = n % 100
                base = "cem" if resto == 0 and c == 1 else centenas_lst[c]
                return base + (" e " + _conv(resto) if resto else "")
            mil = n // 1000
            resto = n % 1000
            base = "mil" if mil == 1 else _conv(mil) + " mil"
            return base + (" e " + _conv(resto) if resto else "")

        partes = [_conv(inteiro) + (" real" if inteiro == 1 else " reais")]
        if centavos:
            partes.append(_conv(centavos) + (" centavo" if centavos == 1 else " centavos"))
        return " e ".join(partes)
    except Exception:
        return ""


class DialogoRecibo(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gerar Recibo — Atalaia")
        self.setMinimumWidth(500)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        # Cliente — combo ou texto livre
        self._combo_cliente = QComboBox()
        self._combo_cliente.addItem("— Digitar nome manualmente —", None)
        for cid, cnome in _listar_clientes():
            self._combo_cliente.addItem(cnome, cid)
        self._combo_cliente.currentIndexChanged.connect(self._on_cliente_mudou)
        form.addRow("Cliente (cadastrado)", self._combo_cliente)

        self._nome_cliente = QLineEdit()
        self._nome_cliente.setPlaceholderText("Nome do cliente")
        form.addRow("Nome (manual)", self._nome_cliente)

        self._documento_cliente = QLineEdit()
        self._documento_cliente.setPlaceholderText("CPF / CNPJ (opcional)")
        form.addRow("CPF/CNPJ", self._documento_cliente)

        self._descricao = QLineEdit()
        self._descricao.setPlaceholderText("Ex: Impressão de documentos, encadernação...")
        form.addRow("Descrição do serviço *", self._descricao)

        self._valor = QLineEdit()
        self._valor.setPlaceholderText("0,00")
        form.addRow("Valor (R$) *", self._valor)

        self._forma_pag = QComboBox()
        self._forma_pag.addItems(["Dinheiro", "PIX", "Débito", "Crédito", "Transferência"])
        form.addRow("Forma de pagamento", self._forma_pag)

        self._data = QDateEdit()
        self._data.setCalendarPopup(True)
        self._data.setDisplayFormat("dd/MM/yyyy")
        self._data.setDate(QDate.currentDate())
        form.addRow("Data", self._data)

        root.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Gerar Recibo")
        buttons.accepted.connect(self._gerar)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_cliente_mudou(self, idx: int) -> None:
        cid = self._combo_cliente.currentData()
        if cid is not None:
            self._nome_cliente.setText(self._combo_cliente.currentText())
            self._nome_cliente.setEnabled(False)
        else:
            self._nome_cliente.clear()
            self._nome_cliente.setEnabled(True)

    def _gerar(self) -> None:
        desc = self._descricao.text().strip()
        valor = self._valor.text().strip()
        if not desc or not valor:
            QMessageBox.warning(self, "Campos obrigatórios",
                                "Preencha a descrição do serviço e o valor.")
            return

        cid = self._combo_cliente.currentData()
        nome_cli = self._nome_cliente.text().strip() or self._combo_cliente.currentText()
        if nome_cli == "— Digitar nome manualmente —":
            nome_cli = self._nome_cliente.text().strip()
        nome_cli = nome_cli.upper()

        numero = service.proximo_numero_recibo()
        dados = {
            "numero_recibo":     f"{numero:04d}",
            "data":              self._data.date().toString("dd/MM/yyyy"),
            "nome_cliente":      nome_cli,
            "documento_cliente": self._documento_cliente.text().strip() or "—",
            "descricao_servico": desc,
            "valor":             valor,
            "valor_extenso":     _numero_por_extenso(valor),
            "forma_pagamento":   self._forma_pag.currentText(),
            "nome_empresa":      _obter_nome_empresa() or "Atalaia",
            "cnpj_empresa":      _obter_cnpj_empresa() or "—",
            "endereco_empresa":  _obter_endereco_empresa() or "—",
            "cliente_id":        cid,
        }

        from atalaia.config_local import get_pasta_docs
        from atalaia.utils.diretorios import pasta_para_tipo

        pasta_raiz = get_pasta_docs()
        if pasta_raiz is None:
            QMessageBox.warning(
                self, "Pasta não configurada",
                "Configure a pasta de documentos em Configurações → Interface "
                "antes de gerar documentos.",
            )
            return

        sub = pasta_para_tipo("recibo")
        caminho_destino = pasta_raiz / sub
        if not caminho_destino.exists():
            QMessageBox.warning(
                self, "Subdiretório não encontrado",
                f"A pasta '{sub}' não existe em:\n{pasta_raiz}\n\n"
                "Use Configurações → Interface → Verificar / Criar Estrutura.",
            )
            return

        try:
            resultado = service.gerar_recibo(dados, caminho_destino)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao gerar recibo", str(e))
            return

        msg = f"Recibo nº {numero:04d} gerado!\n\nArquivo: {resultado['docx']}"
        if resultado.get("pdf"):
            msg += f"\nPDF: {resultado['pdf']}"

        resp = QMessageBox.information(
            self, "Sucesso", msg + "\n\nDeseja abrir o arquivo?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if resp == QMessageBox.Yes:
            path = resultado.get("pdf") or resultado["docx"]
            try:
                abrir_arquivo(path)
            except Exception:
                pass
        self.accept()
