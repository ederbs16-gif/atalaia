from __future__ import annotations

import json
import unicodedata
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from atalaia.db.session import get_session
from atalaia.modules.contratos.models import (
    Clausula,
    Contrato,
    ContratoClausula,
    ContratoParte,
    Testemunha,
)


# ---------------------------------------------------------------------------
# Numeração
# ---------------------------------------------------------------------------

def proximo_numero_contrato(ano: int) -> str:
    """Gera próximo número no formato 2026/001 usando COUNT atômico."""
    prefixo = f"{ano}/"
    with get_session() as session:
        total = session.execute(
            select(func.count(Contrato.id)).where(
                Contrato.numero.like(f"{prefixo}%")
            )
        ).scalar() or 0
        return f"{prefixo}{total + 1:03d}"


# ---------------------------------------------------------------------------
# Contratos
# ---------------------------------------------------------------------------

def _carregar_contrato(session, contrato_id: int) -> Contrato | None:
    return session.execute(
        select(Contrato)
        .options(
            joinedload(Contrato.partes),
            joinedload(Contrato.clausulas),
            joinedload(Contrato.testemunhas),
        )
        .where(Contrato.id == contrato_id)
    ).unique().scalar_one_or_none()


def criar_contrato(dados: dict) -> Contrato:
    """Cria contrato com partes, cláusulas e testemunhas em uma transação.

    dados = {
        "tipo": str,
        "subtipo": str | None,
        "data_contrato": date,
        "dados_objeto": dict,
        "dados_negocio": dict,
        "clausula_especial": str | None,
        "partes": [{"papel": str, "ordem": int, "cliente_id": int | None, ...}],
        "clausulas": [{"clausula_id": int | None, "ordem": int,
                       "titulo": str, "conteudo_final": str}],
        "testemunhas": [{"ordem": int, "nome": str, "rg": str|None, "cpf": str|None}],
    }
    """
    ano = dados.get("data_contrato", date.today())
    if isinstance(ano, date):
        ano = ano.year
    else:
        ano = date.today().year

    with get_session() as session:
        numero = proximo_numero_contrato(ano)

        dados_objeto = dados.get("dados_objeto")
        dados_negocio = dados.get("dados_negocio")

        contrato = Contrato(
            numero=numero,
            tipo=dados["tipo"],
            subtipo=dados.get("subtipo"),
            data_contrato=dados["data_contrato"],
            dados_objeto=json.dumps(dados_objeto, ensure_ascii=False) if isinstance(dados_objeto, dict) else dados_objeto,
            dados_negocio=json.dumps(dados_negocio, ensure_ascii=False) if isinstance(dados_negocio, dict) else dados_negocio,
            clausula_especial=dados.get("clausula_especial"),
        )
        session.add(contrato)
        session.flush()

        for p in dados.get("partes", []):
            parte = ContratoParte(
                contrato_id=contrato.id,
                papel=p["papel"],
                ordem=p.get("ordem", 1),
                cliente_id=p.get("cliente_id"),
                nome=p["nome"],
                nacionalidade=p.get("nacionalidade"),
                estado_civil=p.get("estado_civil"),
                profissao=p.get("profissao"),
                rg=p.get("rg"),
                orgao_emissor_rg=p.get("orgao_emissor_rg"),
                cpf=p.get("cpf"),
                endereco=p.get("endereco"),
                numero_end=p.get("numero_end"),
                bairro=p.get("bairro"),
                cidade=p.get("cidade"),
                uf=p.get("uf"),
                cep=p.get("cep"),
            )
            session.add(parte)

        for c in dados.get("clausulas", []):
            cc = ContratoClausula(
                contrato_id=contrato.id,
                clausula_id=c.get("clausula_id"),
                ordem=c.get("ordem", 0),
                titulo=c["titulo"],
                conteudo_final=c["conteudo_final"],
                parametros_valores=c.get("parametros_valores"),
            )
            session.add(cc)

        for t in dados.get("testemunhas", []):
            testemunha = Testemunha(
                contrato_id=contrato.id,
                ordem=t.get("ordem", 1),
                nome=t["nome"],
                rg=t.get("rg"),
                cpf=t.get("cpf"),
            )
            session.add(testemunha)

        session.flush()
        contrato_id = contrato.id

    with get_session() as session:
        c = _carregar_contrato(session, contrato_id)
        session.expunge_all()
        return c


def listar_contratos(
    tipo: str | None = None,
    ativo: bool = True,
) -> list[Contrato]:
    """Lista contratos com joinedload de partes, cláusulas e testemunhas."""
    with get_session() as session:
        q = (
            select(Contrato)
            .options(
                joinedload(Contrato.partes),
                joinedload(Contrato.clausulas),
                joinedload(Contrato.testemunhas),
            )
            .where(Contrato.ativo == ativo)
        )
        if tipo is not None:
            q = q.where(Contrato.tipo == tipo)
        q = q.order_by(Contrato.numero)
        resultado = session.execute(q).unique().scalars().all()
        session.expunge_all()
        return list(resultado)


def buscar_contrato(contrato_id: int) -> Contrato | None:
    """Busca contrato por ID com todos os relacionamentos carregados."""
    with get_session() as session:
        c = _carregar_contrato(session, contrato_id)
        if c is not None:
            session.expunge_all()
        return c


def atualizar_caminhos(
    contrato_id: int,
    caminho_docx: str | None = None,
    caminho_pdf: str | None = None,
) -> None:
    """Atualiza caminhos de arquivo. UPDATE atômico."""
    with get_session() as session:
        c = session.get(Contrato, contrato_id)
        if c is None:
            return
        if caminho_docx is not None:
            c.caminho_docx = caminho_docx
        if caminho_pdf is not None:
            c.caminho_pdf = caminho_pdf


def desativar_contrato(contrato_id: int) -> None:
    """Soft-delete via ativo=False."""
    with get_session() as session:
        c = session.get(Contrato, contrato_id)
        if c is not None:
            c.ativo = False


# ---------------------------------------------------------------------------
# Cláusulas (biblioteca mestre)
# ---------------------------------------------------------------------------

_TIPOS_CONTRATO_VALIDOS = {
    "locacao_residencial", "locacao_comercial", "venda_imovel", "venda_veiculo",
    "cessao_direitos", "permuta", "prestacao_servico",
}


def listar_clausulas(tipo_contrato: str) -> list[Clausula]:
    """Lista cláusulas ativas para o tipo, incluindo as de tipos abrangentes
    ('todos' para qualquer tipo válido, e 'locacao_todos' para locação
    residencial/comercial). Tipos desconhecidos não recebem as abrangentes.
    Ordem: obrigatórias primeiro, depois por ordem_padrao.
    """
    if tipo_contrato not in _TIPOS_CONTRATO_VALIDOS:
        tipos = [tipo_contrato]
    else:
        tipos = [tipo_contrato, "todos"]
        if tipo_contrato in ("locacao_residencial", "locacao_comercial"):
            tipos.append("locacao_todos")

    with get_session() as session:
        resultado = session.execute(
            select(Clausula)
            .where(
                Clausula.tipo_contrato.in_(tipos),
                Clausula.ativo == True,
            )
            .order_by(Clausula.obrigatoria.desc(), Clausula.ordem_padrao)
        ).scalars().all()
        session.expunge_all()
        return list(resultado)


def listar_clausulas_tipo_com_inativas(tipo_contrato: str) -> list[Clausula]:
    """Lista todas as cláusulas (ativas e inativas) de um tipo, ordenadas por ordem_padrao."""
    with get_session() as session:
        resultado = session.execute(
            select(Clausula)
            .where(Clausula.tipo_contrato == tipo_contrato)
            .order_by(Clausula.ordem_padrao)
        ).scalars().all()
        session.expunge_all()
        return list(resultado)


def _normalizar(texto: str) -> str:
    return unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower()


def buscar_contratos(
    termo: str = "",
    tipo: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    ativo: bool = True,
) -> list[Contrato]:
    """Lista contratos com joinedload, filtrando por termo (nome de parte), tipo e período."""
    with get_session() as session:
        q = (
            select(Contrato)
            .options(
                joinedload(Contrato.partes),
                joinedload(Contrato.clausulas),
                joinedload(Contrato.testemunhas),
            )
            .where(Contrato.ativo == ativo)
        )
        if tipo:
            q = q.where(Contrato.tipo == tipo)
        if data_inicio:
            q = q.where(Contrato.data_contrato >= data_inicio)
        if data_fim:
            q = q.where(Contrato.data_contrato <= data_fim)
        q = q.order_by(Contrato.data_contrato.desc(), Contrato.numero)
        resultado = session.execute(q).unique().scalars().all()
        session.expunge_all()

    # Filtro por nome de parte em Python (sem acento, case-insensitive)
    if termo.strip():
        norm = _normalizar(termo.strip())
        resultado = [
            c for c in resultado
            if any(norm in _normalizar(p.nome) for p in c.partes)
        ]
    return list(resultado)


def listar_clausulas_todas(mostrar_inativas: bool = False) -> list[Clausula]:
    """Lista cláusulas de todos os tipos, opcionalmente incluindo inativas."""
    with get_session() as session:
        q = select(Clausula).order_by(Clausula.tipo_contrato, Clausula.ordem_padrao)
        if not mostrar_inativas:
            q = q.where(Clausula.ativo == True)
        resultado = session.execute(q).scalars().all()
        session.expunge_all()
        return list(resultado)


def criar_clausula(dados: dict) -> Clausula:
    with get_session() as session:
        c = Clausula(
            tipo_contrato=dados["tipo_contrato"],
            titulo=dados["titulo"],
            conteudo=dados["conteudo"],
            obrigatoria=dados.get("obrigatoria", False),
            parametros=json.dumps(dados["parametros"], ensure_ascii=False) if dados.get("parametros") else None,
            conflitos_com=json.dumps(dados["conflitos_com"], ensure_ascii=False) if dados.get("conflitos_com") else None,
            substitui=json.dumps(dados["substitui"], ensure_ascii=False) if dados.get("substitui") else None,
            grupo_radio=dados.get("grupo_radio"),
            ordem_padrao=dados.get("ordem_padrao", 0),
        )
        session.add(c)
        session.flush()
        session.expunge(c)
        return c


def atualizar_clausula(clausula_id: int, dados: dict) -> None:
    with get_session() as session:
        c = session.get(Clausula, clausula_id)
        if c is None:
            return
        for campo in ("tipo_contrato", "titulo", "conteudo", "obrigatoria", "grupo_radio", "ordem_padrao"):
            if campo in dados:
                setattr(c, campo, dados[campo])
        for campo_json in ("parametros", "conflitos_com", "substitui"):
            if campo_json in dados:
                val = dados[campo_json]
                setattr(c, campo_json, json.dumps(val, ensure_ascii=False) if val else None)


def desativar_clausula(clausula_id: int) -> None:
    with get_session() as session:
        c = session.get(Clausula, clausula_id)
        if c is not None:
            c.ativo = False
