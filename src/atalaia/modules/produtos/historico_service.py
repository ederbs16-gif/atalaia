from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from atalaia.db.session import get_session
from atalaia.db.models.historico_estoque import HistoricoEstoque, TipoMovimentoEnum
from atalaia.db.models.produto import Produto


def registrar_movimento(
    produto_id: int,
    tipo: TipoMovimentoEnum | str,
    quantidade: int,
    estoque_anterior: int,
    estoque_atual: int,
    custo_unitario: Decimal | None = None,
    documento_referencia: str | None = None,
    observacao: str | None = None,
) -> HistoricoEstoque:
    """Registra uma movimentação no histórico de estoque."""
    if isinstance(tipo, str):
        tipo = TipoMovimentoEnum(tipo)

    with get_session() as session:
        hist = HistoricoEstoque(
            produto_id=produto_id,
            tipo=tipo,
            quantidade=quantidade,
            estoque_anterior=estoque_anterior,
            estoque_atual=estoque_atual,
            custo_unitario=custo_unitario,
            documento_referencia=documento_referencia,
            observacao=observacao,
        )
        session.add(hist)
        session.flush()
        session.expunge(hist)
        return hist


def listar_historico(
    produto_id: int | None = None,
    tipo: TipoMovimentoEnum | str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[HistoricoEstoque]:
    """Lista o histórico de movimentações com filtros opcionais."""
    if isinstance(tipo, str):
        tipo = TipoMovimentoEnum(tipo)

    with get_session() as session:
        stmt = select(HistoricoEstoque).options(joinedload(HistoricoEstoque.produto)).order_by(HistoricoEstoque.criado_em.desc())

        if produto_id is not None:
            stmt = stmt.where(HistoricoEstoque.produto_id == produto_id)
        if tipo is not None:
            stmt = stmt.where(HistoricoEstoque.tipo == tipo)
        if data_inicio is not None:
            stmt = stmt.where(HistoricoEstoque.criado_em >= datetime.combine(data_inicio, datetime.min.time()))
        if data_fim is not None:
            stmt = stmt.where(HistoricoEstoque.criado_em <= datetime.combine(data_fim, datetime.max.time()))

        historicos = session.execute(stmt).scalars().all()
        for h in historicos:
            session.expunge(h)
        return historicos
