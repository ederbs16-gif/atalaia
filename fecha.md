# PROMPT — Fechamento e Conferência de Caixa Diário

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição:
- `src/atalaia/modules/financeiro/` (todos os arquivos)
- `src/atalaia/ui/main_window.py`
- `src/atalaia/modules/pdv/service.py`
- `src/atalaia/utils/cupom.py`
- `src/atalaia/utils/impressora.py`

Use `think hard`. Este prompt implementa fechamento diário de caixa com
conferência, bloqueio de abertura com caixa pendente e relatório de fechamento.

---

## CONTEXTO DO MÓDULO FINANCEIRO ATUAL

Antes de implementar, inspecionar o módulo Financeiro existente:
1. Como o caixa é aberto? Há tabela `caixas` ou similar?
2. Qual campo indica se o caixa está aberto/fechado?
3. Como as vendas do PDV são registradas no financeiro?
4. Já existe algum campo de data no registro do caixa?

Documentar o que foi encontrado antes de criar qualquer código novo.
Reutilizar models e services existentes sempre que possível.

---

## PARTE 1 — Model e migration: fechamento de caixa

Verificar se a tabela de caixa já tem os campos necessários.
Se não tiver, criar migration adicionando:

```sql
-- Na tabela de caixas (nome real a verificar):
ALTER TABLE caixas ADD COLUMN IF NOT EXISTS
    data_fechamento DATETIME NULL,
    valor_dinheiro_conferido DECIMAL(10,2) NULL,
    valor_cartao_conferido   DECIMAL(10,2) NULL,
    valor_pix_conferido      DECIMAL(10,2) NULL,
    total_conferido          DECIMAL(10,2) NULL,
    total_sistema            DECIMAL(10,2) NULL,
    diferenca                DECIMAL(10,2) NULL,
    observacao_fechamento    TEXT NULL,
    fechado_por              VARCHAR(100) NULL;
```

Se a tabela não tiver campo `data_abertura` ou `status`, adicionar também.
Revisar migration antes de aplicar.

---

## PARTE 2 — Service: funções de fechamento

Em `src/atalaia/modules/financeiro/service.py` (ou arquivo equivalente),
adicionar:

```python
def get_caixa_aberto() -> Caixa | None:
    """
    Retorna o caixa aberto mais recente, ou None se não houver.
    Um caixa está aberto quando data_fechamento IS NULL.
    """
    with get_session() as session:
        stmt = (
            select(Caixa)
            .where(Caixa.data_fechamento == None)
            .order_by(Caixa.data_abertura.desc())
            .limit(1)
        )
        caixa = session.execute(stmt).scalar_one_or_none()
        if caixa:
            session.expunge_all()
        return caixa


def get_caixa_aberto_dia_anterior() -> Caixa | None:
    """
    Retorna caixa aberto de dia anterior ao atual (data_abertura < hoje).
    Usado para bloquear o sistema ao iniciar novo dia.
    """
    from datetime import date
    hoje = date.today()
    with get_session() as session:
        stmt = (
            select(Caixa)
            .where(Caixa.data_fechamento == None)
            .where(func.date(Caixa.data_abertura) < hoje)
            .order_by(Caixa.data_abertura.desc())
            .limit(1)
        )
        caixa = session.execute(stmt).scalar_one_or_none()
        if caixa:
            session.expunge_all()
        return caixa


def calcular_totais_caixa(caixa_id: int) -> dict:
    """
    Calcula os totais registrados no sistema para o caixa.
    Soma as vendas do PDV por forma de pagamento.
    Retorna dict com: dinheiro, cartao, pix, outros, total.
    """
    with get_session() as session:
        # Buscar vendas finalizadas vinculadas a este caixa
        # Ajustar a query conforme o modelo real de vendas/pagamentos
        stmt = (
            select(
                PagamentoVenda.forma,
                func.sum(PagamentoVenda.valor).label("total")
            )
            .join(Venda)
            .where(Venda.caixa_id == caixa_id)
            .where(Venda.status == "finalizada")
            .group_by(PagamentoVenda.forma)
        )
        resultado = session.execute(stmt).all()

    totais = {"dinheiro": 0.0, "cartao": 0.0, "pix": 0.0, "outros": 0.0}
    for forma, valor in resultado:
        f = forma.lower()
        if "dinheiro" in f:
            totais["dinheiro"] += float(valor)
        elif "cartao" in f or "cartão" in f or "debito" in f or "credito" in f:
            totais["cartao"] += float(valor)
        elif "pix" in f:
            totais["pix"] += float(valor)
        else:
            totais["outros"] += float(valor)

    totais["total"] = sum(totais.values())
    return totais


def fechar_caixa(
    caixa_id: int,
    valor_dinheiro: float,
    valor_cartao: float,
    valor_pix: float,
    observacao: str = "",
) -> dict:
    """
    Registra o fechamento do caixa com os valores conferidos.
    Retorna dict com totais do sistema, conferidos e diferença.
    """
    from datetime import datetime

    totais_sistema = calcular_totais_caixa(caixa_id)
    total_conferido = valor_dinheiro + valor_cartao + valor_pix
    total_sistema = totais_sistema["total"]
    diferenca = total_conferido - total_sistema

    with get_session() as session:
        stmt = (
            update(Caixa)
            .where(Caixa.id == caixa_id)
            .values(
                data_fechamento=datetime.now(),
                valor_dinheiro_conferido=valor_dinheiro,
                valor_cartao_conferido=valor_cartao,
                valor_pix_conferido=valor_pix,
                total_conferido=total_conferido,
                total_sistema=total_sistema,
                diferenca=diferenca,
                observacao_fechamento=observacao,
            )
        )
        session.execute(stmt)
        session.commit()

    return {
        "totais_sistema": totais_sistema,
        "total_conferido": total_conferido,
        "total_sistema": total_sistema,
        "diferenca": diferenca,
    }
```

---

## PARTE 3 — Tela de conferência e fechamento

Criar `src/atalaia/modules/financeiro/ui/tela_fechamento_caixa.py`
com `TelaFechamentoCaixa(QDialog)`.

### Layout

```
┌──────────────────────────────────────────────────────┐
│              FECHAMENTO DE CAIXA                     │
│         Data: 28/06/2026   Abertura: 08:30           │
├──────────────────────────────────────────────────────┤
│ VALORES DO SISTEMA (registrados automaticamente)     │
│                                                      │
│  Vendas em Dinheiro:    R$ 1.250,00                 │
│  Vendas em Cartão:      R$   800,00                 │
│  Vendas em PIX:         R$   450,00                 │
│  Outros:                R$     0,00                 │
│  ─────────────────────────────────────────────────  │
│  Total Sistema:         R$ 2.500,00                 │
├──────────────────────────────────────────────────────┤
│ CONFERÊNCIA (valores contados/verificados)           │
│                                                      │
│  Troco inicial (abertura):  R$ 200,00  [read-only]  │
│                                                      │
│  Dinheiro no caixa:   R$ [DoubleSpinBox____________]│
│  (incluindo o troco inicial)                        │
│                                                      │
│  Total maquininha cartão:  R$ [___________________] │
│  (valor do fechamento diário da maquininha)         │
│                                                      │
│  Total PIX (extrato):      R$ [___________________] │
│  (valor total PIX do extrato do banco)              │
│                                                      │
│  Total Conferido:       R$ 2.450,00  ← calculado   │
│                                                      │
│  DIFERENÇA:             R$ -50,00   ← em vermelho  │
│  (negativo = falta, positivo = sobra)               │
│                                                      │
│  Observações: [QTextEdit_________________________]  │
├──────────────────────────────────────────────────────┤
│        [Cancelar]    [✓ Confirmar Fechamento]       │
└──────────────────────────────────────────────────────┘
```

### Comportamento

- Campos "Valores do Sistema" sempre read-only (calculados automaticamente)
- Troco inicial: read-only, vem da abertura do caixa
- "Total Conferido" e "Diferença" calculados em tempo real conforme operador digita
- Diferença em vermelho quando negativa (falta), verde quando positiva (sobra),
  cinza quando zero (caixa bateu)
- Botão "Confirmar Fechamento":
  - Se diferença != 0: `QMessageBox.question` informando a diferença e pedindo confirmação
    "O caixa está com diferença de R$ X. Confirmar mesmo assim?"
  - Chama `fechar_caixa()` do service
  - Após confirmar: gerar relatório (Parte 4) e fechar o dialog

```python
def _atualizar_diferenca(self):
    dinheiro = self._campo_dinheiro.value()
    cartao = self._campo_cartao.value()
    pix = self._campo_pix.value()
    total_conferido = dinheiro + cartao + pix
    diferenca = total_conferido - self._total_sistema

    self._label_total_conferido.setText(
        f"R$ {total_conferido:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    )
    self._label_diferenca.setText(
        f"R$ {diferenca:+,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    )
    cor = "#FF4444" if diferenca < -0.01 else "#44FF44" if diferenca > 0.01 else "#888888"
    self._label_diferenca.setStyleSheet(f"color: {cor}; font-weight: bold; font-size: 14px;")
```

---

## PARTE 4 — Relatório de fechamento

### 4.1 Impressão na impressora de cupom

Adicionar em `src/atalaia/utils/cupom.py`:

```python
def imprimir_fechamento_caixa(impressora, dados: dict) -> None:
    """
    Imprime o relatório de fechamento de caixa na impressora ESC/POS.

    dados = {
        "data_abertura": datetime,
        "data_fechamento": datetime,
        "troco_inicial": float,
        "totais_sistema": {
            "dinheiro": float, "cartao": float,
            "pix": float, "outros": float, "total": float
        },
        "valor_dinheiro_conferido": float,
        "valor_cartao_conferido": float,
        "valor_pix_conferido": float,
        "total_conferido": float,
        "diferenca": float,
        "observacao": str,
        "empresa": dict,
    }
    """
    largura = get_largura_colunas()

    impressora.set(align="center", bold=True, height=2, width=2)
    impressora.text("FECHAMENTO DE CAIXA\n")
    impressora.set(bold=False, height=1, width=1)
    impressora.text(dados["empresa"]["nome"] + "\n")
    impressora.text("-" * largura + "\n")

    impressora.set(align="left")
    impressora.text(
        f"Abertura: {dados['data_abertura'].strftime('%d/%m/%Y %H:%M')}\n"
    )
    impressora.text(
        f"Fechamento: {dados['data_fechamento'].strftime('%d/%m/%Y %H:%M')}\n"
    )
    impressora.text(f"Troco inicial: R$ {dados['troco_inicial']:.2f}\n")
    impressora.text("-" * largura + "\n")

    impressora.set(bold=True)
    impressora.text("SISTEMA (registrado):\n")
    impressora.set(bold=False)
    ts = dados["totais_sistema"]
    impressora.text(f"  Dinheiro:  R$ {ts['dinheiro']:>10.2f}\n")
    impressora.text(f"  Cartao:    R$ {ts['cartao']:>10.2f}\n")
    impressora.text(f"  PIX:       R$ {ts['pix']:>10.2f}\n")
    if ts.get("outros", 0) > 0:
        impressora.text(f"  Outros:    R$ {ts['outros']:>10.2f}\n")
    impressora.text(f"  TOTAL:     R$ {ts['total']:>10.2f}\n")
    impressora.text("-" * largura + "\n")

    impressora.set(bold=True)
    impressora.text("CONFERENCIA (informado):\n")
    impressora.set(bold=False)
    impressora.text(
        f"  Dinheiro:  R$ {dados['valor_dinheiro_conferido']:>10.2f}\n"
    )
    impressora.text(
        f"  Cartao:    R$ {dados['valor_cartao_conferido']:>10.2f}\n"
    )
    impressora.text(
        f"  PIX:       R$ {dados['valor_pix_conferido']:>10.2f}\n"
    )
    impressora.text(
        f"  TOTAL:     R$ {dados['total_conferido']:>10.2f}\n"
    )
    impressora.text("-" * largura + "\n")

    diferenca = dados["diferenca"]
    sinal = "SOBRA" if diferenca > 0.01 else "FALTA" if diferenca < -0.01 else "OK"
    impressora.set(bold=True)
    impressora.text(f"DIFERENCA ({sinal}): R$ {diferenca:+.2f}\n")
    impressora.set(bold=False)

    if dados.get("observacao"):
        impressora.text("-" * largura + "\n")
        impressora.text(f"Obs: {dados['observacao']}\n")

    impressora.text("-" * largura + "\n")
    impressora.set(align="center")
    impressora.text("Caixa fechado com sucesso.\n")
    impressora.text("\n\n\n")

    from atalaia.config_local import get_config_impressora
    if get_config_impressora().get("cortar_papel", "true") == "true":
        impressora.cut()
```

### 4.2 Geração de PDF como alternativa

Após imprimir na impressora (ou se não houver impressora), oferecer salvar PDF:
- Gerar PDF simples do relatório usando `python-docx` + `docx2pdf`
  (mesma abordagem do módulo de documentos)
- Salvar em pasta configurável (ex: pasta de documentos configurada)
- Abrir automaticamente após gerar

---

## PARTE 5 — Bloqueio ao abrir o sistema com caixa pendente

Em `src/atalaia/ui/main_window.py`, no `__init__` ou em `showEvent`,
APÓS a janela estar visível, verificar caixa pendente de dia anterior:

```python
def showEvent(self, event):
    super().showEvent(event)
    if not getattr(self, "_verificacao_caixa_feita", False):
        self._verificacao_caixa_feita = True
        QTimer.singleShot(500, self._verificar_caixa_pendente)

def _verificar_caixa_pendente(self):
    from atalaia.modules.financeiro.service import get_caixa_aberto_dia_anterior
    from atalaia.modules.financeiro.ui.tela_fechamento_caixa import TelaFechamentoCaixa

    caixa = get_caixa_aberto_dia_anterior()
    if not caixa:
        return

    # Bloquear a interface principal
    self.setEnabled(False)

    QMessageBox.warning(
        self,
        "Caixa Não Fechado",
        f"O caixa do dia {caixa.data_abertura.strftime('%d/%m/%Y')} "
        f"não foi fechado.\n\n"
        "É necessário fechar o caixa antes de continuar.\n"
        "A tela de fechamento será aberta agora.",
    )

    dlg = TelaFechamentoCaixa(caixa=caixa, parent=self)
    dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
    dlg.exec()

    # Reabilitar apenas após fechar o dialog
    # Se o operador fechou sem confirmar: verificar novamente
    caixa_ainda_aberto = get_caixa_aberto_dia_anterior()
    if caixa_ainda_aberto:
        # Ainda não fechou: manter bloqueado e forçar novamente
        QTimer.singleShot(100, self._verificar_caixa_pendente)
    else:
        self.setEnabled(True)
```

**O operador não pode fechar o dialog sem confirmar o fechamento.**
O botão "Cancelar" do `TelaFechamentoCaixa` deve ser desabilitado quando
aberto no modo de bloqueio forçado:

```python
class TelaFechamentoCaixa(QDialog):
    def __init__(self, caixa, forçado: bool = False, parent=None):
        super().__init__(parent)
        self._forcado = forcado
        # ...
        if forcado:
            self._btn_cancelar.setEnabled(False)
            self._btn_cancelar.setToolTip(
                "O fechamento é obrigatório antes de continuar."
            )
```

---

## PARTE 6 — Botão de fechamento no menu

Adicionar botão ou item de menu "Fechar Caixa" acessível durante o dia
(não apenas por bloqueio). Localização sugerida: menu do módulo Financeiro
ou botão na tela principal do Financeiro.

---

## Critérios de aceite
- [ ] `get_caixa_aberto_dia_anterior()` retorna caixa aberto de dia anterior
- [ ] Ao abrir o sistema com caixa pendente: tela de fechamento forçada
- [ ] Dialog de fechamento forçado não tem botão Cancelar funcional
- [ ] Sistema desbloqueado somente após confirmar o fechamento
- [ ] Tela de fechamento mostra totais do sistema calculados automaticamente
- [ ] Campos de conferência com cálculo em tempo real de total e diferença
- [ ] Diferença em vermelho (falta), verde (sobra), cinza (zero)
- [ ] Confirmação com diferença exibe aviso antes de fechar
- [ ] `fechar_caixa()` persiste todos os valores no banco
- [ ] Relatório impresso na impressora de cupom após fechamento
- [ ] Opção de salvar PDF do relatório
- [ ] Botão de fechamento manual acessível durante o dia
- [ ] Zero regressões nos 550 testes existentes

## Testes
Criar `tests/test_fechamento_caixa.py`:
- Teste de `get_caixa_aberto_dia_anterior()` com caixa de ontem aberto
- Teste de `get_caixa_aberto_dia_anterior()` com caixa de hoje aberto (retorna None)
- Teste de `calcular_totais_caixa()` com vendas em múltiplas formas de pagamento
- Teste de `fechar_caixa()`: verificar que data_fechamento é preenchida
- Teste de `fechar_caixa()`: diferença calculada corretamente
- Smoke test de `TelaFechamentoCaixa`

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- Bloqueio do sistema é via `self.setEnabled(False)` na MainWindow,
  não fechando a janela
- Dialog de fechamento forçado sempre `ApplicationModal`
- `calcular_totais_caixa()` usa apenas vendas com `status='finalizada'`
- Migration revisada antes de `alembic upgrade head`
- Manter padrões do CLAUDE.md
