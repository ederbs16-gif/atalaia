# PROMPT — PDV: Reformulação Completa de Layout e Fluidez de Operação

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição (arquivos completos):
- `src/atalaia/modules/pdv/ui/tela_pdv.py`
- `src/atalaia/modules/pdv/service.py` (ou equivalente)
- `src/atalaia/modules/pdv/models.py` (ou equivalente)
- `src/atalaia/config_local.py`

Use `think hard`. Este prompt reformula o PDV integralmente: layout, fluxo de
operação, teclas de atalho, busca de produto, pagamento misto e recuperação
de venda interrompida.

---

## PARTE 1 — Recuperação de venda interrompida (persistence)

Esta é a funcionalidade mais crítica e deve ser implementada PRIMEIRO, pois
afeta o modelo de dados.

### 1.1 Estado da venda em andamento

Verificar se a tabela de vendas já tem um campo de status. Se não:

```bash
alembic revision --autogenerate -m "add_status_venda_e_pagamentos_parciais"
```

A migration deve garantir:
- `vendas.status`: ENUM ou VARCHAR com valores `'em_andamento'`, `'em_finalizacao'`, `'finalizada'`, `'cancelada'`
- `vendas.status` padrão: `'em_andamento'`
- Tabela `pagamentos_venda` (se não existir): registra cada pagamento parcial
  - `id`, `venda_id` FK, `forma` (dinheiro/pix/cartao_debito/cartao_credito),
    `valor`, `criado_em`

Revisar migration antes de aplicar.

### 1.2 Persistência em tempo real

A cada item adicionado/removido da venda, persistir imediatamente no banco.
A venda deve existir no banco desde o primeiro item adicionado, com
`status='em_andamento'`.

```python
# Em service.py — chamar após cada modificação na venda:
def salvar_estado_venda(venda_id: int, itens: list[dict]) -> None:
    """Atualiza os itens da venda em andamento no banco."""
    # UPDATE atômico dos itens da venda atual
```

Ao registrar um pagamento parcial:
```python
def registrar_pagamento_parcial(venda_id: int, forma: str, valor: float) -> None:
    """Insere em pagamentos_venda e atualiza status para 'em_finalizacao'."""
```

### 1.3 Detecção e recuperação ao iniciar o PDV

Em `tela_pdv.py`, no `__init__` ou `showEvent`, verificar vendas pendentes:

```python
def _verificar_venda_pendente(self):
    from atalaia.modules.pdv.service import buscar_venda_pendente
    venda = buscar_venda_pendente()  # busca status IN ('em_andamento','em_finalizacao')
    if not venda:
        return

    if venda.status == 'em_finalizacao':
        # Recuperação automática — sem pergunta
        self._restaurar_venda(venda)
        QMessageBox.information(self, "Venda Restaurada",
            f"Venda #{venda.id} restaurada automaticamente.\n"
            f"Já pago: R$ {venda.total_pago:.2f}  |  "
            f"Restante: R$ {venda.total_restante:.2f}")

    elif venda.status == 'em_andamento':
        resp = QMessageBox.question(self, "Venda em Andamento",
            f"Existe uma venda em andamento com {len(venda.itens)} "
            f"item(ns) no valor de R$ {venda.total:.2f}.\n\nDeseja recuperá-la?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if resp == QMessageBox.StandardButton.Yes:
            self._restaurar_venda(venda)
        else:
            from atalaia.modules.pdv.service import cancelar_venda
            cancelar_venda(venda.id)  # soft-delete, sem mexer no estoque
```

```python
def _restaurar_venda(self, venda):
    """Preenche a tela do PDV com os dados da venda recuperada."""
    self._venda_atual_id = venda.id
    self._itens = venda.itens  # lista de dicts
    self._pagamentos_parciais = venda.pagamentos  # lista de pagamentos já feitos
    self._atualizar_lista_itens()
    self._atualizar_totais()
    if self._pagamentos_parciais:
        self._entrar_modo_finalizacao()
```

---

## PARTE 2 — Layout reformulado do PDV

### 2.1 Estrutura geral da tela

```
┌─────────────────────────────────────────────────────────────────────┐
│  FRENTE DE CAIXA — ATALAIA          Cód. Venda: 0059        Fechar │
├─────────────────────────────────────────────────────────────────────┤
│ F2 Procurar │ F3 Busca Cliente │ F4 Cancela Item │ F5 Cancela      │
│ Venda │ F6 Consulta Preço │ F7 Finaliza Venda │ F8 Importar Orç.  │
├───────────────────────────────────┬─────────────────────────────────┤
│                                   │  Cód. Barras / Produto:         │
│  LISTA DE ITENS DA VENDA          │  [_____________________________]│
│  (fonte 16pt, tabela grande)      │                                 │
│                                   │  Qtd:    [___] X  R$ [_______] │
│  # | Produto | Qtd | Preço | Tot  │  Desc:   [___] %  Tot:[_______]│
│  1 | sapato  |  1  | 3,00  | 3,00 │                    [  LANÇAR  ] │
│  2 | ...     |                   │                                 │
│  ...                              │  ─────────────────────────────  │
│                                   │  TOTAL DA VENDA:                │
│                                   │  ┌─────────────────────────┐   │
│                                   │  │        R$ 3,00          │   │
│                                   │  │  (fonte 48pt, destaque) │   │
│                                   │  └─────────────────────────┘   │
│                                   │                                 │
│                                   │  ─────────────────────────────  │
│                                   │  PAGAMENTO:                     │
│                                   │  [Dinheiro▼] R$[_______] [+]  │
│                                   │  Pago: R$ 0,00                  │
│                                   │  Restante: R$ 3,00              │
│                                   │  Troco: R$ 0,00                 │
│                                   │  [  FINALIZAR VENDA (F7)  ]    │
└───────────────────────────────────┴─────────────────────────────────┘
```

### 2.2 Barra de atalhos

Barra horizontal fixa no topo (abaixo do título) com os atalhos visíveis:

```python
ATALHOS = [
    ("F2", "Procurar"),
    ("F3", "Busca Cliente"),
    ("F4", "Cancela Item"),
    ("F5", "Cancela Venda"),
    ("F6", "Consulta Preço"),
    ("F7", "Finaliza Venda"),
    ("F8", "Importar Orçamento"),
]
```

Exibir como labels com separador `│` entre eles. Estilo compacto, fonte 11pt.

Instalar os atalhos via `QShortcut`:
```python
from PySide6.QtGui import QShortcut, QKeySequence

QShortcut(QKeySequence("F2"), self).activated.connect(self._abrir_busca_produto)
QShortcut(QKeySequence("F3"), self).activated.connect(self._buscar_cliente)
QShortcut(QKeySequence("F4"), self).activated.connect(self._cancelar_item)
QShortcut(QKeySequence("F5"), self).activated.connect(self._cancelar_venda)
QShortcut(QKeySequence("F6"), self).activated.connect(self._consultar_preco)
QShortcut(QKeySequence("F7"), self).activated.connect(self._finalizar_venda)
QShortcut(QKeySequence("F8"), self).activated.connect(self._importar_orcamento)
```

### 2.3 Lista de itens da venda

`QTableWidget` com fonte 16pt:
```python
fonte = QFont()
fonte.setPointSize(16)
self._tabela_itens.setFont(fonte)
self._tabela_itens.verticalHeader().setDefaultSectionSize(36)
```

Colunas: `#` (40px), `Produto` (expansível), `Qtd` (60px), `Preço` (100px),
`Desc` (70px), `Total` (100px).

Linha selecionada destacada. Duplo clique na linha abre edição de quantidade.

### 2.4 Área de entrada de produto

**Campo de código de barras/produto:**
- `QLineEdit` principal, sempre com foco quando PDV está em modo de digitação
- Ao pressionar Enter com código de barras → busca por código exato
- Se não encontrar por código → abre `DialogoBuscaProduto` automaticamente
- Após selecionar produto (por código ou busca): cursor vai para campo **Quantidade**

**Campo Quantidade:**
- `QSpinBox` (sem scroll do mouse — usar `SpinBoxSemScroll` já criado)
- Valor padrão: 1
- Ao pressionar Enter: adiciona o item à venda e retorna foco para campo de código

**Botão LANÇAR:**
- Equivalente a pressionar Enter no campo Quantidade
- Adiciona item e retorna foco para código de barras

### 2.5 Total da venda em destaque

```python
self._label_total = QLabel("R$ 0,00")
self._label_total.setStyleSheet("""
    QLabel {
        font-size: 48px;
        font-weight: bold;
        color: #FF6600;
        background: #1a1a1a;
        border: 2px solid #FF6600;
        border-radius: 8px;
        padding: 8px 16px;
    }
""")
self._label_total.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
```

### 2.6 Tamanho de fonte configurável

Em `config_local.py`, seção `[pdv]`, chave `fonte_itens` (padrão: 16).
Carregar no início do PDV:
```python
tamanho_fonte = int(config.get("pdv", "fonte_itens", fallback="16"))
```

---

## PARTE 3 — Busca de produto reformulada

Substituir o dropdown atual por `DialogoBuscaProduto(QDialog)`:

```python
class DialogoBuscaProduto(QDialog):
    produto_selecionado = Signal(dict)  # emite dict do produto

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Buscar Produto")
        self.setMinimumSize(700, 500)

        # Campo de busca
        self._busca = QLineEdit()
        self._busca.setPlaceholderText("Digite o nome ou código do produto...")
        self._busca.textChanged.connect(self._filtrar)

        # Tabela de resultados
        self._tabela = QTableWidget()
        self._tabela.setColumnCount(4)
        self._tabela.setHorizontalHeaderLabels(
            ["Código", "Produto", "Estoque", "Preço"]
        )
        self._tabela.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self._tabela.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self._tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tabela.doubleClicked.connect(self._selecionar)
        fonte = QFont()
        fonte.setPointSize(13)
        self._tabela.setFont(fonte)
        self._tabela.verticalHeader().setDefaultSectionSize(32)

        # Instruções
        instrucoes = QLabel(
            "Duplo clique ou Enter para selecionar  │  ESC para fechar"
        )

        layout = QVBoxLayout(self)
        layout.addWidget(self._busca)
        layout.addWidget(self._tabela)
        layout.addWidget(instrucoes)

        # Atalho Enter para selecionar linha atual
        QShortcut(QKeySequence("Return"), self).activated.connect(self._selecionar)
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.reject)

        self._carregar_produtos()
        self._busca.setFocus()

    def _carregar_produtos(self):
        from atalaia.modules.pdv.service import listar_produtos_ativos
        self._produtos = listar_produtos_ativos()
        self._preencher_tabela(self._produtos)

    def _filtrar(self, texto: str):
        termo = texto.strip().lower()
        if not termo:
            self._preencher_tabela(self._produtos)
            return
        filtrados = [
            p for p in self._produtos
            if termo in p["nome"].lower() or termo in str(p["codigo"])
        ]
        self._preencher_tabela(filtrados)

    def _preencher_tabela(self, produtos: list):
        self._tabela.setRowCount(0)
        for p in produtos:
            row = self._tabela.rowCount()
            self._tabela.insertRow(row)
            self._tabela.setItem(row, 0, QTableWidgetItem(str(p["codigo"])))
            self._tabela.setItem(row, 1, QTableWidgetItem(p["nome"]))
            self._tabela.setItem(row, 2, QTableWidgetItem(str(p["estoque"])))
            self._tabela.setItem(row, 3,
                QTableWidgetItem(f"R$ {p['preco']:.2f}".replace(".", ",")))

    def _selecionar(self):
        row = self._tabela.currentRow()
        if row < 0:
            return
        # Recuperar produto correspondente
        codigo = self._tabela.item(row, 0).text()
        produto = next((p for p in self._produtos
                       if str(p["codigo"]) == codigo), None)
        if produto:
            self.produto_selecionado.emit(produto)
            self.accept()
```

---

## PARTE 4 — Fluxo de adição de produto

```python
def _on_codigo_enter(self):
    """Chamado ao pressionar Enter no campo de código de barras."""
    codigo = self._campo_codigo.text().strip()
    if not codigo:
        self._abrir_busca_produto()
        return

    produto = buscar_produto_por_codigo(codigo)
    if produto:
        self._produto_selecionado = produto
        self._campo_codigo.setText(produto["nome"])
        self._campo_qtd.setValue(1)
        self._campo_qtd.setFocus()
        self._campo_qtd.selectAll()
    else:
        # Código não encontrado: abrir busca
        self._abrir_busca_produto(prefiltro=codigo)

def _on_produto_selecionado_da_busca(self, produto: dict):
    """Chamado quando DialogoBuscaProduto emite produto_selecionado."""
    self._produto_selecionado = produto
    self._campo_codigo.setText(produto["nome"])
    self._campo_qtd.setValue(1)
    self._campo_qtd.setFocus()
    self._campo_qtd.selectAll()

def _lancar_item(self):
    """Chamado ao pressionar Enter no campo Qtd ou clicar LANÇAR."""
    if not self._produto_selecionado:
        return
    qtd = self._campo_qtd.value()
    if qtd <= 0:
        return

    item = {
        "produto_id": self._produto_selecionado["id"],
        "codigo": self._produto_selecionado["codigo"],
        "nome": self._produto_selecionado["nome"],
        "preco_unitario": self._produto_selecionado["preco"],
        "quantidade": qtd,
        "desconto_pct": self._campo_desc.value(),
    }
    item["total"] = item["preco_unitario"] * qtd * (1 - item["desconto_pct"] / 100)

    self._itens.append(item)
    self._salvar_estado_venda()  # persistir imediatamente
    self._atualizar_lista_itens()
    self._atualizar_totais()

    # Limpar e retornar foco para código
    self._produto_selecionado = None
    self._campo_codigo.clear()
    self._campo_codigo.setFocus()
    self._campo_qtd.setValue(1)
    self._campo_desc.setValue(0)
```

---

## PARTE 5 — Pagamento misto

### 5.1 Interface de pagamento

Área de pagamento com suporte a múltiplos métodos:

```
PAGAMENTO:
[Dinheiro ▼]  R$ [__________]  [+ Adicionar]

Pagamentos registrados:
┌────────────────┬────────────┬───┐
│ Dinheiro       │ R$ 150,00  │ ✕ │
└────────────────┴────────────┴───┘

Total da venda:  R$ 200,00
Total pago:      R$ 150,00
Restante:        R$ 50,00    ← em vermelho se > 0
Troco:           R$ 0,00     ← em verde se > 0

[FINALIZAR VENDA (F7)]  ← só habilitado quando restante = 0
```

### 5.2 Lógica de pagamento

```python
def _adicionar_pagamento(self):
    forma = self._combo_forma.currentText()
    valor = self._campo_valor_pago.value()
    if valor <= 0:
        return

    total_venda = self._calcular_total()
    total_ja_pago = sum(p["valor"] for p in self._pagamentos_parciais)

    # Se valor > restante: registrar apenas o restante + troco
    restante = total_venda - total_ja_pago
    if valor > restante and forma == "Dinheiro":
        troco = valor - restante
        self._pagamentos_parciais.append({"forma": forma, "valor": valor})
        self._troco = troco
    else:
        self._pagamentos_parciais.append({"forma": forma, "valor": valor})
        self._troco = 0

    # Persistir pagamento parcial no banco
    self._registrar_pagamento_parcial(forma, valor)
    self._atualizar_display_pagamentos()
    self._campo_valor_pago.setValue(0)
    self._campo_valor_pago.setFocus()

def _atualizar_display_pagamentos(self):
    total_pago = sum(p["valor"] for p in self._pagamentos_parciais)
    total_venda = self._calcular_total()
    restante = max(0, total_venda - total_pago)
    troco = max(0, total_pago - total_venda)

    self._label_total_pago.setText(f"R$ {total_pago:.2f}".replace(".", ","))
    self._label_restante.setText(f"R$ {restante:.2f}".replace(".", ","))
    self._label_troco.setText(f"R$ {troco:.2f}".replace(".", ","))

    # Colorir restante em vermelho, troco em verde
    self._label_restante.setStyleSheet(
        "color: #FF4444;" if restante > 0 else "color: #44FF44;"
    )
    self._label_troco.setStyleSheet(
        "color: #44FF44;" if troco > 0 else ""
    )

    # Habilitar botão Finalizar apenas quando quitado
    self._btn_finalizar.setEnabled(restante <= 0.01)  # tolerância de 1 centavo
```

### 5.3 Finalização completa

```python
def _finalizar_venda(self):
    if self._calcular_restante() > 0.01:
        QMessageBox.warning(self, "Pagamento Incompleto",
            f"Ainda falta R$ {self._calcular_restante():.2f} para quitar a venda.")
        return

    # Baixar estoque de cada item
    for item in self._itens:
        baixar_estoque(item["produto_id"], item["quantidade"])

    # Finalizar venda no banco
    finalizar_venda(
        venda_id=self._venda_atual_id,
        pagamentos=self._pagamentos_parciais,
        troco=self._troco,
    )

    QMessageBox.information(self, "Venda Finalizada",
        f"Venda #{self._venda_atual_id} finalizada com sucesso!\n"
        f"Troco: R$ {self._troco:.2f}".replace(".", ","))

    self._nova_venda()
```

---

## PARTE 6 — F8 Importar Orçamento

```python
def _importar_orcamento(self):
    """Abre dialog para selecionar orçamento aprovado e importar itens."""
    from atalaia.modules.pdv.ui.dialogo_importar_orcamento import DialogoImportarOrcamento
    dlg = DialogoImportarOrcamento(parent=self)
    dlg.orcamento_selecionado.connect(self._on_orcamento_importado)
    dlg.exec()

def _on_orcamento_importado(self, itens: list[dict]):
    """Adiciona itens do orçamento à venda atual."""
    for item in itens:
        self._itens.append(item)
    self._salvar_estado_venda()
    self._atualizar_lista_itens()
    self._atualizar_totais()
```

Criar `DialogoImportarOrcamento` simples:
- Lista de orçamentos aprovados (número, cliente, valor, data)
- Duplo clique seleciona e emite `orcamento_selecionado` com lista de itens
- Verificar se os produtos do orçamento ainda existem e têm estoque

---

## Critérios de aceite
- [ ] Venda em andamento salva no banco a cada item adicionado
- [ ] Ao reiniciar com venda `em_andamento`: pergunta recuperar/cancelar
- [ ] Ao reiniciar com venda `em_finalizacao`: recupera automaticamente sem pergunta
- [ ] Cancelar venda pendente não mexe no estoque
- [ ] Barra de atalhos visível com F2–F8 funcionando
- [ ] F2 abre `DialogoBuscaProduto`
- [ ] `DialogoBuscaProduto` filtra em tempo real por nome e código
- [ ] Duplo clique ou Enter seleciona produto na busca
- [ ] Após selecionar produto: foco vai para campo Quantidade
- [ ] Enter no campo Quantidade lança o item e retorna foco para código
- [ ] Lista de itens com fonte 16pt (configurável em `config.ini`)
- [ ] Total da venda em 48pt, destacado
- [ ] Pagamento misto: até 3 formas diferentes por venda
- [ ] Troco calculado corretamente ao pagar com dinheiro
- [ ] Restante exibido em vermelho quando > 0
- [ ] Botão Finalizar desabilitado enquanto restante > 0
- [ ] Estoque baixado apenas na finalização completa
- [ ] F8 importa itens de orçamento aprovado para a venda atual
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_pdv_reformulado.py`:
- Teste de `_calcular_restante` com pagamento único e múltiplos pagamentos
- Teste de que finalizar venda com restante > 0 lança erro/retorna False
- Teste de `buscar_venda_pendente` com banco vazio (retorna None)
- Teste de `cancelar_venda` não altera estoque
- Teste de `salvar_estado_venda` persiste itens corretamente
- Smoke test de `DialogoBuscaProduto`
- Smoke test de `DialogoImportarOrcamento`

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- `SpinBoxSemScroll` já existe em `widgets_numericos.py` — usar nos campos numéricos do PDV
- Estoque baixado apenas em `finalizar_venda`, nunca antes
- `salvar_estado_venda` deve ser atômico (UPDATE, não INSERT duplicado)
- Migration revisada antes de `alembic upgrade head`
- Manter padrões do CLAUDE.md
