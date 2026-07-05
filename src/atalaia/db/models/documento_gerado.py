from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from atalaia.db.base import Base


class TipoDocumentoEnum(enum.Enum):
    curriculo = "curriculo"
    recibo = "recibo"


class NivelCurriculoEnum(enum.Enum):
    basico = "basico"
    avancado = "avancado"
    lattes = "lattes"


class DocumentoGerado(Base):
    __tablename__ = "documentos_gerados"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tipo: Mapped[TipoDocumentoEnum] = mapped_column(Enum(TipoDocumentoEnum), nullable=False)
    cliente_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("clientes.id", name="fk_documentos_gerados_cliente_id_clientes"), nullable=True
    )
    nivel_curriculo: Mapped[NivelCurriculoEnum | None] = mapped_column(
        Enum(NivelCurriculoEnum), nullable=True
    )
    template_usado: Mapped[str | None] = mapped_column(String(100), nullable=True)
    dados_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    caminho_docx: Mapped[str | None] = mapped_column(String(500), nullable=True)
    caminho_pdf: Mapped[str | None] = mapped_column(String(500), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    cliente: Mapped["Cliente | None"] = relationship("Cliente")  # noqa: F821
