# PROMPT — Impressão ESC/POS: Cupom Não Fiscal e Recibo de Devolução

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição:
- `src/atalaia/modules/pdv/ui/tela_pdv.py`
- `src/atalaia/modules/pdv/service.py`
- `src/atalaia/modules/configuracoes/ui/tela_configuracoes.py`
- `src/atalaia/config_local.py`

---

## PARTE 1 — Instalação e dependência

Verificar se `python-escpos` já está instalado:
```bash
pip show python-escpos
```

Se não estiver:
```bash
pip install python-escpos
```

Adicionar ao `requirements.txt` se não estiver.

`python-escpos` depende de `Pillow` (já instalado) e `pyusb` para USB:
```bash
pip install pyusb
```

Adicionar `pyusb` ao `requirements.txt`.

---

## PARTE 2 — Módulo de impressão (`src/atalaia/utils/impressora.py`)

Criar módulo que abstrai o acesso à impressora, suportando múltiplos modos
de conexão e modo simulação sem alterar o código de geração do cupom.

```python
"""
Abstração de impressora ESC/POS para o sistema Atalaia.

Modos suportados:
- 'usb'     : impressora USB (vendor_id + product_id)
- 'serial'  : porta COM (ex: COM3, baudrate 9600)
- 'network' : TCP/IP (host + porta, ex: 192.168.1.100:9100)
- 'simulacao': gera PNG do cupom via Pillow, abre para visualização
"""

from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from escpos.printer import Escpos


def get_impressora() -> "Escpos":
    """
    Retorna instância da impressora conforme configuração em config.ini.
    Seção [impressora]: modo, vendor_id, product_id, porta_com,
                        baudrate, host_rede, porta_rede
    """
    from atalaia.config_local import get_config_impressora
    cfg = get_config_impressora()
    modo = cfg.get("modo", "simulacao")

    if modo == "usb":
        from escpos.printer import Usb
        vendor_id = int(cfg.get("vendor_id", "0x0000"), 16)
        product_id = int(cfg.get("product_id", "0x0000"), 16)
        return Usb(vendor_id, product_id)

    elif modo == "serial":
        from escpos.printer import Serial
        porta = cfg.get("porta_com", "COM1")
        baudrate = int(cfg.get("baudrate", "9600"))
        return Serial(devfile=porta, baudrate=baudrate)

    elif modo == "network":
        from escpos.printer import Network
        host = cfg.get("host_rede", "192.168.1.100")
        porta = int(cfg.get("porta_rede", "9100"))
        return Network(host=host, port=porta)

    else:  # simulacao
        from escpos.printer import File
        import tempfile
        caminho = Path(tempfile.gettempdir()) / "atalaia_cupom_simulado.bin"
        return File(devfile=str(caminho))


def imprimir_com_preview(conteudo_fn, *args, **kwargs) -> None:
    """
    Chama conteudo_fn(impressora, *args, **kwargs) para gerar o cupom.
    Se modo=simulacao: captura output e gera PNG para visualização.
    Caso contrário: envia direto para impressora.
    """
    from atalaia.config_local import get_config_impressora
    cfg = get_config_impressora()
    modo = cfg.get("modo", "simulacao")

    if modo == "simulacao":
        _imprimir_simulado(conteudo_fn, *args, **kwargs)
    else:
        try:
            impressora = get_impressora()
            conteudo_fn(impressora, *args, **kwargs)
            impressora.close()
        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(
                None, "Erro de Impressão",
                f"Não foi possível imprimir.\n\nErro: {e}\n\n"
                "Verifique se a impressora está conectada e configurada."
            )


def _imprimir_simulado(conteudo_fn, *args, **kwargs) -> None:
    """Gera PNG do cupom e abre para visualização."""
    import tempfile, os
    from escpos.printer import Image as EscposImage

    # Usar driver de imagem do python-escpos
    try:
        impressora = EscposImage()
        conteudo_fn(impressora, *args, **kwargs)
        img = impressora.img  # PIL Image

        caminho_png = Path(tempfile.gettempdir()) / "atalaia_cupom_preview.png"
        img.save(str(caminho_png))
        os.startfile(str(caminho_png))
    except Exception as e:
        # Fallback: gerar TXT simples se driver de imagem falhar
        _imprimir_txt_fallback(conteudo_fn, *args, **kwargs)


def _imprimir_txt_fallback(conteudo_fn, *args, **kwargs) -> None:
    """Fallback: salva cupom como .txt e abre no bloco de notas."""
    import tempfile, os
    from escpos.printer import File

    caminho_txt = Path(tempfile.gettempdir()) / "atalaia_cupom_preview.txt"
    impressora = File(devfile=str(caminho_txt))
    conteudo_fn(impressora, *args, **kwargs)
    os.startfile(str(caminho_txt))
```

---

## PARTE 3 — Configurações de impressora no config.ini

Em `config_local.py`, adicionar seção `[impressora]` aos defaults:

```python
"impressora": {
    "modo": "simulacao",          # simulacao | usb | serial | network
    "vendor_id": "0x0000",        # USB: vendor ID hex (ex: 0x0416 Bematech)
    "product_id": "0x0000",       # USB: product ID hex
    "porta_com": "COM1",          # Serial: porta COM
    "baudrate": "9600",           # Serial: velocidade
    "host_rede": "192.168.1.100", # Network: IP da impressora
    "porta_rede": "9100",         # Network: porta TCP
    "largura_colunas": "48",      # Colunas de texto (48 para 80mm, 32 para 58mm)
    "cortar_papel": "true",       # Cortar papel ao final
}

def get_config_impressora() -> dict:
    """Retorna configurações da impressora."""
    # Ler seção [impressora] do config.ini
    ...
```

---

## PARTE 4 — Aba de Impressora nas Configurações

Em `tela_configuracoes.py`, adicionar aba "🖨️ Impressora":

### Campos da aba
| Campo | Widget | Observação |
|---|---|---|
| Modo de conexão | QComboBox | Simulação, USB, Serial (COM), Rede (TCP/IP) |
| Largura (colunas) | QComboBox | 48 colunas (80mm) / 32 colunas (58mm) |
| Cortar papel | QCheckBox | Marcado por padrão |

**Se USB:**
- Vendor ID (QLineEdit, ex: 0x0416)
- Product ID (QLineEdit, ex: 0x0021)
- Botão "🔍 Detectar impressoras USB" → lista dispositivos USB disponíveis

**Se Serial:**
- Porta COM (QComboBox com portas disponíveis: COM1–COM20)
- Baudrate (QComboBox: 9600, 19200, 38400, 57600, 115200)

**Se Rede:**
- IP da impressora (QLineEdit, ex: 192.168.1.100)
- Porta TCP (QSpinBox, padrão 9100)

**Botão "🖨️ Imprimir Página de Teste":**
Imprime/simula um cupom de teste simples com o texto:
```
================================
   TESTE DE IMPRESSÃO
   CYBER E PAPELARIA ATALAIA
================================
   Impressora configurada!
   Modo: {modo}
   Data: {data_hora}
================================
```

Campos aparecem/somem conforme o modo selecionado (usando QStackedWidget
ou show/hide por grupo).

---

## PARTE 5 — Gerador de cupom de venda (`src/atalaia/utils/cupom.py`)

Criar `cupom.py` com as funções que montam o conteúdo do cupom.
Estas funções recebem a impressora ESC/POS e os dados, sem saber se
é simulação ou impressora real.

```python
def imprimir_cupom_venda(impressora, dados_venda: dict) -> None:
    """
    Monta e imprime o cupom de venda não fiscal.

    dados_venda = {
        "numero_venda": "0059",
        "data_hora": datetime,
        "cliente": "FULANO DE TAL" | None,
        "itens": [
            {"nome": str, "quantidade": int,
             "preco_unitario": float, "desconto_pct": float, "total": float}
        ],
        "subtotal": float,
        "desconto_valor": float,
        "total": float,
        "pagamentos": [{"forma": str, "valor": float}],
        "troco": float,
        "empresa": {
            "nome": str, "endereco": str, "telefone": str,
            "cnpj": str | None, "mensagem_rodape": str
        }
    }
    """
    largura = get_largura_colunas()  # 48 ou 32

    # ── CABEÇALHO ──────────────────────────────────────
    impressora.set(align="center", bold=True, height=2, width=2)
    impressora.text(dados_venda["empresa"]["nome"] + "\n")
    impressora.set(align="center", bold=False, height=1, width=1)
    impressora.text(dados_venda["empresa"]["endereco"] + "\n")
    impressora.text(dados_venda["empresa"]["telefone"] + "\n")
    if dados_venda["empresa"].get("cnpj"):
        impressora.text(f"CNPJ: {dados_venda['empresa']['cnpj']}\n")
    impressora.text("-" * largura + "\n")

    # ── IDENTIFICAÇÃO ───────────────────────────────────
    impressora.set(align="center", bold=False)
    impressora.text("CUPOM NÃO FISCAL\n")
    impressora.text(f"Venda Nº: {dados_venda['numero_venda']}\n")
    impressora.text(
        dados_venda["data_hora"].strftime("%d/%m/%Y %H:%M:%S") + "\n"
    )
    if dados_venda.get("cliente"):
        impressora.text(f"Cliente: {dados_venda['cliente']}\n")
    impressora.text("-" * largura + "\n")

    # ── ITENS ───────────────────────────────────────────
    impressora.set(align="left", bold=False)
    for item in dados_venda["itens"]:
        nome = item["nome"][:largura]  # truncar se necessário
        impressora.text(f"{nome}\n")
        linha_valores = (
            f"  {item['quantidade']}x "
            f"R${item['preco_unitario']:.2f}".replace(".", ",")
        )
        if item["desconto_pct"] > 0:
            linha_valores += f" -{item['desconto_pct']:.0f}%"
        total_str = f"R${item['total']:.2f}".replace(".", ",")
        # Alinhar total à direita
        espacos = largura - len(linha_valores) - len(total_str)
        impressora.text(linha_valores + " " * max(1, espacos) + total_str + "\n")

    impressora.text("-" * largura + "\n")

    # ── TOTAIS ──────────────────────────────────────────
    impressora.set(align="right")
    subtotal_str = f"R${dados_venda['subtotal']:.2f}".replace(".", ",")
    impressora.text(f"Subtotal: {subtotal_str}\n")

    if dados_venda["desconto_valor"] > 0:
        desc_str = f"R${dados_venda['desconto_valor']:.2f}".replace(".", ",")
        impressora.text(f"Desconto: -{desc_str}\n")

    impressora.set(align="right", bold=True, height=2)
    total_str = f"R${dados_venda['total']:.2f}".replace(".", ",")
    impressora.text(f"TOTAL: {total_str}\n")

    impressora.set(align="left", bold=False, height=1)
    impressora.text("-" * largura + "\n")

    # ── PAGAMENTOS ──────────────────────────────────────
    for pag in dados_venda["pagamentos"]:
        pag_str = f"R${pag['valor']:.2f}".replace(".", ",")
        forma = pag["forma"].upper()
        espacos = largura - len(forma) - len(pag_str)
        impressora.text(forma + " " * max(1, espacos) + pag_str + "\n")

    if dados_venda["troco"] > 0:
        troco_str = f"R${dados_venda['troco']:.2f}".replace(".", ",")
        impressora.set(bold=True)
        impressora.text(f"TROCO: {troco_str}\n")
        impressora.set(bold=False)

    impressora.text("-" * largura + "\n")

    # ── RODAPÉ ──────────────────────────────────────────
    impressora.set(align="center")
    impressora.text(dados_venda["empresa"].get("mensagem_rodape",
        "Obrigado pela preferência!") + "\n")
    impressora.text("\n\n\n")  # espaço antes do corte

    # ── CORTE ───────────────────────────────────────────
    from atalaia.config_local import get_config_impressora
    if get_config_impressora().get("cortar_papel", "true") == "true":
        impressora.cut()


def imprimir_recibo_devolucao(impressora, dados_devolucao: dict) -> None:
    """
    Monta e imprime o recibo de devolução.

    dados_devolucao = {
        "numero_devolucao": str,
        "numero_venda_original": str,
        "data_hora": datetime,
        "cliente": str | None,
        "itens_devolvidos": [...],  # mesmo formato dos itens de venda
        "total_devolvido": float,
        "forma_restituicao": str,  # ex: "Dinheiro", "Crédito na loja"
        "empresa": {...}
    }
    """
    largura = get_largura_colunas()

    impressora.set(align="center", bold=True, height=2, width=2)
    impressora.text("RECIBO DE DEVOLUÇÃO\n")
    impressora.set(bold=False, height=1, width=1)
    impressora.text(dados_devolucao["empresa"]["nome"] + "\n")
    impressora.text("-" * largura + "\n")

    impressora.set(align="left")
    impressora.text(
        f"Devolução Nº: {dados_devolucao['numero_devolucao']}\n"
    )
    impressora.text(
        f"Venda original: {dados_devolucao['numero_venda_original']}\n"
    )
    impressora.text(
        dados_devolucao["data_hora"].strftime("%d/%m/%Y %H:%M:%S") + "\n"
    )
    if dados_devolucao.get("cliente"):
        impressora.text(f"Cliente: {dados_devolucao['cliente']}\n")
    impressora.text("-" * largura + "\n")

    impressora.text("ITENS DEVOLVIDOS:\n")
    for item in dados_devolucao["itens_devolvidos"]:
        impressora.text(f"  {item['nome']}\n")
        qtd_val = (
            f"  {item['quantidade']}x "
            f"R${item['preco_unitario']:.2f}".replace(".", ",")
        )
        total_str = f"R${item['total']:.2f}".replace(".", ",")
        espacos = largura - len(qtd_val) - len(total_str)
        impressora.text(qtd_val + " " * max(1, espacos) + total_str + "\n")

    impressora.text("-" * largura + "\n")
    impressora.set(bold=True)
    total_str = f"R${dados_devolucao['total_devolvido']:.2f}".replace(".", ",")
    impressora.text(f"TOTAL DEVOLVIDO: {total_str}\n")
    impressora.set(bold=False)
    impressora.text(
        f"Forma: {dados_devolucao['forma_restituicao']}\n"
    )
    impressora.text("-" * largura + "\n")
    impressora.set(align="center")
    impressora.text("Devolução realizada com sucesso.\n")
    impressora.text("\n\n\n")

    from atalaia.config_local import get_config_impressora
    if get_config_impressora().get("cortar_papel", "true") == "true":
        impressora.cut()


def get_largura_colunas() -> int:
    from atalaia.config_local import get_config_impressora
    return int(get_config_impressora().get("largura_colunas", "48"))
```

---

## PARTE 6 — Integração no PDV

### 6.1 Botão/atalho de impressão após finalizar venda

Após `_confirmar_venda()` bem-sucedido, perguntar se deseja imprimir:

```python
def _confirmar_venda(self):
    # ... lógica existente de finalização ...

    resp = QMessageBox.question(
        self, "Venda Finalizada",
        f"Venda #{self._venda_atual_id} finalizada!\n"
        f"Troco: R$ {self._troco:.2f}\n\n"
        "Deseja imprimir o cupom?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.Yes  # padrão: sim
    )
    if resp == QMessageBox.StandardButton.Yes:
        self._imprimir_cupom()
    self._nova_venda()


def _imprimir_cupom(self):
    from atalaia.utils.impressora import imprimir_com_preview
    from atalaia.utils.cupom import imprimir_cupom_venda
    from atalaia.modules.pdv.service import get_dados_cupom
    from atalaia.modules.configuracoes.service import get_dados_empresa

    dados = get_dados_cupom(self._venda_atual_id)
    dados["empresa"] = get_dados_empresa()

    imprimir_com_preview(imprimir_cupom_venda, dados)
```

Implementar `get_dados_cupom(venda_id) -> dict` em `service.py` que monta
o dicionário completo da venda para o cupom.

### 6.2 Impressão de devolução

Após confirmar uma devolução (função existente), oferecer impressão do recibo:

```python
def _imprimir_recibo_devolucao(self, dados_devolucao: dict):
    from atalaia.utils.impressora import imprimir_com_preview
    from atalaia.utils.cupom import imprimir_recibo_devolucao
    from atalaia.modules.configuracoes.service import get_dados_empresa

    dados_devolucao["empresa"] = get_dados_empresa()
    imprimir_com_preview(imprimir_recibo_devolucao, dados_devolucao)
```

---

## Critérios de aceite
- [ ] `pip show python-escpos` e `pip show pyusb` retornam versão instalada
- [ ] `requirements.txt` atualizado com ambas as dependências
- [ ] `get_config_impressora()` lê corretamente do `config.ini`
- [ ] Aba "🖨️ Impressora" nas Configurações com todos os campos por modo
- [ ] Campos USB/Serial/Rede aparecem/somem conforme modo selecionado
- [ ] Botão "Imprimir Página de Teste" gera cupom de teste no modo simulação
- [ ] No modo simulação: PNG é gerado e aberto automaticamente
- [ ] Se geração de PNG falhar: fallback para .txt aberto no bloco de notas
- [ ] Cupom de venda contém: cabeçalho, itens, totais, pagamentos, troco, rodapé
- [ ] Total da venda em tamanho duplo no cupom
- [ ] Recibo de devolução com formato e conteúdo corretos
- [ ] Após finalizar venda: pergunta se deseja imprimir
- [ ] Após devolução: oferece impressão do recibo
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_impressora.py`:
- Teste de `imprimir_cupom_venda` com dados completos em modo simulação:
  verificar que não lança exceção e gera arquivo
- Teste de `imprimir_recibo_devolucao` com dados mínimos
- Teste de `get_largura_colunas`: retorna 48 com config padrão
- Teste de `get_config_impressora`: retorna dict com todas as chaves esperadas

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- `cupom.py` nunca importa PySide6 — é função pura de geração de conteúdo
- `impressora.py` pode importar PySide6 apenas para QMessageBox de erro
- Erros de impressora capturados e exibidos via QMessageBox, nunca traceback cru
- Modo simulação não requer impressora física — deve funcionar em qualquer PC
- Manter padrões do CLAUDE.md
