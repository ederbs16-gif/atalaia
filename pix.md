# PROMPT — PDV: QR Code PIX

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição:
- `src/atalaia/modules/pdv/ui/tela_pdv.py`
- `src/atalaia/modules/configuracoes/ui/tela_configuracoes.py`
- `src/atalaia/config_local.py`

---

## Contexto funcional

As Configurações já têm uma aba com campos de PIX (chave PIX, nome do recebedor,
cidade). O payload EMV ainda não foi implementado. Este prompt implementa:
1. Geração do payload EMV Pix a partir dos dados salvos
2. Geração do QR Code como imagem
3. Exibição em dialog no PDV quando pagamento PIX é selecionado

---

## PARTE 1 — Geração do payload EMV Pix

Criar `src/atalaia/utils/pix.py`.

O payload EMV Pix segue o padrão do Banco Central. Implementar com stdlib pura
(sem dependência nova para o payload em si):

```python
def _tlv(id: str, value: str) -> str:
    """Formata um campo TLV (Tag-Length-Value) do EMV."""
    return f"{id}{len(value):02d}{value}"

def gerar_payload_pix(
    chave: str,
    nome_recebedor: str,
    cidade: str,
    valor: float | None = None,
    descricao: str = "",
) -> str:
    """
    Gera o payload EMV Pix estático ou dinâmico.
    Retorna a string do payload com CRC16 no final.

    chave: chave PIX (CPF, CNPJ, telefone, e-mail ou chave aleatória)
    nome_recebedor: nome do recebedor (max 25 chars)
    cidade: cidade do recebedor (max 15 chars)
    valor: None para valor livre, float para valor fixo
    """
    # Merchant Account Info (ID 26)
    gui = _tlv("00", "br.gov.bcb.pix")
    chave_tlv = _tlv("01", chave)
    if descricao:
        desc_tlv = _tlv("02", descricao[:72])
        merchant_info = _tlv("26", gui + chave_tlv + desc_tlv)
    else:
        merchant_info = _tlv("26", gui + chave_tlv)

    # Campos obrigatórios
    payload = (
        _tlv("00", "01")           # Payload Format Indicator
        + _tlv("01", "12")         # Point of Initiation: 11=estático, 12=dinâmico(uma vez)
        + merchant_info
        + _tlv("52", "0000")       # Merchant Category Code
        + _tlv("53", "986")        # Transaction Currency: 986=BRL
    )

    # Valor (opcional)
    if valor is not None and valor > 0:
        valor_str = f"{valor:.2f}"
        payload += _tlv("54", valor_str)

    # País, nome, cidade
    payload += _tlv("58", "BR")
    payload += _tlv("59", nome_recebedor[:25].strip())
    payload += _tlv("60", cidade[:15].strip())

    # Additional Data (ID 62) — txid obrigatório, usar "***" para genérico
    payload += _tlv("62", _tlv("05", "***"))

    # CRC16 (ID 63) — calculado sobre o payload + "6304"
    payload += "6304"
    crc = _crc16(payload)
    payload += f"{crc:04X}"

    return payload


def _crc16(payload: str) -> int:
    """CRC16-CCITT (polinômio 0x1021, valor inicial 0xFFFF)."""
    crc = 0xFFFF
    for char in payload:
        crc ^= ord(char) << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc
```

### Leitura das configurações PIX
Adicionar em `config_local.py` (ou onde as configs PIX estão salvas):

```python
def get_config_pix() -> dict | None:
    """
    Retorna dict com chave, nome, cidade ou None se não configurado.
    """
    # Ler da seção [pix] do config.ini
    # Verificar qual seção/chaves foram usadas na implementação original
    # das Configurações e usar as mesmas
```

Leia `tela_configuracoes.py` e `config_local.py` para identificar exatamente
quais chaves foram usadas na aba PIX antes de implementar `get_config_pix`.

---

## PARTE 2 — Geração do QR Code como imagem

Verificar se `qrcode` está instalado no ambiente:
```bash
pip show qrcode
```

Se não estiver:
```bash
pip install qrcode[pil]
```
Adicionar ao `requirements.txt`.

`qrcode` depende de `Pillow`, que já está instalado no projeto.

Adicionar em `src/atalaia/utils/pix.py`:

```python
def gerar_qrcode_imagem(payload: str, tamanho_px: int = 300) -> bytes:
    """
    Gera o QR Code do payload Pix como PNG em memória.
    Retorna bytes da imagem PNG.
    """
    import qrcode
    from io import BytesIO

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    # Redimensionar para tamanho_px × tamanho_px
    img = img.resize((tamanho_px, tamanho_px))

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def payload_para_qpixmap(payload: str, tamanho_px: int = 300):
    """
    Gera QPixmap do QR Code para uso direto em PySide6.
    """
    from PySide6.QtGui import QPixmap
    from PySide6.QtCore import QByteArray

    png_bytes = gerar_qrcode_imagem(payload, tamanho_px)
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(png_bytes), "PNG")
    return pixmap
```

---

## PARTE 3 — Dialog de pagamento PIX no PDV

Criar `src/atalaia/modules/pdv/ui/dialogo_pix.py` com `DialogoPix(QDialog)`.

### Layout
```
┌─────────────────────────────────────────┐
│           PAGAMENTO VIA PIX             │
│                                         │
│   Valor a pagar:  R$ 150,00            │
│                                         │
│   ┌─────────────────────────┐           │
│   │                         │           │
│   │       [QR CODE]         │           │
│   │      300 × 300 px       │           │
│   │                         │           │
│   └─────────────────────────┘           │
│                                         │
│   Escaneie o QR Code com o app          │
│   do seu banco para pagar.              │
│                                         │
│   Chave PIX: fulano@email.com           │
│   Recebedor: ATALAIA PAPELARIA          │
│                                         │
│  [Cancelar]    [✓ Confirmar Pagamento]  │
└─────────────────────────────────────────┘
```

### Implementação

```python
class DialogoPix(QDialog):
    def __init__(self, valor: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pagamento via PIX")
        self.setModal(True)
        self.setFixedSize(420, 560)
        self._valor = valor
        self._setup_ui()
        self._gerar_qrcode()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Título
        titulo = QLabel("PAGAMENTO VIA PIX")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(titulo)

        # Valor
        self._label_valor = QLabel(f"Valor a pagar: R$ {self._valor:,.2f}".replace(",","X").replace(".",",").replace("X","."))
        self._label_valor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_valor.setStyleSheet("font-size: 18px; color: #4CAF50; font-weight: bold;")
        layout.addWidget(self._label_valor)

        # QR Code
        self._label_qr = QLabel()
        self._label_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_qr.setFixedSize(320, 320)
        self._label_qr.setStyleSheet("background: white; border: 1px solid #ccc;")
        layout.addWidget(self._label_qr, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Instrução
        instrucao = QLabel("Escaneie o QR Code com o app do seu banco para pagar.")
        instrucao.setAlignment(Qt.AlignmentFlag.AlignCenter)
        instrucao.setWordWrap(True)
        layout.addWidget(instrucao)

        # Info da chave
        self._label_chave = QLabel()
        self._label_chave.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_chave.setStyleSheet("color: #aaa; font-size: 11px;")
        layout.addWidget(self._label_chave)

        # Botões
        btn_layout = QHBoxLayout()
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        self._btn_confirmar = QPushButton("✓ Confirmar Pagamento")
        self._btn_confirmar.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        self._btn_confirmar.clicked.connect(self.accept)
        btn_layout.addWidget(btn_cancelar)
        btn_layout.addWidget(self._btn_confirmar)
        layout.addLayout(btn_layout)

    def _gerar_qrcode(self):
        from atalaia.utils.pix import gerar_payload_pix, payload_para_qpixmap, get_config_pix

        config = get_config_pix()
        if not config:
            self._label_qr.setText("PIX não configurado.\nAcesse Configurações → PIX.")
            self._btn_confirmar.setEnabled(False)
            return

        try:
            payload = gerar_payload_pix(
                chave=config["chave"],
                nome_recebedor=config["nome"],
                cidade=config["cidade"],
                valor=self._valor,
            )
            pixmap = payload_para_qpixmap(payload, tamanho_px=300)
            self._label_qr.setPixmap(pixmap)
            self._label_chave.setText(
                f"Chave: {config['chave']}  |  Recebedor: {config['nome']}"
            )
        except Exception as e:
            self._label_qr.setText(f"Erro ao gerar QR Code:\n{e}")
            self._btn_confirmar.setEnabled(False)
```

---

## PARTE 4 — Integração no PDV

Leia `tela_pdv.py` para entender o fluxo atual de pagamento antes de editar.

Localizar onde o pagamento PIX é selecionado/confirmado no PDV.
Quando o operador seleciona PIX como forma de pagamento e clica em finalizar:

```python
def _finalizar_com_pix(self, valor: float):
    from atalaia.modules.pdv.ui.dialogo_pix import DialogoPix

    dlg = DialogoPix(valor=valor, parent=self)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        # Prosseguir com a finalização normal da venda
        self._finalizar_venda(forma_pagamento="PIX")
    # Se cancelar: retornar ao PDV sem finalizar
```

Identificar o ponto exato no código onde a venda é finalizada com PIX e
inserir a chamada ao `DialogoPix` antes da confirmação. O dialog serve como
confirmação de que o cliente pagou — o operador clica "Confirmar Pagamento"
após ver o comprovante no celular do cliente.

---

## Critérios de aceite
- [ ] `gerar_payload_pix` gera payload válido com CRC16 correto
- [ ] Payload com valor fixo inclui o campo 54 corretamente
- [ ] `DialogoPix` abre com QR Code visível ao selecionar PIX no PDV
- [ ] Valor exibido no dialog corresponde ao valor da venda
- [ ] Chave e nome do recebedor exibidos abaixo do QR Code
- [ ] "Confirmar Pagamento" finaliza a venda normalmente
- [ ] "Cancelar" retorna ao PDV sem finalizar a venda
- [ ] Se PIX não configurado: mensagem de aviso e botão confirmar desabilitado
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_pix.py`:
- Teste de `_crc16` com payload conhecido (verificar valor esperado)
- Teste de `gerar_payload_pix` sem valor: payload não contém campo 54
- Teste de `gerar_payload_pix` com valor 150.00: payload contém "5406150.00"
- Teste de que payload termina com "6304" + 4 chars hexadecimais
- Teste de `gerar_qrcode_imagem`: retorna bytes PNG não vazios
- Smoke test de `DialogoPix` com mock de `get_config_pix`

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- Payload EMV implementado com stdlib pura (sem lib externa para o cálculo)
- Apenas `qrcode[pil]` como dependência nova (Pillow já instalado)
- `DialogoPix` não bloqueia o event loop — geração do QR Code é rápida
  (síncrona é aceitável aqui, sem necessidade de QThread)
- Manter padrões do CLAUDE.md
