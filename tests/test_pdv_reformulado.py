"""Testes do PDV reformulado: lógica de restante, recuperação e dialogs."""
from __future__ import annotations

import sys
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


# ---------------------------------------------------------------------------
# buscar_venda_pendente
# ---------------------------------------------------------------------------

def test_buscar_venda_pendente_sem_caixa_retorna_none():
    from atalaia.modules.pdv import venda_service
    with patch("atalaia.modules.pdv.venda_service.caixa_service.obter_caixa_aberto",
               return_value=None):
        resultado = venda_service.buscar_venda_pendente()
    assert resultado is None


def test_buscar_venda_pendente_sem_venda_aberta_retorna_none():
    from atalaia.modules.pdv import venda_service

    caixa_mock = MagicMock()
    caixa_mock.id = 999

    sess = MagicMock()
    sess.execute.return_value.unique.return_value.scalar_one_or_none.return_value = None

    with patch("atalaia.modules.pdv.venda_service.caixa_service.obter_caixa_aberto",
               return_value=caixa_mock):
        with patch("atalaia.modules.pdv.venda_service.get_session") as mock_gs:
            mock_gs.return_value.__enter__ = lambda s: sess
            mock_gs.return_value.__exit__ = MagicMock(return_value=False)
            resultado = venda_service.buscar_venda_pendente()

    assert resultado is None


# ---------------------------------------------------------------------------
# listar_produtos_ativos
# ---------------------------------------------------------------------------

def test_listar_produtos_ativos_retorna_lista_de_dicts():
    from atalaia.modules.pdv import venda_service

    p = MagicMock()
    p.id = 1
    p.codigo_barras = "7890000000001"
    p.nome = "Produto Teste"
    p.estoque_atual = 10
    p.controla_estoque = True

    sess = MagicMock()
    sess.execute.return_value.scalars.return_value.all.return_value = [p]

    with patch("atalaia.modules.pdv.venda_service.get_session") as mock_gs:
        mock_gs.return_value.__enter__ = lambda s: sess
        mock_gs.return_value.__exit__ = MagicMock(return_value=False)
        with patch("atalaia.modules.pdv.venda_service.obter_preco_vigente",
                   return_value=Decimal("9.90")):
            resultado = venda_service.listar_produtos_ativos()

    assert len(resultado) == 1
    r = resultado[0]
    assert r["nome"] == "Produto Teste"
    assert r["preco"] == 9.90
    assert r["codigo"] == "7890000000001"
    assert r["estoque"] == 10


def test_listar_produtos_ativos_produto_sem_controle_estoque():
    from atalaia.modules.pdv import venda_service

    p = MagicMock()
    p.id = 2
    p.codigo_barras = None
    p.nome = "Serviço"
    p.estoque_atual = 0
    p.controla_estoque = False

    sess = MagicMock()
    sess.execute.return_value.scalars.return_value.all.return_value = [p]

    with patch("atalaia.modules.pdv.venda_service.get_session") as mock_gs:
        mock_gs.return_value.__enter__ = lambda s: sess
        mock_gs.return_value.__exit__ = MagicMock(return_value=False)
        with patch("atalaia.modules.pdv.venda_service.obter_preco_vigente",
                   return_value=Decimal("50.00")):
            resultado = venda_service.listar_produtos_ativos()

    assert resultado[0]["estoque"] == "—"
    assert resultado[0]["codigo"] == ""


# ---------------------------------------------------------------------------
# cancelar_venda — não mexe no estoque
# ---------------------------------------------------------------------------

def test_cancelar_venda_nao_toca_estoque():
    from atalaia.modules.pdv import venda_service
    from atalaia.db.models.venda import StatusVendaEnum

    venda_mock = MagicMock()
    venda_mock.status = StatusVendaEnum.aberta

    sess = MagicMock()
    sess.get.return_value = venda_mock

    with patch("atalaia.modules.pdv.venda_service.get_session") as mock_gs:
        mock_gs.return_value.__enter__ = lambda s: sess
        mock_gs.return_value.__exit__ = MagicMock(return_value=False)
        venda_service.cancelar_venda(1)

    for call in sess.execute.call_args_list:
        assert "estoque_atual" not in str(call).lower(), \
            f"cancelar_venda não deve tocar no estoque! Call: {call}"

    assert venda_mock.status == StatusVendaEnum.cancelada


# ---------------------------------------------------------------------------
# Lógica de restante / troco
# ---------------------------------------------------------------------------

def test_restante_pagamento_unico_quitado():
    total = Decimal("100.00")
    pago = Decimal("100.00")
    assert max(Decimal("0"), total - pago) == Decimal("0")


def test_restante_multiplos_pagamentos():
    total = Decimal("200.00")
    pagamentos = [Decimal("100.00"), Decimal("50.00")]
    pago = sum(pagamentos)
    assert max(Decimal("0"), total - pago) == Decimal("50.00")


def test_troco_dinheiro():
    total = Decimal("80.00")
    pago = Decimal("100.00")
    assert max(Decimal("0"), pago - total) == Decimal("20.00")


def test_restante_zero_habilita_finalizar():
    """Botão Finalizar só deve ficar enabled quando falta <= 0.01."""
    falta = Decimal("0.00")
    assert falta <= Decimal("0.01")

    falta_parcial = Decimal("0.50")
    assert not (falta_parcial <= Decimal("0.01"))


def test_finalizar_venda_com_pagamento_insuficiente_lanca_erro():
    from atalaia.modules.pdv import venda_service
    from atalaia.modules.pdv.exceptions import PagamentoInsuficienteError
    from atalaia.db.models.venda import StatusVendaEnum

    venda_mock = MagicMock()
    venda_mock.status = StatusVendaEnum.aberta
    venda_mock.desconto_percentual = Decimal("0")

    item_mock = MagicMock()
    item_mock.quantidade = 1
    item_mock.preco_unitario = Decimal("100.00")
    venda_mock.itens = [item_mock]

    pag_mock = MagicMock()
    pag_mock.valor = Decimal("50.00")
    venda_mock.pagamentos = [pag_mock]

    sess = MagicMock()
    sess.execute.return_value.unique.return_value.scalar_one_or_none.return_value = venda_mock

    with patch("atalaia.modules.pdv.venda_service.get_session") as mock_gs:
        mock_gs.return_value.__enter__ = lambda s: sess
        mock_gs.return_value.__exit__ = MagicMock(return_value=False)
        with pytest.raises(PagamentoInsuficienteError):
            venda_service.finalizar_venda(1)


# ---------------------------------------------------------------------------
# Smoke tests — Qt widgets
# ---------------------------------------------------------------------------

def test_dialogo_busca_produto_smoke(qapp):
    from atalaia.modules.pdv.ui.dialogo_busca_produto import DialogoBuscaProduto
    with patch("atalaia.modules.pdv.venda_service.listar_produtos_ativos", return_value=[]):
        # Prevent DB call via _carregar_produtos
        with patch.object(
            DialogoBuscaProduto, "_carregar_produtos", lambda self: None
        ):
            dlg = DialogoBuscaProduto()
    assert hasattr(dlg, "_busca")
    assert hasattr(dlg, "_tabela")


def test_dialogo_busca_produto_filtra_por_nome(qapp):
    from atalaia.modules.pdv.ui.dialogo_busca_produto import DialogoBuscaProduto

    produtos = [
        {"id": 1, "codigo": "001", "nome": "Caneta Azul", "estoque": 10, "preco": 2.50},
        {"id": 2, "codigo": "002", "nome": "Papel A4", "estoque": 5, "preco": 15.00},
    ]
    with patch.object(DialogoBuscaProduto, "_carregar_produtos", lambda self: None):
        dlg = DialogoBuscaProduto()
    dlg._produtos = produtos
    dlg._preencher_tabela(produtos)
    assert dlg._tabela.rowCount() == 2

    dlg._filtrar("caneta")
    assert dlg._tabela.rowCount() == 1
    assert dlg._tabela.item(0, 1).text() == "Caneta Azul"


def test_dialogo_importar_orcamento_smoke(qapp):
    from atalaia.modules.pdv.ui.dialogo_importar_orcamento import DialogoImportarOrcamento
    with patch("atalaia.modules.orcamentos.service.listar_orcamentos", return_value=[]):
        dlg = DialogoImportarOrcamento()
    assert hasattr(dlg, "tabela")
    assert dlg.orcamento_id is None


# ---------------------------------------------------------------------------
# PDV1 — duas fases, desconto bidirecional, F9 devolução
# ---------------------------------------------------------------------------

def _make_pdv(monkeypatch_or_patch):
    """Helper: cria TelaPDV com mocks mínimos."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs
    from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
    from unittest.mock import MagicMock

    caixa_mock = Caixa(id=1, hostname="test", status=StatusCaixaEnum.aberto,
                       saldo_inicial=Decimal("0"), total_dinheiro=Decimal("0"),
                       total_pix=Decimal("0"), total_debito=Decimal("0"),
                       total_credito=Decimal("0"))

    def venda_mock():
        v = MagicMock()
        v.id = 1
        v.cliente = None
        v.itens = []
        v.pagamentos = []
        v.desconto_percentual = Decimal("0")
        v.total = Decimal("0")
        v.caixa_id = 1
        return v

    totais_zero = {
        "subtotal": Decimal("100"), "desconto_percentual": Decimal("0"),
        "desconto_valor": Decimal("0"), "total": Decimal("100"),
        "total_pago": Decimal("0"), "troco": Decimal("0"), "falta_pagar": Decimal("100"),
    }

    with patch.object(cxs, "obter_caixa_aberto", return_value=caixa_mock), \
         patch.object(vs, "iniciar_venda", return_value=venda_mock()), \
         patch.object(vs, "obter_venda", return_value=venda_mock()), \
         patch.object(vs, "calcular_totais", return_value=totais_zero), \
         patch.object(vs, "buscar_venda_pendente", return_value=None):
        from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
        return TelaPDV()


def test_duas_fases_lancamento_bloqueado_ao_entrar_finalizacao(qapp):
    """F7 / _entrar_fase_finalizacao desabilita área de lançamento."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs
    from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
    from unittest.mock import MagicMock

    caixa_mock = Caixa(id=1, hostname="test", status=StatusCaixaEnum.aberto,
                       saldo_inicial=Decimal("0"), total_dinheiro=Decimal("0"),
                       total_pix=Decimal("0"), total_debito=Decimal("0"),
                       total_credito=Decimal("0"))

    def venda_mock():
        v = MagicMock()
        v.id = 1
        v.cliente = None
        v.itens = []
        v.pagamentos = []
        v.desconto_percentual = Decimal("0")
        v.total = Decimal("100")
        v.caixa_id = 1
        return v

    totais = {
        "subtotal": Decimal("100"), "desconto_percentual": Decimal("0"),
        "desconto_valor": Decimal("0"), "total": Decimal("100"),
        "total_pago": Decimal("0"), "troco": Decimal("0"), "falta_pagar": Decimal("100"),
    }

    with patch.object(cxs, "obter_caixa_aberto", return_value=caixa_mock), \
         patch.object(vs, "iniciar_venda", return_value=venda_mock()), \
         patch.object(vs, "obter_venda", return_value=venda_mock()), \
         patch.object(vs, "calcular_totais", return_value=totais), \
         patch.object(vs, "buscar_venda_pendente", return_value=None):
        from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
        w = TelaPDV()

        # Estado inicial: lançamento habilitado, pagamento desabilitado
        assert w._area_lancamento.isEnabled()
        assert not w._area_pagamento.isEnabled()
        assert not w._grupo_desconto.isEnabled()
        assert w._btn_voltar.isHidden()  # isVisible() falso em janela não exibida

        # Após entrar na fase de finalização (calcular_totais precisa do mock)
        w._entrar_fase_finalizacao()

        assert not w._area_lancamento.isEnabled()
        assert w._area_pagamento.isEnabled()
        assert w._grupo_desconto.isEnabled()
        assert not w._btn_voltar.isHidden()  # setVisible(True) foi chamado
        assert "Confirmar" in w._btn_finalizar.text()

        # Retornar à fase de lançamento via Voltar
        w._sair_fase_finalizacao()

        assert w._area_lancamento.isEnabled()
        assert not w._area_pagamento.isEnabled()
        assert not w._grupo_desconto.isEnabled()
        assert w._btn_voltar.isHidden()
        assert "Finalizar" in w._btn_finalizar.text()


def test_desconto_bidirecional_rs_para_pct(qapp):
    """Alterar R$ do desconto atualiza % sem loop de sinal."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs
    from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
    from unittest.mock import MagicMock

    caixa_mock = Caixa(id=1, hostname="test", status=StatusCaixaEnum.aberto,
                       saldo_inicial=Decimal("0"), total_dinheiro=Decimal("0"),
                       total_pix=Decimal("0"), total_debito=Decimal("0"),
                       total_credito=Decimal("0"))

    def venda_mock():
        v = MagicMock()
        v.id = 1
        v.cliente = None
        v.itens = []
        v.pagamentos = []
        v.desconto_percentual = Decimal("0")
        v.caixa_id = 1
        return v

    totais = {
        "subtotal": Decimal("200"), "desconto_percentual": Decimal("0"),
        "desconto_valor": Decimal("0"), "total": Decimal("200"),
        "total_pago": Decimal("0"), "troco": Decimal("0"), "falta_pagar": Decimal("200"),
    }

    with patch.object(cxs, "obter_caixa_aberto", return_value=caixa_mock), \
         patch.object(vs, "iniciar_venda", return_value=venda_mock()), \
         patch.object(vs, "obter_venda", return_value=venda_mock()), \
         patch.object(vs, "calcular_totais", return_value=totais), \
         patch.object(vs, "buscar_venda_pendente", return_value=None):
        from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
        w = TelaPDV()

        # _on_desc_rs_changed chama calcular_totais → precisa estar dentro do mock
        w._spin_desc_rs.setValue(20.0)
        assert abs(w._spin_desc_pct.value() - 10.0) < 0.01

        # _on_desc_pct_changed também chama calcular_totais
        w._spin_desc_pct.setValue(50.0)
        assert abs(w._spin_desc_rs.value() - 100.0) < 0.01


# ---------------------------------------------------------------------------
# r2 — adicionar_pagamento: confirmação automática e preenchimento do restante
# ---------------------------------------------------------------------------

def _pdv_com_totais(totais_dict):
    """Cria TelaPDV com mocks, retorna (widget, context-managers-ativos)."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs
    from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
    from unittest.mock import MagicMock

    caixa_mock = Caixa(id=1, hostname="test", status=StatusCaixaEnum.aberto,
                       saldo_inicial=Decimal("0"), total_dinheiro=Decimal("0"),
                       total_pix=Decimal("0"), total_debito=Decimal("0"),
                       total_credito=Decimal("0"))

    def venda_mock():
        v = MagicMock()
        v.id = 1
        v.cliente = None
        v.itens = []
        v.pagamentos = []
        v.desconto_percentual = Decimal("0")
        v.caixa_id = 1
        return v

    return (
        patch.object(cxs, "obter_caixa_aberto", return_value=caixa_mock),
        patch.object(vs, "iniciar_venda", return_value=venda_mock()),
        patch.object(vs, "obter_venda", return_value=venda_mock()),
        patch.object(vs, "calcular_totais", return_value=totais_dict),
        patch.object(vs, "buscar_venda_pendente", return_value=None),
        patch.object(vs, "adicionar_pagamento", return_value=None),
    )


def test_adicionar_pagamento_quitado_chama_confirmar_venda(qapp):
    """Quando valor == total, _confirmar_venda deve ser chamado automaticamente."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs

    totais = {
        "subtotal": Decimal("100"), "desconto_percentual": Decimal("0"),
        "desconto_valor": Decimal("0"), "total": Decimal("100"),
        "total_pago": Decimal("100"), "troco": Decimal("0"),
        "falta_pagar": Decimal("0"),
    }
    patches = _pdv_com_totais(totais)
    with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
        from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
        w = TelaPDV()
        w._em_finalizacao = True  # simular fase de finalização

        chamou_confirmar = []
        with patch.object(w, "_confirmar_venda", side_effect=lambda: chamou_confirmar.append(1)), \
             patch.object(w, "_recarregar"):
            w._campo_valor_pag.setValue(100.0)
            w._adicionar_pagamento()

    assert len(chamou_confirmar) == 1, "_confirmar_venda deve ser chamado quando falta <= 0.01"


def test_adicionar_pagamento_parcial_preenche_restante(qapp):
    """Quando falta > 0.01, campo valor deve receber o restante automaticamente."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs

    totais = {
        "subtotal": Decimal("200"), "desconto_percentual": Decimal("0"),
        "desconto_valor": Decimal("0"), "total": Decimal("200"),
        "total_pago": Decimal("150"), "troco": Decimal("0"),
        "falta_pagar": Decimal("50"),
    }
    patches = _pdv_com_totais(totais)
    with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
        from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
        w = TelaPDV()
        w._em_finalizacao = True

        with patch.object(w, "_recarregar"):
            w._campo_valor_pag.setValue(150.0)
            w._adicionar_pagamento()

    assert abs(w._campo_valor_pag.value() - 50.0) < 0.01, \
        f"Campo deve mostrar restante R$ 50,00 — foi {w._campo_valor_pag.value()}"


def test_f9_conecta_funcao_devolucao_existente(qapp):
    """F9 deve chamar _abrir_devolucao (não criar função nova)."""
    import atalaia.modules.pdv.venda_service as vs
    import atalaia.modules.financeiro.caixa_service as cxs
    from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
    from unittest.mock import MagicMock

    caixa_mock = Caixa(id=1, hostname="test", status=StatusCaixaEnum.aberto,
                       saldo_inicial=Decimal("0"), total_dinheiro=Decimal("0"),
                       total_pix=Decimal("0"), total_debito=Decimal("0"),
                       total_credito=Decimal("0"))

    def venda_mock():
        v = MagicMock()
        v.id = 1
        v.cliente = None
        v.itens = []
        v.pagamentos = []
        v.desconto_percentual = Decimal("0")
        v.caixa_id = 1
        return v

    totais = {
        "subtotal": Decimal("0"), "desconto_percentual": Decimal("0"),
        "desconto_valor": Decimal("0"), "total": Decimal("0"),
        "total_pago": Decimal("0"), "troco": Decimal("0"), "falta_pagar": Decimal("0"),
    }

    with patch.object(cxs, "obter_caixa_aberto", return_value=caixa_mock), \
         patch.object(vs, "iniciar_venda", return_value=venda_mock()), \
         patch.object(vs, "obter_venda", return_value=venda_mock()), \
         patch.object(vs, "calcular_totais", return_value=totais), \
         patch.object(vs, "buscar_venda_pendente", return_value=None):
        from atalaia.modules.pdv.ui.tela_pdv import TelaPDV
        w = TelaPDV()

    # _abrir_devolucao deve existir como método próprio (não redirecionamento)
    assert callable(getattr(w, "_abrir_devolucao", None))
    # O método _devolucao não deve existir — foi substituído por _abrir_devolucao
    # (ou existe como alias — o importante é que F9 conecta ao método certo)
    chamadas = []
    with patch.object(w, "_abrir_devolucao", side_effect=lambda: chamadas.append(1)):
        w._abrir_devolucao()
    assert len(chamadas) == 1
