from __future__ import annotations

import json
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from atalaia.db.base import Base


class Contrato(Base):
    __tablename__ = "contratos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    numero: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    subtipo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    data_contrato: Mapped[date] = mapped_column(Date, nullable=False)
    dados_objeto: Mapped[str | None] = mapped_column(Text, nullable=True)
    dados_negocio: Mapped[str | None] = mapped_column(Text, nullable=True)
    clausula_especial: Mapped[str | None] = mapped_column(Text, nullable=True)
    caminho_docx: Mapped[str | None] = mapped_column(String(500), nullable=True)
    caminho_pdf: Mapped[str | None] = mapped_column(String(500), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    partes: Mapped[list["ContratoParte"]] = relationship(
        "ContratoParte", back_populates="contrato", cascade="all, delete-orphan"
    )
    clausulas: Mapped[list["ContratoClausula"]] = relationship(
        "ContratoClausula",
        back_populates="contrato",
        cascade="all, delete-orphan",
        order_by="ContratoClausula.ordem",
    )
    testemunhas: Mapped[list["Testemunha"]] = relationship(
        "Testemunha",
        back_populates="contrato",
        cascade="all, delete-orphan",
        order_by="Testemunha.ordem",
    )


class ContratoParte(Base):
    __tablename__ = "contrato_partes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), nullable=False)
    papel: Mapped[str] = mapped_column(String(50), nullable=False)
    ordem: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("clientes.id"), nullable=True)
    nome: Mapped[str] = mapped_column(String(200), nullable=False)
    nacionalidade: Mapped[str | None] = mapped_column(String(50), nullable=True)
    estado_civil: Mapped[str | None] = mapped_column(String(30), nullable=True)
    profissao: Mapped[str | None] = mapped_column(String(100), nullable=True)
    rg: Mapped[str | None] = mapped_column(String(20), nullable=True)
    orgao_emissor_rg: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cpf: Mapped[str | None] = mapped_column(String(14), nullable=True)
    endereco: Mapped[str | None] = mapped_column(String(200), nullable=True)
    numero_end: Mapped[str | None] = mapped_column(String(10), nullable=True)
    bairro: Mapped[str | None] = mapped_column(String(100), nullable=True)
    cidade: Mapped[str | None] = mapped_column(String(100), nullable=True)
    uf: Mapped[str | None] = mapped_column(String(2), nullable=True)
    cep: Mapped[str | None] = mapped_column(String(10), nullable=True)

    contrato: Mapped["Contrato"] = relationship("Contrato", back_populates="partes")
    cliente: Mapped["Cliente | None"] = relationship("Cliente")  # noqa: F821


class Clausula(Base):
    __tablename__ = "clausulas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tipo_contrato: Mapped[str] = mapped_column(String(50), nullable=False)
    titulo: Mapped[str] = mapped_column(String(100), nullable=False)
    conteudo: Mapped[str] = mapped_column(Text, nullable=False)
    obrigatoria: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    parametros: Mapped[str | None] = mapped_column(Text, nullable=True)
    conflitos_com: Mapped[str | None] = mapped_column(Text, nullable=True)
    substitui: Mapped[str | None] = mapped_column(Text, nullable=True)
    grupo_radio: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ordem_padrao: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def get_parametros(self) -> list[dict]:
        if not self.parametros:
            return []
        return json.loads(self.parametros)

    def get_conflitos_com(self) -> list[str]:
        if not self.conflitos_com:
            return []
        return json.loads(self.conflitos_com)

    def get_substitui(self) -> list[str]:
        if not self.substitui:
            return []
        return json.loads(self.substitui)


class ContratoClausula(Base):
    __tablename__ = "contrato_clausulas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), nullable=False)
    clausula_id: Mapped[int | None] = mapped_column(ForeignKey("clausulas.id"), nullable=True)
    ordem: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    titulo: Mapped[str] = mapped_column(String(100), nullable=False)
    conteudo_final: Mapped[str] = mapped_column(Text, nullable=False)
    parametros_valores: Mapped[str | None] = mapped_column(Text, nullable=True)

    contrato: Mapped["Contrato"] = relationship("Contrato", back_populates="clausulas")
    clausula: Mapped["Clausula | None"] = relationship("Clausula")


class Testemunha(Base):
    __tablename__ = "testemunhas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), nullable=False)
    ordem: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    nome: Mapped[str] = mapped_column(String(200), nullable=False)
    rg: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cpf: Mapped[str | None] = mapped_column(String(14), nullable=True)

    contrato: Mapped["Contrato"] = relationship("Contrato", back_populates="testemunhas")
