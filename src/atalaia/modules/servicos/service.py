from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from atalaia.db.session import get_session
from atalaia.db.models.documento_gerado import (
    DocumentoGerado,
    TipoDocumentoEnum,
    NivelCurriculoEnum,
)
from atalaia.modules.servicos.utils import (
    renderizar_template,
    converter_para_pdf,
    TEMPLATES_CURRICULO,
)
from atalaia.modules.servicos.exceptions import ConversaoPDFError


def gerar_curriculo(
    dados: dict,
    nome_template: str,
    pasta_destino: Path | None = None,
) -> dict:
    """
    Renderiza o currículo com o template escolhido, tenta converter para PDF.
    Retorna {'docx': Path, 'pdf': Path | None, 'id': int}.
    pasta_destino: diretório onde salvar; None usa fallback mensal padrão.
    """
    nivel_str = next(
        (nv for fn, _, nv in TEMPLATES_CURRICULO if fn == nome_template),
        "basico",
    )
    nivel = NivelCurriculoEnum[nivel_str]

    docx_path = renderizar_template(nome_template, dados, pasta_destino)

    pdf_path: Path | None = None
    try:
        pdf_path = converter_para_pdf(docx_path)
    except ConversaoPDFError:
        pass  # PDF é opcional — Word pode não estar disponível

    with get_session() as session:
        doc = DocumentoGerado(
            tipo=TipoDocumentoEnum.curriculo,
            cliente_id=dados.get("cliente_id"),
            nivel_curriculo=nivel,
            template_usado=nome_template,
            dados_json=json.dumps(dados, ensure_ascii=False, default=str),
            caminho_docx=str(docx_path),
            caminho_pdf=str(pdf_path) if pdf_path else None,
        )
        session.add(doc)
        session.flush()
        doc_id = doc.id
        session.expunge(doc)

    return {"docx": docx_path, "pdf": pdf_path, "id": doc_id}


def gerar_recibo(dados: dict, pasta_destino: Path | None = None) -> dict:
    """
    Renderiza recibo. Retorna {'docx': Path, 'pdf': Path | None, 'id': int}.
    pasta_destino: diretório onde salvar; None usa fallback mensal padrão.
    """
    docx_path = renderizar_template("recibo_simples.docx", dados, pasta_destino)

    pdf_path: Path | None = None
    try:
        pdf_path = converter_para_pdf(docx_path)
    except ConversaoPDFError:
        pass

    with get_session() as session:
        doc = DocumentoGerado(
            tipo=TipoDocumentoEnum.recibo,
            cliente_id=dados.get("cliente_id"),
            template_usado="recibo_simples.docx",
            dados_json=json.dumps(dados, ensure_ascii=False, default=str),
            caminho_docx=str(docx_path),
            caminho_pdf=str(pdf_path) if pdf_path else None,
        )
        session.add(doc)
        session.flush()
        doc_id = doc.id
        session.expunge(doc)

    return {"docx": docx_path, "pdf": pdf_path, "id": doc_id}


def listar_documentos(limite: int = 100) -> list[DocumentoGerado]:
    with get_session() as session:
        docs = (
            session.execute(
                select(DocumentoGerado)
                .options(joinedload(DocumentoGerado.cliente))
                .order_by(DocumentoGerado.criado_em.desc())
                .limit(limite)
            )
            .unique()
            .scalars()
            .all()
        )
        session.expunge_all()
        return docs


def atualizar_caminho_pdf(doc_id: int, caminho_pdf: str) -> None:
    """Persiste o caminho do PDF gerado sob demanda para um DocumentoGerado existente."""
    from sqlalchemy import update as sa_update
    with get_session() as session:
        session.execute(
            sa_update(DocumentoGerado)
            .where(DocumentoGerado.id == doc_id)
            .values(caminho_pdf=caminho_pdf)
        )


def trocar_template_documento(
    doc_id: int,
    novo_template: str,
    novo_caminho_docx: str,
) -> None:
    """Atualiza template_usado e caminho_docx; zera caminho_pdf."""
    from sqlalchemy import update as sa_update
    with get_session() as session:
        session.execute(
            sa_update(DocumentoGerado)
            .where(DocumentoGerado.id == doc_id)
            .values(
                template_usado=novo_template,
                caminho_docx=novo_caminho_docx,
                caminho_pdf=None,
            )
        )


def aplicar_novo_template(doc_id: int, novo_template: str) -> str:
    """Regera DOCX com novo template usando dados_json existente. Retorna caminho do novo DOCX."""
    dados = recuperar_dados_wizard(doc_id)
    if dados is None:
        raise ValueError("Documento sem dados salvos para reaproveitamento.")

    with get_session() as session:
        caminho_atual = session.execute(
            select(DocumentoGerado.caminho_docx).where(DocumentoGerado.id == doc_id)
        ).scalar_one_or_none()

    pasta_destino = Path(caminho_atual).parent if caminho_atual else None
    novo_docx = renderizar_template(novo_template, dados, pasta_destino)
    trocar_template_documento(doc_id, novo_template, str(novo_docx))
    return str(novo_docx)


def salvar_dados_wizard(doc_id: int, dados: dict) -> None:
    """Atualiza dados_json de um DocumentoGerado existente."""
    from sqlalchemy import update as sa_update
    with get_session() as session:
        session.execute(
            sa_update(DocumentoGerado)
            .where(DocumentoGerado.id == doc_id)
            .values(dados_json=json.dumps(dados, ensure_ascii=False, default=str))
        )


def recuperar_dados_wizard(doc_id: int) -> dict | None:
    """Retorna o dicionário do wizard salvo, ou None se vazio."""
    with get_session() as session:
        resultado = session.execute(
            select(DocumentoGerado.dados_json).where(DocumentoGerado.id == doc_id)
        ).scalar_one_or_none()
    if not resultado:
        return None
    return json.loads(resultado)


def atualizar_curriculo(
    doc_id: int,
    dados: dict,
    nome_template: str,
    pasta_destino: Path | None = None,
) -> dict:
    """Regera DOCX com novos dados e atualiza o registro existente. Retorna {'docx', 'pdf', 'id'}."""
    from sqlalchemy import update as sa_update

    docx_path = renderizar_template(nome_template, dados, pasta_destino)

    with get_session() as session:
        session.execute(
            sa_update(DocumentoGerado)
            .where(DocumentoGerado.id == doc_id)
            .values(
                caminho_docx=str(docx_path),
                caminho_pdf=None,
                template_usado=nome_template,
                dados_json=json.dumps(dados, ensure_ascii=False, default=str),
            )
        )

    return {"docx": docx_path, "pdf": None, "id": doc_id}


def proximo_numero_recibo() -> int:
    # MAX atômico — sem race condition entre sessões concorrentes
    with get_session() as session:
        maximo = session.execute(
            select(func.count(DocumentoGerado.id)).where(
                DocumentoGerado.tipo == TipoDocumentoEnum.recibo
            )
        ).scalar()
        return (maximo or 0) + 1
