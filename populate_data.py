"""
Script de população de banco de dados com dados realistas para testes.
Cria 15 dias de movimentação completa (entradas, vendas, orçamentos, contas).
"""

import sys
from datetime import timedelta, date
from decimal import Decimal
import random
from pathlib import Path

# Configurar PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent / "src"))

from sqlalchemy import text
from atalaia.db.session import get_session
from atalaia.db.models.categoria import Categoria
from atalaia.db.models.produto import Produto
from atalaia.db.models.fornecedor import Fornecedor
from atalaia.db.models.cliente import Cliente
from atalaia.db.models.entrada_mercadoria import EntradaMercadoria, ItemEntrada, StatusEntradaEnum
from atalaia.db.models.orcamento import Orcamento, ItemOrcamento, StatusOrcamentoEnum
from atalaia.db.models.venda import Venda, ItemVenda, StatusVendaEnum
from atalaia.db.models.pagamento_venda import PagamentoVenda
from atalaia.db.models.caixa import Caixa, StatusCaixaEnum
from atalaia.db.models.conta_pagar import ContaPagar, StatusContaEnum
from atalaia.db.models.pagamento_conta_pagar import PagamentoContaPagar, FormaPagamentoEnum
from atalaia.db.models.conta_receber import ContaReceber
from atalaia.db.models.pagamento_conta_receber import PagamentoContaReceber
from atalaia.db.models.devolucao import Devolucao, ItemDevolucao, TipoDevolucaoEnum, StatusDevolucaoEnum

# ════════════════════════════════════════════════════════════════════════════════
# DADOS DE TESTE
# ════════════════════════════════════════════════════════════════════════════════

NOMES_CATEGORIAS = ["Eletrônicos", "Roupas", "Alimentos", "Móveis", "Livros", "Cosméticos"]

PRODUTOS_BASE = [
    {"nome": "Notebook Dell", "categoria": "Eletrônicos", "preco": 3500.00, "estoque": 5},
    {"nome": "Mouse Logitech", "categoria": "Eletrônicos", "preco": 150.00, "estoque": 50},
    {"nome": "Teclado Mecânico", "categoria": "Eletrônicos", "preco": 450.00, "estoque": 30},
    {"nome": "Monitor 27\" LG", "categoria": "Eletrônicos", "preco": 1200.00, "estoque": 8},
    {"nome": "Webcam HD", "categoria": "Eletrônicos", "preco": 250.00, "estoque": 40},
    {"nome": "Camiseta Básica", "categoria": "Roupas", "preco": 60.00, "estoque": 100},
    {"nome": "Calça Jeans", "categoria": "Roupas", "preco": 120.00, "estoque": 80},
    {"nome": "Tênis Esportivo", "categoria": "Roupas", "preco": 350.00, "estoque": 45},
    {"nome": "Jaqueta", "categoria": "Roupas", "preco": 250.00, "estoque": 25},
    {"nome": "Arroz 5kg", "categoria": "Alimentos", "preco": 25.00, "estoque": 200},
    {"nome": "Feijão 1kg", "categoria": "Alimentos", "preco": 8.00, "estoque": 150},
    {"nome": "Óleo 900ml", "categoria": "Alimentos", "preco": 6.50, "estoque": 120},
    {"nome": "Açúcar 1kg", "categoria": "Alimentos", "preco": 5.00, "estoque": 180},
    {"nome": "Mesa de Escritório", "categoria": "Móveis", "preco": 800.00, "estoque": 10},
    {"nome": "Cadeira Gamer", "categoria": "Móveis", "preco": 1500.00, "estoque": 6},
    {"nome": "Estante", "categoria": "Móveis", "preco": 400.00, "estoque": 15},
    {"nome": "Python para Iniciantes", "categoria": "Livros", "preco": 89.90, "estoque": 30},
    {"nome": "Clean Code", "categoria": "Livros", "preco": 120.00, "estoque": 20},
    {"nome": "Shampoo Premium", "categoria": "Cosméticos", "preco": 35.00, "estoque": 60},
    {"nome": "Creme Facial", "categoria": "Cosméticos", "preco": 95.00, "estoque": 40},
]

NOMES_FORNECEDORES = [
    ("Tech Imports Ltda", "14.123.456/0001-89"),
    ("Distribuição Brasil", "15.987.654/0001-23"),
    ("Importadora Asia", "16.555.666/0001-45"),
    ("Fabrica Regional", "17.111.222/0001-67"),
    ("Wholesaler Nacional", "18.333.444/0001-89"),
]

NOMES_CLIENTES = [
    ("João Silva", "123.456.789-01"),
    ("Maria Santos", "234.567.890-12"),
    ("Pedro Oliveira", "345.678.901-23"),
    ("Ana Costa", "456.789.012-34"),
    ("Carlos Gomes", "567.890.123-45"),
    ("Lucia Ferreira", "678.901.234-56"),
    ("Roberto Alves", "789.012.345-67"),
    ("Fernanda Dias", "890.123.456-78"),
    ("Antonio Rocha", "901.234.567-89"),
    ("Juliana Martins", "012.345.678-90"),
]

# ════════════════════════════════════════════════════════════════════════════════
# FUNÇÕES DE CRIAÇÃO
# ════════════════════════════════════════════════════════════════════════════════

def limpar_banco():
    """Limpar tabelas de teste"""
    with get_session() as session:
        session.execute(text('SET FOREIGN_KEY_CHECKS=0'))
        for tab in ['itens_devolucao', 'devolucoes', 'pagamentos_venda', 'itens_venda', 'vendas',
                    'pagamentos_conta_receber', 'contas_receber', 'pagamentos_conta_pagar', 'contas_pagar',
                    'caixas', 'itens_orcamento', 'orcamentos', 'itens_entrada', 'entradas_mercadorias',
                    'clientes', 'fornecedores', 'produtos', 'categorias']:
            try:
                session.execute(text(f'TRUNCATE TABLE {tab}'))
            except:
                pass
        session.execute(text('SET FOREIGN_KEY_CHECKS=1'))
        session.commit()
        print("✅ Banco limpo")


def criar_categorias():
    """Criar categorias"""
    with get_session() as session:
        for nome in NOMES_CATEGORIAS:
            session.add(Categoria(nome=nome))
        session.commit()
        print(f"✅ {len(NOMES_CATEGORIAS)} categorias criadas")


def criar_produtos():
    """Criar produtos"""
    with get_session() as session:
        categorias = {c.nome: c.id for c in session.query(Categoria).all()}
        for prod in PRODUTOS_BASE:
            p = Produto(
                nome=prod["nome"],
                tipo="produto",
                categoria_id=categorias[prod["categoria"]],
                preco_venda=Decimal(str(prod["preco"])),
                preco_custo=Decimal(str(prod["preco"] * 0.6)),
                estoque_atual=prod["estoque"],
                controla_estoque=True,
                ativo=True,
            )
            session.add(p)
        session.commit()
        print(f"✅ {len(PRODUTOS_BASE)} produtos criados")


def criar_fornecedores():
    """Criar fornecedores"""
    with get_session() as session:
        for nome, doc in NOMES_FORNECEDORES:
            session.add(Fornecedor(nome=nome, documento=doc, telefone="11-98765-4321", ativo=True))
        session.commit()
        print(f"✅ {len(NOMES_FORNECEDORES)} fornecedores criados")


def criar_clientes():
    """Criar clientes"""
    with get_session() as session:
        for nome, doc in NOMES_CLIENTES:
            session.add(Cliente(nome=nome, documento=doc, telefone="11-9" + str(random.randint(90000000, 99999999)), ativo=True))
        session.commit()
        print(f"✅ {len(NOMES_CLIENTES)} clientes criados")


def criar_entradas_mercadorias():
    """Criar entradas de mercadoria"""
    with get_session() as session:
        fornecedores = session.query(Fornecedor).all()
        produtos = session.query(Produto).all()
        count = 0

        for dia_offset in range(15, 0, -1):
            data = date.today() - timedelta(days=dia_offset)
            for _ in range(random.randint(2, 4)):
                entrada = EntradaMercadoria(
                    fornecedor_id=random.choice(fornecedores).id,
                    numero_nota=f"NF-{random.randint(10000, 99999)}",
                    data_entrada=data,
                    status=StatusEntradaEnum.confirmada,
                )
                session.add(entrada)
                session.flush()

                for _ in range(random.randint(2, 6)):
                    p = random.choice(produtos)
                    custo_unitario = Decimal(str(float(p.preco_custo) * random.uniform(0.9, 1.1)))
                    session.add(ItemEntrada(
                        entrada_id=entrada.id,
                        produto_id=p.id,
                        quantidade=random.randint(5, 50),
                        custo_unitario=custo_unitario,
                    ))
                    count += 1
                session.flush()

        session.commit()
        print(f"✅ {count} itens de entrada criados")


def criar_orcamentos():
    """Criar orçamentos"""
    with get_session() as session:
        clientes = session.query(Cliente).all()
        produtos = session.query(Produto).all()
        count = 0

        for dia_offset in range(15, 0, -1):
            data = date.today() - timedelta(days=dia_offset)
            for _ in range(random.randint(1, 3)):
                orc = Orcamento(
                    numero=random.randint(1000, 9999),
                    cliente_id=random.choice(clientes).id,
                    data_criacao=data,
                    status=random.choice([StatusOrcamentoEnum.aberto, StatusOrcamentoEnum.aprovado, StatusOrcamentoEnum.recusado]),
                )
                session.add(orc)
                session.flush()

                for _ in range(random.randint(1, 4)):
                    p = random.choice(produtos)
                    preco_unitario = Decimal(str(float(p.preco_venda) * random.uniform(0.85, 1.0)))
                    session.add(ItemOrcamento(
                        orcamento_id=orc.id,
                        produto_id=p.id,
                        quantidade=random.randint(1, 20),
                        preco_unitario=preco_unitario,
                    ))
                    count += 1
                session.flush()

        session.commit()
        print(f"✅ {count} itens de orçamento criados")


def criar_vendas():
    """Criar vendas"""
    with get_session() as session:
        clientes = session.query(Cliente).all()
        produtos = session.query(Produto).all()
        count = 0
        total_vendas = 0.0

        for dia_offset in range(15, 0, -1):
            data = date.today() - timedelta(days=dia_offset)

            caixa = Caixa(
                data_abertura=data,
                status=StatusCaixaEnum.fechado,
                total_dinheiro=Decimal("0"),
                total_pix=Decimal("0"),
                total_debito=Decimal("0"),
                total_credito=Decimal("0"),
                hostname="TESTE-PC",
            )
            session.add(caixa)
            session.flush()

            for _ in range(random.randint(3, 8)):
                venda = Venda(
                    status=StatusVendaEnum.finalizada,
                    caixa_id=caixa.id,
                    cliente_id=random.choice(clientes).id,
                    data_venda=data,
                    desconto_percentual=Decimal(str(random.uniform(0, 15))),
                    total=Decimal("0"),
                )
                session.add(venda)
                session.flush()

                total_venda = Decimal("0")

                for _ in range(random.randint(1, 5)):
                    p = random.choice(produtos)
                    preco_unitario = Decimal(str(float(p.preco_venda) * random.uniform(0.9, 1.0)))
                    quantidade = random.randint(1, 10)
                    subtotal = preco_unitario * quantidade

                    session.add(ItemVenda(
                        venda_id=venda.id,
                        produto_id=p.id,
                        quantidade=quantidade,
                        preco_unitario=preco_unitario,
                    ))
                    total_venda += subtotal
                    count += 1

                total_venda *= (Decimal("1") - venda.desconto_percentual / Decimal("100"))
                venda.total = total_venda

                formas = []
                if random.random() > 0.3:
                    forma = random.choice([FormaPagamentoEnum.dinheiro, FormaPagamentoEnum.pix])
                    formas.append((forma, total_venda))
                else:
                    parcelas = random.randint(2, 3)
                    valor_parcela = total_venda / parcelas
                    for _ in range(parcelas):
                        formas.append((FormaPagamentoEnum.credito, valor_parcela))

                for forma, valor in formas:
                    session.add(PagamentoVenda(venda_id=venda.id, forma=forma, valor=valor))

                total_vendas += float(total_venda)
                session.flush()

        session.commit()
        print(f"✅ {count} itens de venda criados | Total: R$ {total_vendas:,.2f}")


def criar_contas_pagar():
    """Criar contas a pagar"""
    with get_session() as session:
        fornecedores = session.query(Fornecedor).all()
        count = 0

        for dia_offset in range(15, 0, -1):
            data = date.today() - timedelta(days=dia_offset)
            for _ in range(random.randint(1, 3)):
                valor_total = Decimal(str(random.uniform(500, 5000)))
                conta = ContaPagar(
                    fornecedor_id=random.choice(fornecedores).id,
                    numero_documento=f"DOC-{random.randint(10000, 99999)}",
                    data_emissao=data,
                    data_vencimento=data + timedelta(days=random.randint(15, 45)),
                    valor_total=valor_total,
                    status=random.choice([StatusContaEnum.pendente, StatusContaEnum.pago, StatusContaEnum.pago_parcialmente]),
                )
                session.add(conta)
                session.flush()

                if conta.status in (StatusContaEnum.pago, StatusContaEnum.pago_parcialmente):
                    valor_pago = valor_total if conta.status == StatusContaEnum.pago else valor_total * Decimal(str(random.uniform(0.3, 0.8)))
                    session.add(PagamentoContaPagar(
                        conta_id=conta.id,
                        data_pagamento=data + timedelta(days=random.randint(5, 15)),
                        valor=valor_pago,
                        forma=random.choice([FormaPagamentoEnum.dinheiro, FormaPagamentoEnum.pix, FormaPagamentoEnum.debito]),
                    ))
                    count += 1
                session.flush()

        session.commit()
        print(f"✅ Contas a pagar criadas (com {count} pagamentos)")


def criar_contas_receber():
    """Criar contas a receber"""
    with get_session() as session:
        clientes = session.query(Cliente).all()
        count = 0

        for dia_offset in range(15, 0, -1):
            data = date.today() - timedelta(days=dia_offset)
            for _ in range(random.randint(1, 2)):
                valor_total = Decimal(str(random.uniform(300, 3000)))
                conta = ContaReceber(
                    cliente_id=random.choice(clientes).id,
                    numero_documento=f"REC-{random.randint(10000, 99999)}",
                    data_emissao=data,
                    data_vencimento=data + timedelta(days=random.randint(10, 30)),
                    valor_total=valor_total,
                    status=random.choice([StatusContaEnum.pendente, StatusContaEnum.pago, StatusContaEnum.pago_parcialmente]),
                )
                session.add(conta)
                session.flush()

                if conta.status in (StatusContaEnum.pago, StatusContaEnum.pago_parcialmente):
                    valor_pago = valor_total if conta.status == StatusContaEnum.pago else valor_total * Decimal(str(random.uniform(0.3, 0.8)))
                    session.add(PagamentoContaReceber(
                        conta_id=conta.id,
                        data_pagamento=data + timedelta(days=random.randint(5, 20)),
                        valor=valor_pago,
                        forma=random.choice([FormaPagamentoEnum.dinheiro, FormaPagamentoEnum.pix, FormaPagamentoEnum.debito]),
                    ))
                    count += 1
                session.flush()

        session.commit()
        print(f"✅ Contas a receber criadas (com {count} pagamentos)")


def criar_devolucoes():
    """Criar devoluções"""
    with get_session() as session:
        vendas = session.query(Venda).filter(Venda.status == StatusVendaEnum.finalizada).all()
        count = 0

        for venda in vendas:
            if random.random() < 0.15:
                dev = Devolucao(
                    venda_id=venda.id,
                    tipo=random.choice([TipoDevolucaoEnum.troca, TipoDevolucaoEnum.reembolso]),
                    data_devolucao=venda.data_venda + timedelta(days=random.randint(1, 7)),
                    status=random.choice([StatusDevolucaoEnum.pendente, StatusDevolucaoEnum.concluida]),
                    motivo="Defeito no produto",
                )
                session.add(dev)
                session.flush()

                if venda.itens:
                    itens_dev = random.sample(venda.itens, min(random.randint(1, 2), len(venda.itens)))
                    for item in itens_dev:
                        session.add(ItemDevolucao(
                            devolucao_id=dev.id,
                            produto_id=item.produto_id,
                            quantidade=random.randint(1, item.quantidade),
                        ))
                        count += 1
                session.flush()

        session.commit()
        print(f"✅ {count} itens de devolução criados")


def main():
    """Executar população completa"""
    print("\n" + "="*80)
    print("🚀 INICIANDO POPULAÇÃO DE BANCO DE DADOS")
    print("="*80 + "\n")

    try:
        limpar_banco()
        print()
        criar_categorias()
        criar_produtos()
        criar_fornecedores()
        criar_clientes()
        print()
        criar_entradas_mercadorias()
        print()
        criar_orcamentos()
        print()
        criar_vendas()
        print()
        criar_contas_pagar()
        print()
        criar_contas_receber()
        print()
        criar_devolucoes()
        print()

        print("="*80)
        print("✅ POPULAÇÃO COMPLETA!")
        print("="*80)
        print(f"📅 Período: {(date.today() - timedelta(days=15)).strftime('%d/%m/%Y')} até {date.today().strftime('%d/%m/%Y')}")
        print("\nAgora você pode:")
        print("  1. Abrir o app e fazer login")
        print("  2. Ir para Dashboard e ver os gráficos")
        print("  3. Ir para Relatórios e testar")
        print("  4. Explorar cada módulo\n")

    except Exception as e:
        print(f"\n❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
