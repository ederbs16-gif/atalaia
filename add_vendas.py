import sys
from datetime import timedelta, date
from decimal import Decimal
import random
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))

from sqlalchemy import text
from atalaia.db.session import get_session
from atalaia.db.models.cliente import Cliente
from atalaia.db.models.produto import Produto
from atalaia.db.models.venda import Venda, ItemVenda, StatusVendaEnum
from atalaia.db.models.pagamento_venda import PagamentoVenda
from atalaia.db.models.caixa import Caixa, StatusCaixaEnum

print("\n" + "="*80)
print("🚀 ADICIONANDO DADOS DE VENDAS AO BANCO")
print("="*80 + "\n")

try:
    with get_session() as session:
        clientes = session.query(Cliente).all()
        produtos = session.query(Produto).all()

        total_itens = 0
        total_faturado = 0.0

        for dia_offset in range(14, 0, -1):
            data = date.today() - timedelta(days=dia_offset)

            caixa = Caixa(
                hostname="TESTE-PC",
                status=StatusCaixaEnum.fechado,
                total_dinheiro=Decimal("0"),
                total_pix=Decimal("0"),
                total_debito=Decimal("0"),
                total_credito=Decimal("0"),
            )
            session.add(caixa)
            session.flush()

            for _ in range(random.randint(5, 10)):
                venda = Venda(
                    status=StatusVendaEnum.finalizada,
                    caixa_id=caixa.id,
                    cliente_id=random.choice(clientes).id,
                    desconto_percentual=Decimal(str(random.uniform(0, 10))),
                    total=Decimal("0"),
                )
                session.add(venda)
                session.flush()

                total_venda = Decimal("0")

                for _ in range(random.randint(2, 5)):
                    p = random.choice(produtos)
                    preco = Decimal(str(float(p.preco_venda) * random.uniform(0.9, 1.0)))
                    qtd = random.randint(1, 5)

                    session.add(ItemVenda(
                        venda_id=venda.id,
                        produto_id=p.id,
                        quantidade=qtd,
                        preco_unitario=preco,
                    ))
                    total_venda += preco * qtd
                    total_itens += 1

                total_venda *= (Decimal("1") - venda.desconto_percentual / Decimal("100"))
                venda.total = total_venda
                total_faturado += float(total_venda)

                forma = random.choice(["dinheiro", "pix", "credito", "debito"])
                session.add(PagamentoVenda(
                    venda_id=venda.id,
                    forma=forma,
                    valor=total_venda,
                ))
                session.flush()

        session.commit()

        print(f"✅ {total_itens} itens de venda adicionados!")
        print(f"✅ Total faturado: R$ {total_faturado:,.2f}")
        print(f"📅 Período: últimos 14 dias")
        print("\n✅ BANCO ESTÁ PRONTO PARA ANÁLISE!")
        print("\nAgora você pode:")
        print("  1. Abrir o app")
        print("  2. Fazer login")
        print("  3. Ir para Dashboard e ver gráficos")
        print("  4. Ir para Relatórios e testar\n")

except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
