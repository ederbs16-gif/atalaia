"""
Gerador de cupom ESC/POS para o sistema Atalaia.

Funções puras: recebem impressora e dados, sem importar PySide6.
"""
from __future__ import annotations


def get_largura_colunas() -> int:
    from atalaia.config_local import get_config_impressora
    return int(get_config_impressora().get("largura_colunas", "48"))


def _cortar(impressora) -> None:
    from atalaia.config_local import get_config_impressora
    if get_config_impressora().get("cortar_papel", "true").lower() == "true":
        impressora.cut()


def _linha(impressora, largura: int) -> None:
    impressora.text("-" * largura + "\n")


def _r(valor: float) -> str:
    return f"R${valor:.2f}".replace(".", ",")


def _alinhar_colunas(esq: str, dir_: str, largura: int) -> str:
    espacos = largura - len(esq) - len(dir_)
    return esq + " " * max(1, espacos) + dir_ + "\n"


def imprimir_cupom_venda(impressora, dados_venda: dict) -> None:
    """Monta e imprime o cupom de venda não fiscal.

    dados_venda = {
        "numero_venda": str,
        "data_hora": datetime,
        "cliente": str | None,
        "itens": [{"nome", "quantidade", "preco_unitario", "desconto_pct", "total"}],
        "subtotal": float,
        "desconto_valor": float,
        "total": float,
        "pagamentos": [{"forma": str, "valor": float}],
        "troco": float,
        "empresa": {"nome", "endereco", "telefone", "cnpj", "mensagem_rodape"},
    }
    """
    larg = get_largura_colunas()
    emp = dados_venda.get("empresa", {})

    # ── Cabeçalho ──────────────────────────────────────────────────────────
    impressora.set(align="center", bold=True, double_height=True, double_width=True)
    impressora.text(emp.get("nome", "ESTABELECIMENTO") + "\n")
    impressora.set(align="center", bold=False, double_height=False, double_width=False)
    if emp.get("endereco"):
        impressora.text(emp["endereco"] + "\n")
    if emp.get("telefone"):
        impressora.text(emp["telefone"] + "\n")
    if emp.get("cnpj"):
        impressora.text(f"CNPJ: {emp['cnpj']}\n")
    _linha(impressora, larg)

    # ── Identificação ───────────────────────────────────────────────────────
    impressora.set(align="center")
    impressora.text("CUPOM NAO FISCAL\n")
    impressora.text(f"Venda No: {dados_venda.get('numero_venda', '?')}\n")
    dt = dados_venda.get("data_hora")
    if dt:
        impressora.text(dt.strftime("%d/%m/%Y %H:%M:%S") + "\n")
    if dados_venda.get("cliente"):
        impressora.text(f"Cliente: {dados_venda['cliente']}\n")
    _linha(impressora, larg)

    # ── Itens ───────────────────────────────────────────────────────────────
    impressora.set(align="left", bold=False)
    for item in dados_venda.get("itens", []):
        nome = str(item.get("nome", ""))[:larg]
        impressora.text(nome + "\n")
        qtd_preco = f"  {item.get('quantidade', 1)}x {_r(item.get('preco_unitario', 0))}"
        if item.get("desconto_pct", 0) > 0:
            qtd_preco += f" -{item['desconto_pct']:.0f}%"
        total_str = _r(item.get("total", 0))
        impressora.text(_alinhar_colunas(qtd_preco, total_str, larg))
    _linha(impressora, larg)

    # ── Totais ──────────────────────────────────────────────────────────────
    impressora.set(align="right")
    subtotal = dados_venda.get("subtotal", 0)
    impressora.text(f"Subtotal: {_r(subtotal)}\n")
    desconto = dados_venda.get("desconto_valor", 0)
    if desconto > 0:
        impressora.text(f"Desconto: -{_r(desconto)}\n")

    impressora.set(align="right", bold=True, double_height=True)
    impressora.text(f"TOTAL: {_r(dados_venda.get('total', 0))}\n")
    impressora.set(align="left", bold=False, double_height=False)
    _linha(impressora, larg)

    # ── Pagamentos ──────────────────────────────────────────────────────────
    for pag in dados_venda.get("pagamentos", []):
        forma = str(pag.get("forma", "")).upper()
        val_str = _r(pag.get("valor", 0))
        impressora.text(_alinhar_colunas(forma, val_str, larg))
    troco = dados_venda.get("troco", 0)
    if troco > 0:
        impressora.set(bold=True)
        impressora.text(f"TROCO: {_r(troco)}\n")
        impressora.set(bold=False)
    _linha(impressora, larg)

    # ── Rodapé ──────────────────────────────────────────────────────────────
    impressora.set(align="center")
    impressora.text(emp.get("mensagem_rodape", "Obrigado pela preferencia!") + "\n")
    impressora.text("\n\n\n")

    _cortar(impressora)


def imprimir_recibo_devolucao(impressora, dados_devolucao: dict) -> None:
    """Monta e imprime o recibo de devolução.

    dados_devolucao = {
        "numero_devolucao": str,
        "numero_venda_original": str,
        "data_hora": datetime,
        "cliente": str | None,
        "itens_devolvidos": [{"nome", "quantidade", "preco_unitario", "total"}],
        "total_devolvido": float,
        "forma_restituicao": str,
        "empresa": {...},
    }
    """
    larg = get_largura_colunas()
    emp = dados_devolucao.get("empresa", {})

    impressora.set(align="center", bold=True, double_height=True, double_width=True)
    impressora.text("RECIBO DE DEVOLUCAO\n")
    impressora.set(bold=False, double_height=False, double_width=False)
    impressora.text(emp.get("nome", "") + "\n")
    _linha(impressora, larg)

    impressora.set(align="left")
    impressora.text(f"Devolucao No: {dados_devolucao.get('numero_devolucao', '?')}\n")
    impressora.text(f"Venda original: {dados_devolucao.get('numero_venda_original', '?')}\n")
    dt = dados_devolucao.get("data_hora")
    if dt:
        impressora.text(dt.strftime("%d/%m/%Y %H:%M:%S") + "\n")
    if dados_devolucao.get("cliente"):
        impressora.text(f"Cliente: {dados_devolucao['cliente']}\n")
    _linha(impressora, larg)

    impressora.text("ITENS DEVOLVIDOS:\n")
    for item in dados_devolucao.get("itens_devolvidos", []):
        impressora.text(f"  {str(item.get('nome', ''))[:larg - 2]}\n")
        qtd_val = f"  {item.get('quantidade', 1)}x {_r(item.get('preco_unitario', 0))}"
        total_str = _r(item.get("total", 0))
        impressora.text(_alinhar_colunas(qtd_val, total_str, larg))
    _linha(impressora, larg)

    impressora.set(bold=True)
    impressora.text(f"TOTAL DEVOLVIDO: {_r(dados_devolucao.get('total_devolvido', 0))}\n")
    impressora.set(bold=False)
    impressora.text(f"Forma: {dados_devolucao.get('forma_restituicao', '')}\n")
    _linha(impressora, larg)
    impressora.set(align="center")
    impressora.text("Devolucao realizada com sucesso.\n")
    impressora.text("\n\n\n")

    _cortar(impressora)


def imprimir_fechamento_caixa(impressora, dados: dict) -> None:
    """Imprime o relatório de fechamento de caixa na impressora ESC/POS.

    dados = {
        "data_abertura": datetime,
        "data_fechamento": datetime,
        "troco_inicial": float,
        "totais_sistema": {"dinheiro", "cartao", "pix", "total"},
        "valor_dinheiro_conferido": float,
        "valor_cartao_conferido": float,
        "valor_pix_conferido": float,
        "total_conferido": float,
        "diferenca": float,
        "observacao": str,
        "empresa": dict,
    }
    """
    larg = get_largura_colunas()
    emp = dados.get("empresa", {})

    impressora.set(align="center", bold=True, double_height=True, double_width=True)
    impressora.text("FECHAMENTO CAIXA\n")
    impressora.set(bold=False, double_height=False, double_width=False)
    impressora.text(emp.get("nome", "") + "\n")
    _linha(impressora, larg)

    impressora.set(align="left")
    ab = dados.get("data_abertura")
    fe = dados.get("data_fechamento")
    if ab:
        impressora.text(f"Abertura:   {ab.strftime('%d/%m/%Y %H:%M')}\n")
    if fe:
        impressora.text(f"Fechamento: {fe.strftime('%d/%m/%Y %H:%M')}\n")
    impressora.text(f"Troco inicial: {_r(dados.get('troco_inicial', 0))}\n")
    _linha(impressora, larg)

    ts = dados.get("totais_sistema", {})
    impressora.set(bold=True)
    impressora.text("SISTEMA (registrado):\n")
    impressora.set(bold=False)
    impressora.text(_alinhar_colunas("  Dinheiro:", _r(ts.get("dinheiro", 0)), larg))
    impressora.text(_alinhar_colunas("  Cartao:",   _r(ts.get("cartao", 0)),   larg))
    impressora.text(_alinhar_colunas("  PIX:",       _r(ts.get("pix", 0)),      larg))
    impressora.set(bold=True)
    impressora.text(_alinhar_colunas("  TOTAL:",    _r(ts.get("total", 0)),    larg))
    impressora.set(bold=False)
    _linha(impressora, larg)

    impressora.set(bold=True)
    impressora.text("CONFERENCIA (informado):\n")
    impressora.set(bold=False)
    impressora.text(_alinhar_colunas("  Dinheiro:", _r(dados.get("valor_dinheiro_conferido", 0)), larg))
    impressora.text(_alinhar_colunas("  Cartao:",   _r(dados.get("valor_cartao_conferido", 0)),   larg))
    impressora.text(_alinhar_colunas("  PIX:",       _r(dados.get("valor_pix_conferido", 0)),      larg))
    impressora.set(bold=True)
    impressora.text(_alinhar_colunas("  TOTAL:",    _r(dados.get("total_conferido", 0)),          larg))
    impressora.set(bold=False)
    _linha(impressora, larg)

    diferenca = dados.get("diferenca", 0)
    sinal = "SOBRA" if diferenca > 0.01 else "FALTA" if diferenca < -0.01 else "OK"
    impressora.set(bold=True)
    impressora.text(f"DIFERENCA ({sinal}): {_r(diferenca)}\n")
    impressora.set(bold=False)

    obs = dados.get("observacao", "")
    if obs:
        _linha(impressora, larg)
        impressora.text(f"Obs: {obs}\n")

    _linha(impressora, larg)
    impressora.set(align="center")
    impressora.text("Caixa fechado com sucesso.\n")
    impressora.text("\n\n\n")
    _cortar(impressora)


def imprimir_teste(impressora) -> None:
    """Cupom de teste para verificar configuração da impressora."""
    from datetime import datetime
    larg = get_largura_colunas()

    impressora.set(align="center", bold=True, double_height=True)
    impressora.text("=" * larg + "\n")
    impressora.set(bold=True, double_height=False)
    impressora.text("TESTE DE IMPRESSAO\n")
    impressora.text("ATALAIA\n")
    impressora.set(bold=False)
    impressora.text("=" * larg + "\n")
    impressora.text("Impressora configurada!\n")
    from atalaia.config_local import get_config_impressora
    impressora.text(f"Modo: {get_config_impressora().get('modo', 'simulacao')}\n")
    impressora.text(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
    impressora.text("=" * larg + "\n")
    impressora.text("\n\n\n")
    _cortar(impressora)
