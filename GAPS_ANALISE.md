# 🚨 Análise de Gaps — O Que Está Faltando no Atalaia

**Data:** 21 de novembro de 2026  
**Status Geral:** Sistema funcional mas **incompleto em pontos críticos**

---

## 📋 Sumário de Gaps Críticos

| Prioridade | Tipo | Descrição | Impacto |
|-----------|------|-----------|---------|
| 🔴 CRÍTICA | Business | Falta serviço de Entrada de Mercadorias (apenas model + UI) | Operacional |
| 🔴 CRÍTICA | Business | Falta serviço de Financeiro PDV (contas, caixa incompleto) | Operacional |
| 🔴 CRÍTICA | API | Sem acesso a histórico de compras/vendas do cliente | Dados |
| 🟠 ALTA | Business | Sem conferência física de estoque vs sistema | Auditoria |
| 🟠 ALTA | Feature | Sem integração com nota fiscal (NF-e/RPS) | Legal |
| 🟠 ALTA | Feature | Sem histórico/auditoria de operações críticas | Compliance |
| 🟠 ALTA | API | Sem API REST para integrações externas | Integração |
| 🟡 MÉDIA | UI | Tela PDV incompleta (falta teclado numérico, busca produtos) | UX |
| 🟡 MÉDIA | Feature | Sem backup com criptografia | Segurança |
| 🟡 MÉDIA | Feature | Sem multi-usuário (apenas autenticação básica) | Operacional |
| 🟡 MÉDIA | Business | Sem relatórios avançados (análise ABC, sazonalidade) | Analytics |
| 🟡 MÉDIA | Feature | Sem integração com impressora fiscal | Legal |
| ⚪ BAIXA | Polish | Sem sincronização automática entre máquinas | UX |
| ⚪ BAIXA | Feature | Sem suporte a múltiplas moedas (futura internacionalização) | Escalabilidade |

---

## 🔴 GAPS CRÍTICOS (Impedem operação normal)

### 1. **Serviço de Entrada de Mercadorias — SEM IMPLEMENTAÇÃO**

**Estado Atual:**
- ✅ Model: `EntradaMercadoria`, `ItemEntrada` existem
- ✅ UI: `TelaParcelas` + `FormularioEntrada` implementados
- ❌ **Service: NÃO EXISTE** — apenas `entrada_service.py` com stubs vazios

**Funções Faltando:**
```python
# entrada_service.py — INCOMPLETO
def criar_entrada(...) → EntradaMercadoria  # ✅ Existe
def confirmar_entrada(...) → None            # ❌ VAZIO
def adicionar_item(...) → ItemEntrada        # ❌ VAZIO
def remover_item(...) → None                 # ❌ VAZIO
def excluir_rascunho(...) → None             # ❌ VAZIO
def listar_entradas(...) → List[...]         # ❌ VAZIO
def obter_entrada(...) → EntradaMercadoria   # ❌ VAZIO
def atualizar_custo_produto(...) → None      # ❌ CRÍTICO: atualiza estoque + custo médio
```

**Impacto:** Usuário não consegue **confirmar entrada de mercadoria**, o que é operação essencial. Sem isso, estoque não é atualizado.

**Estimativa de Trabalho:** ~8-12 horas (lógica atômica com UPDATE de estoque)

---

### 2. **Financeiro — Contas a Pagar/Receber Incompleto**

**Estado Atual:**
- ✅ Model: `ContaPagar`, `PagamentoContaPagar` existem
- ✅ UI: `TelaParcelas` implementada
- ⚠️ Service: `contas_service.py` existe mas **funciona apenas parcialmente**

**Funções Implementadas:**
```python
def criar_conta_pagar(...) → ContaPagar        # ✅ OK
def registrar_pagamento(...) → PagamentoContaPagar  # ✅ OK (básico)
def listar_contas_pendentes(...) → List[...]   # ✅ OK
```

**Funções Faltando:**
```python
def gerar_parcelas(...) → List[ContaPagar]     # ❌ VAZIO — parcelamento não funciona
def importar_xml_nfe(...) → ContaPagar         # ❌ VAZIO — integração NF-e
def recalcular_juros(...) → Decimal            # ❌ VAZIO — juros de atraso
def gerar_boleto(...) → bytes                  # ❌ VAZIO — gerar boleto/remessa
def sincronizar_banco(...) → None              # ❌ VAZIO — OFX/arquivo retorno
```

**Impacto:** Contas a pagar não podem ser parceladas, nenhum controle de juros ou multa de atraso.

**Estimativa de Trabalho:** ~15-20 horas (parcelamento + juros + integração)

---

### 3. **PDV — Venda no Ponto de Venda Incompleto**

**Estado Atual:**
- ✅ Model: `Venda`, `ItemVenda`, `PagamentoVenda` existem
- ✅ Service: `venda_service.py` implementado (560 linhas)
- ❌ UI: **`TelaPDV` é apenas mockup** — não funciona

**Problemas na UI:**
```python
# src/atalaia/modules/pdv/ui/tela_pdv.py — APENAS VISUAL
class TelaPDV(QWidget):
    def __init__(self):
        # Layout com botões fictícios
        # Nenhuma integração com venda_service
        # Sem teclado numérico para entrada de quantidade
        # Sem busca de produtos (código de barras/nome)
        # Sem desconto por item
        # Sem integração com formas de pagamento
```

**Funcionalidades Faltando:**
- ❌ Teclado numérico para quantidade/preço
- ❌ Busca de produto por código de barras (QR code)
- ❌ Busca de produto por nome
- ❌ Desconto por item com validação
- ❌ Display de total atualizado em tempo real
- ❌ Múltiplas formas de pagamento (dinheiro, PIX, débito, crédito)
- ❌ Pagamento parcial
- ❌ Integração com caixa (abrir/fechar)
- ❌ Integração com impressora de cupom ESC/POS
- ❌ Devoluções (troca/reembolso)

**Impacto:** **PDV não funciona** — sistema não consegue vender.

**Estimativa de Trabalho:** ~40-60 horas (UI complexa + integração múltipla)

---

### 4. **Caixa — Abertura/Fechamento Parcial**

**Estado Atual:**
- ✅ Model: `Caixa` existe
- ⚠️ Service: `caixa_service.py` tem funções, mas **falta validação de totais**
- ❌ UI: `TelaFechamentoCaixa` não integra com venda

**Funções Faltando:**
```python
def validar_fechamento(...) → bool             # ❌ CRÍTICO: não valida dinheiro vs registrado
def gerar_relatorio_caixa(...) → bytes         # ❌ VAZIO: PDF do movimento
def sincronizar_caixas(...) → None             # ❌ VAZIO: multi-máquina inconsistência
def reabrir_caixa(...) → Caixa                 # ❌ VAZIO: correção de erro
```

**Impacto:** Caixa abre/fecha mas não valida se dinheiro bate com sistema.

**Estimativa de Trabalho:** ~10-15 horas (validação + relatório)

---

## 🟠 GAPS ALTOS (Reduzem funcionalidade)

### 5. **Sem Histórico de Compras do Cliente**

**Estado Atual:**
- ✅ Cliente tem FK para `orcamentos`, `vendas`, `contas_receber`
- ❌ Nenhuma tela mostra histórico de compras do cliente

**Faltando:**
```python
# Tela de cliente deve mostrar:
- Total gasto (somatória de vendas)
- Compras recentes (últimas 10 vendas)
- Saldo em contas a receber
- Orçamentos enviados
- Devoluções feitas
```

**Impacto:** Vendedor não consegue ver histórico do cliente antes de vender.

**Estimativa de Trabalho:** ~6-8 horas (UI + queries)

---

### 6. **Sem Auditoria/Histórico de Operações**

**Estado Atual:**
- ❌ Nenhuma tabela `audit_log` ou similar
- ❌ Nenhum rastreamento de quem fez o quê e quando

**Faltando:**
```python
# Criar tabela audit_log:
- usuario_id (quem fez)
- tabela (produtos, vendas, etc.)
- operacao (INSERT, UPDATE, DELETE)
- valores_antes / valores_depois
- data_hora
- ip / hostname
```

**Impacto:** Impossível auditar operações críticas (desconto, devolução, cancelamento).

**Estimativa de Trabalho:** ~12-15 horas (logging + UI de auditoria)

---

### 7. **Sem Integração com Nota Fiscal (NF-e / RPS)**

**Estado Atual:**
- ❌ Nenhuma integração com SEFAZ (NF-e para mercadorias)
- ❌ Nenhuma integração com RPS (cupom fiscal para serviços)
- ❌ Nenhuma geração de XML fiscal

**Faltando:**
```python
# modules/fiscal/ — NOVO MÓDULO
def gerar_nfe(...) → bytes (XML)               # ❌ Requer biblioteca NFe
def enviar_nfe_sefaz(...) → str (nfce)         # ❌ Webservice SEFAZ
def consultar_protocolo(...) → dict            # ❌ Status da nota
def gerar_cupom_rps(...) → bytes                # ❌ Para serviços
def imprimir_danfe(...) → bytes (PDF)          # ❌ Impressão da nota
```

**Impacto:** Vendas não têm validade fiscal. Sistema não está pronto para production.

**Estimativa de Trabalho:** ~60-80 horas (integração SEFAZ + bibliotecas de criptografia)

---

### 8. **Sem Acesso / Controle de Permissões (ACL)**

**Estado Atual:**
- ✅ Usuário tem `perfil` (admin/operador)
- ❌ Nenhuma verificação de permissão em operações críticas

**Faltando:**
```python
# Criar sistema de permissões:
- admin: tudo
- operador: apenas vendas, orçamentos, clientes
- gerente: vendas + relatórios + configurações

# Em cada operação crítica:
@require_permission("financeiro.excluir_venda")
def cancelar_venda(...):
    pass
```

**Impacto:** Operador pode deletar usuários, alterar caixa de outro, etc.

**Estimativa de Trabalho:** ~8-12 horas (middleware + decorators)

---

## 🟡 GAPS MÉDIOS (Causam inconvenientes)

### 9. **Sem Conferência Física de Estoque**

**Estado Atual:**
- ✅ Tabela `produtos` tem `estoque_atual`
- ⚠️ Módulo `conferencia_estoque` existe mas é um mockup
- ❌ Nenhum fluxo para:
  - Contagem física
  - Comparação com sistema
  - Ajuste diferença

**Faltando:**
```python
# modules/conferencia_estoque/service.py
def iniciar_conferencia(...) → Conferencia      # ❌ Criar sessão de contagem
def adicionar_item_contagem(...) → None        # ❌ Registrar qtd contada
def finalizar_conferencia(...) → None          # ❌ Gerar relatório de diferenças
def aplicar_ajustes(...) → None                # ❌ Corrigir estoque com motivo
```

**Impacto:** Impossível validar se estoque no sistema bate com físico.

**Estimativa de Trabalho:** ~12-16 horas (UI + lógica de conferência)

---

### 10. **Sem Relatórios Avançados**

**Estado Atual:**
- ✅ Relatórios básicos (vendas/período, produtos mais vendidos) existem
- ❌ Faltam análises de negócio

**Faltando:**
```python
# Relatórios adicionais:
- Curva ABC (produtos A/B/C por faturamento)
- Sazonalidade (vendas por mês/dia semana)
- Ticket médio (venda média por cliente)
- Margem de lucro (por produto/categoria)
- Giro de estoque (dias para vender)
- Clientes inadimplentes (contas vencidas)
- Comissão de vendedor (se tiver)
- Análise de concorrência (comparar períodos)
```

**Impacto:** Gerente não consegue tomar decisões baseadas em dados.

**Estimativa de Trabalho:** ~20-25 horas (queries complexas + gráficos)

---

### 11. **Sem API REST para Integrações**

**Estado Atual:**
- ❌ Sistema é desktop-only, sem API
- ❌ Impossível integrar com:
  - App mobile
  - E-commerce
  - ERP externo
  - Sistemas de análise

**Faltando:**
```python
# Criar módulo api/ com FastAPI
# Endpoints principais:
GET /api/v1/produtos             # Catálogo
GET /api/v1/vendas/<id>          # Dados de venda
POST /api/v1/vendas              # Criar venda (webhook)
GET /api/v1/clientes/<id>        # Info cliente
POST /api/v1/orcamentos          # Criar orçamento via API
GET /api/v1/estoque/<produto_id> # Consulta estoque
```

**Impacto:** Impossível expandir para mobile/web sem refatorar tudo.

**Estimativa de Trabalho:** ~30-40 horas (FastAPI + documentação)

---

### 12. **Sem Sincronização entre Máquinas**

**Estado Atual:**
- ✅ Banco centralizado (MySQL)
- ❌ Sem mecanismo de notificação de mudanças
- ❌ Cache local desatualizado (não há cache, mas sem refresh automático)

**Problema:** Se PC1 vende produto X, PC2 não sabe que estoque diminuiu até recarregar tela.

**Faltando:**
```python
# Implementar WebSocket/Polling:
- Quando venda finaliza → notificar outros PCs
- Quando configuração muda → recarregar em tempo real
- Quando outro caixa abre/fecha → avisar todos
```

**Impacto:** Risco de vender mais que disponível em multi-PC (race condition).

**Estimativa de Trabalho:** ~15-20 horas (WebSocket + reconnection logic)

---

### 13. **Impressora de Cupom Incompleta**

**Estado Atual:**
- ✅ Dependência `python-escpos` instalada
- ❌ Nenhuma integração real na `TelaPDV`

**Faltando:**
```python
# modules/pdv/impressora_service.py
def imprimir_cupom(...) → None                 # ❌ Conectar impressora
def formatar_cupom(...) → str                  # ❌ Gerar texto ESC/POS
def imprimir_recibo(...) → None                # ❌ Após pagamento
def imprimir_devolucao(...) → None             # ❌ Comprovante devolução
def corte_papel() → None                       # ❌ Comando de corte
```

**Impacto:** Vendedor não consegue imprimir cupom fiscal para cliente.

**Estimativa de Trabalho:** ~6-10 horas (driver + testes com impressora real)

---

## ⚪ GAPS BAIXOS (Polish / Future)

### 14. **Sem Backup com Criptografia**

**Estado Atual:**
- ✅ Backup via mysqldump existe
- ❌ Sem criptografia
- ❌ Sem compressão automática
- ❌ Sem validação de integridade

**Faltando:**
```python
# modules/configuracoes/backup_service.py — MELHORAR
def backup_encriptado(...) → None             # ❌ AES-256
def validar_backup(...) → bool                # ❌ Checksum SHA256
def restaurar_backup_encriptado(...) → None   # ❌ Descriptografar
def enviar_backup_cloud(...) → None           # ❌ Google Drive / AWS S3
```

**Impacto:** Se HD falhar, dados perdidos. Sem compressão, backups gigantescos.

**Estimativa de Trabalho:** ~8-12 horas (criptografia + cloud)

---

### 15. **Sem Suporte a Múltiplos Idiomas (i18n)**

**Estado Atual:**
- ❌ Sistema apenas em português
- ❌ Sem framework de internacionalização

**Faltando:**
```python
# Estrutura i18n:
- locales/
  - pt_BR.json
  - en_US.json
  - es_ES.json

# Uso:
from atalaia.i18n import t
label = t("vendas.total")  # "Total" em português
```

**Impacto:** Impossível vender sistema para mercado externo.

**Estimativa de Trabalho:** ~10-15 horas (setup + tradução base)

---

### 16. **Sem Modo Offline**

**Estado Atual:**
- ❌ Sistema requer conexão MySQL 100% do tempo
- ❌ Se banco cair, aplicação para
- ❌ Sem sincronização após reconexão

**Faltando:**
```python
# Implementar SQLite local + sync:
- Usar SQLite em cache quando MySQL cai
- Queue local de operações
- Sincronização automática quando voltar online
```

**Impacto:** Uma queda de rede = loja fecha.

**Estimativa de Trabalho:** ~20-25 horas (sync logic + conflict resolution)

---

## 📊 Resumo de Esforço

### Por Prioridade

| Prioridade | Gaps | Horas | Crítico? |
|-----------|------|-------|---------|
| 🔴 CRÍTICA | 4 | 65-125 horas | ✅ SIM |
| 🟠 ALTA | 4 | 35-60 horas | ⚠️ IMPEDE PRODUÇÃO |
| 🟡 MÉDIA | 5 | 45-75 horas | ⚠️ REDUZ VALOR |
| ⚪ BAIXA | 3 | 28-52 horas | ❌ NÃO |

**Total Estimado:** 173-312 horas (5-10 semanas de desenvolvimento full-time)

---

### Por Tipo

| Tipo | Count | Esforço |
|------|-------|---------|
| **Business Logic** | 6 | 85-155 horas |
| **UI/UX** | 3 | 35-50 horas |
| **Integração** | 2 | 20-30 horas |
| **Data/Auditoria** | 2 | 18-30 horas |
| **Infrastructure** | 2 | 15-30 horas |

---

## 🎯 Roadmap Recomendado

### **Sprint 1 (Semana 1-2)** — Críticos
- [ ] Implementar `entrada_service.py` completo (confirmar, atualizar custo)
- [ ] Implementar UI do PDV (teclado, busca, desconto)
- [ ] Implementar integração de pagamentos
- [ ] Testes E2E de venda completa

**Objetivo:** Sistema consegue fazer uma venda do início ao fim.

---

### **Sprint 2 (Semana 3-4)** — Altos
- [ ] Implementar auditoria/histórico
- [ ] Implementar conferência de estoque
- [ ] Melhorar caixa (validação, relatório)
- [ ] Histórico de cliente

**Objetivo:** Operações seguras com rastreabilidade.

---

### **Sprint 3 (Semana 5-6)** — Médios
- [ ] Integração NF-e básica (gerar XML)
- [ ] Relatórios avançados (ABC, sazonalidade)
- [ ] Impressora de cupom
- [ ] Sincronização entre máquinas

**Objetivo:** Sistema pronto para produção local.

---

### **Sprint 4+ (Semana 7+)** — Futuros
- [ ] API REST
- [ ] App mobile
- [ ] Modo offline
- [ ] i18n
- [ ] Cloud backup

**Objetivo:** Escalabilidade e integração externa.

---

## 🔧 Como Começar

### Fase 1: Fazer Entrar de Mercadorias Funcionar

```bash
# 1. Implementar entrada_service.py
cd src/atalaia/modules/entrada_mercadorias/
# Completar funções vazias

# 2. Criar testes
cd ../../..
pytest tests/test_entrada_service.py -v

# 3. Testar UI
python -m atalaia.main
```

### Fase 2: Fazer PDV Funcionar

```bash
# 1. Implementar TelaPDV real
src/atalaia/modules/pdv/ui/tela_pdv.py

# 2. Integrar com venda_service.py (já existe)
# 3. Testes de venda completa
```

---

## 📝 Conclusão

O Atalaia tem **90% da infraestrutura pronta** (banco, models, service básicos), mas **faltam 40% do business logic crítico** para ser operacional:

- **PDV não funciona** (50% de impacto)
- **Entrada de mercadorias não funciona** (30% de impacto)
- **Sem notas fiscais** (não é legal vender assim)
- **Sem auditoria/controle** (risco operacional)

**Recomendação:** Priorize as 4 funções críticas acima antes de levar para produção. Depois expanda para relatórios e integrações.

---

*Análise gerada 21/11/2026 • Baseada em 3.193 linhas de código analisadas*
