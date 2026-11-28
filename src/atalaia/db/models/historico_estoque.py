import enum
from datetime import datetime
from decimal import Decimal
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from atalaia.db.base import Base


class TipoMovimentoEnum(enum.Enum):
    entrada = "entrada"
    saida = "saida"
    ajuste = "ajuste"
    devolucao = "devolucao"


class HistoricoEstoque(Base):
    __tablename__ = "historicos_estoque"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    produto_id: Mapped[int] = mapped_column(Integer, ForeignKey("produtos.id"), nullable=False)
    tipo: Mapped[TipoMovimentoEnum] = mapped_column(Enum(TipoMovimentoEnum), nullable=False)
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    estoque_anterior: Mapped[int] = mapped_column(Integer, nullable=False)
    estoque_atual: Mapped[int] = mapped_column(Integer, nullable=False)
    custo_unitario: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    documento_referencia: Mapped[str | None] = mapped_column(String(100), nullable=True)
    observacao: Mapped[str | None] = mapped_column(String(500), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    produto: Mapped["Produto"] = relationship("Produto", back_populates="historicos_estoque")  # noqa: F821
