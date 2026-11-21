# PROMPT — PDV: Correções Pós-Reformulação

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição (arquivos completos):
- `src/atalaia/modules/pdv/ui/tela_pdv.py`
- `src/atalaia/modules/pdv/service.py`
- `src/atalaia/modules/pdv/models.py`

**DIAGNÓSTICO OBRIGATÓRIO ANTES DE QUALQUER EDIÇÃO:**
Antes de implementar qualquer correção, inspecionar o código atual e responder:
1. O desconto está implementado por item ou sobre o total da venda?
2. `aplicar_desconto()` existe em service.py? Com qual assinatura?
3. `calcular_totais()` existe em service.py? Com qual assinatura?
4. A função de devolução existe? Em qual arquivo e com qual nome?
Documentar as respostas em comentário no início do arquivo editado.

---

## CORREÇÃO 1 — Campo Quantidade mais largo

Localizar o `SpinBoxSemScroll` (ou QSpinBox) do campo Quantidade na área de
lançamento de produtos. Aumentar largura mínima para 80px:

```python
self._campo_qtd.setMinimumWidth(80)
self._campo_qtd.setFixedWidth(80)
```

---

## CORREÇÃO 2 — Desconto: restaurar como estava antes da reformulação

### 2A — Se o desconto for POR ITEM (por produto lançado):
Restaurar os campos de desconto na linha de lançamento, APÓS o campo Quantidade:

```
Qtd: [___80px___]  Desc R$: [___70px___]  %: [___60px___]  Preço: [___]  Total: [___]
```

- Campo "Desc R$": `DoubleSpinBoxSemScroll`, mínimo 0, máximo = preço do produto
- Campo "%": `DoubleSpinBoxSemScroll`, mínimo 0, máximo 100, sufixo "%"
- Conversão automática bidirecional:
  - Ao alterar Desc R$: calcular % = (valor / preco) * 100 e atualizar campo %
  - Ao alterar %: calcular valor = preco * (pct / 100) e atualizar campo R$
  - Usar `blockSignals(True)` durante a atualização cruzada para evitar loop
- Ao lançar o item: aplicar o desconto no cálculo do total da linha
- Reutilizar `aplicar_desconto()` do service se ela cobrir este caso; se não cobrir,
  calcular inline (não criar função duplicada)

### 2B — Se o desconto for SOBRE O TOTAL DA VENDA:
Restaurar o grupo "Desconto" no painel direito exatamente como estava antes
da reformulação (conforme print fornecido):

```
┌─ Desconto ──────────────────────────────────────────┐
│  R$: [DoubleSpinBox]  %: [DoubleSpinBox]  [Aplicar] │
└─────────────────────────────────────────────────────┘
```

- Campos ativos apenas APÓS F7 (Fase 1 de finalização — ver Correção 3)
- Conversão bidirecional R$ ↔ %
- Botão "Aplicar" chama `aplicar_desconto()` do service (que já existe)
- Atualizar display de Subtotal/Desconto/Total após aplicar

**Implementar a opção correta conforme diagnóstico. Não criar nova função
se `aplicar_desconto()` já existir e cobrir o caso.**

---

## CORREÇÃO 3 — Duas fases de finalização

### Fase 1 — Preparação (F7 ou botão "Finalizar Venda")
Ao pressionar F7 enquanto está lançando produtos:
- Bloquear área de lançamento (campo código, qtd, desc, botão Lançar)
- Liberar área de pagamento (forma, valor pago, botão "+ Adicionar")
- Se desconto for sobre o total: liberar também o grupo Desconto
- Mudar texto do botão para "Confirmar Venda" (ou manter F7 mas com nova ação)
- Mover foco para campo de valor do pagamento

```python
def _entrar_fase_finalizacao(self):
    """Fase 1: bloquear lançamento, liberar pagamento."""
    self._area_lancamento.setEnabled(False)
    self._area_pagamento.setEnabled(True)
    if hasattr(self, '_grupo_desconto_total'):
        self._grupo_desconto_total.setEnabled(True)
    self._btn_finalizar.setText("Confirmar Venda")
    self._campo_valor_pago.setFocus()
    self._campo_valor_pago.selectAll()
```

### Fase 2 — Confirmação (quando pago >= total)
Quando `total_pago >= total_venda - 0.01`:
- Habilitar botão "Confirmar Venda"
- Ao clicar: baixar estoque, finalizar venda, limpar tela

```python
def _confirmar_venda(self):
    """Fase 2: encerrar venda, baixar estoque."""
    restante = self._calcular_restante()
    if restante > 0.01:
        QMessageBox.warning(self, "Pagamento Incompleto",
            f"Falta R$ {restante:.2f} para quitar a venda.")
        return
    # Baixar estoque e finalizar
    self._finalizar_venda_completa()
```

### Voltar da Fase 1 para lançamento
Adicionar botão "← Voltar" ou atalho ESC na área de pagamento para retornar
ao modo de lançamento (sem cancelar a venda):

```python
def _sair_fase_finalizacao(self):
    """Retornar ao modo de lançamento sem cancelar a venda."""
    self._area_lancamento.setEnabled(True)
    self._area_pagamento.setEnabled(False)
    if hasattr(self, '_grupo_desconto_total'):
        self._grupo_desconto_total.setEnabled(False)
    self._btn_finalizar.setText("Finalizar Venda (F7)")
    self._campo_codigo.setFocus()
    # Manter pagamentos parciais já registrados
```

---

## CORREÇÃO 4 — Pago/Restante/Troco com fonte maior

Localizar os labels de Pago, Restante e Troco no painel de pagamento.
Aumentar fonte para 14pt e aplicar negrito:

```python
estilo_label_pagamento = "font-size: 14px; font-weight: bold;"
self._label_pago.setStyleSheet(estilo_label_pagamento)
self._label_restante.setStyleSheet(estilo_label_pagamento + " color: #FF4444;")
self._label_troco.setStyleSheet(estilo_label_pagamento + " color: #44FF44;")
```

Restante em vermelho quando > 0, verde quando = 0.
Troco em verde quando > 0.

---

## CORREÇÃO 5 — Devolução movida para F9

Localizar a função de devolução existente no código (não criar nova).
Remover o botão "Devolução" da barra de botões superior.
Adicionar atalho F9:

```python
QShortcut(QKeySequence("F9"), self).activated.connect(self._abrir_devolucao)
```

Atualizar a barra de atalhos visível para incluir F9:
```python
ATALHOS = [
    ("F2", "Procurar"),
    ("F3", "Busca Cliente"),
    ("F4", "Cancela Item"),
    ("F5", "Cancela Venda"),
    ("F6", "Consulta Preço"),
    ("F7", "Finaliza Venda"),
    ("F8", "Importar Orçamento"),
    ("F9", "Devolução"),
]
```

---

## Critérios de aceite
- [ ] Campo Quantidade com largura mínima de 80px
- [ ] Desconto restaurado conforme implementação original (por item ou total)
- [ ] Conversão bidirecional R$ ↔ % sem loop de sinais
- [ ] F7 bloqueia lançamento e libera área de pagamento (Fase 1)
- [ ] Botão Confirmar Venda habilitado apenas quando pago >= total
- [ ] ESC ou botão Voltar retorna ao modo lançamento sem cancelar venda
- [ ] Pago/Restante/Troco em fonte 14pt negrito com cores corretas
- [ ] F9 abre função de devolução existente
- [ ] Botão "Devolução" removido da barra de botões
- [ ] Barra de atalhos atualizada com F9
- [ ] Zero regressões nos testes existentes

## Testes
- Smoke test das duas fases: verificar que área de lançamento fica desabilitada após F7
- Teste de conversão bidirecional do desconto (R$ → % e % → R$)
- Verificar que F9 conecta à função de devolução existente (não a uma nova)

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- Não criar funções duplicadas de desconto ou devolução — reutilizar o que existe
- `blockSignals(True/False)` obrigatório na conversão bidirecional de desconto
- Manter padrões do CLAUDE.md
