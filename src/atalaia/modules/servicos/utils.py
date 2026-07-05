from __future__ import annotations

import subprocess
from pathlib import Path

from atalaia.modules.servicos.exceptions import (
    ConversaoPDFError,
    TemplateNaoEncontradoError,
)

from atalaia.paths import get_templates_dir
_TEMPLATES_DIR = get_templates_dir("servicos")
FOTO_PLACEHOLDER = _TEMPLATES_DIR / "foto_placeholder.png"

# Garante que os templates existem na primeira importação
def _garantir_templates() -> None:
    from atalaia.modules.servicos.templates._criar_templates import _garantir_templates as _gt
    _gt()

_garantir_templates()


def caminho_template(nome: str) -> Path:
    path = _TEMPLATES_DIR / nome
    if not path.exists():
        raise TemplateNaoEncontradoError(f"Template não encontrado: {nome}")
    return path


def renderizar_template(
    nome_template: str,
    contexto: dict,
    pasta_destino: Path | None = None,
) -> Path:
    """Renderiza template .docx com docxtpl e salva na pasta indicada.

    Se pasta_destino for None, usa pasta mensal padrão (fallback legado).
    Converte a chave "foto" para InlineImage automaticamente.
    """
    import jinja2
    from docxtpl import DocxTemplate
    from datetime import datetime

    tmpl_path = caminho_template(nome_template)
    tpl = DocxTemplate(str(tmpl_path))

    # Trabalha em cópia para não mutar o dict original (que vai ao dados_json)
    ctx = dict(contexto)

    # Converter "foto" string → InlineImage (template ignora se {{ foto }} ausente)
    if "foto" in ctx:
        from docxtpl import InlineImage
        from docx.shared import Cm
        foto_str = ctx["foto"] if isinstance(ctx["foto"], str) else ""
        foto_path = Path(foto_str) if foto_str else None
        if foto_path and foto_path.exists():
            ctx["foto"] = InlineImage(tpl, str(foto_path), width=Cm(3), height=Cm(4))
        elif FOTO_PLACEHOLDER.exists():
            ctx["foto"] = InlineImage(tpl, str(FOTO_PLACEHOLDER), width=Cm(3), height=Cm(4))
        else:
            ctx.pop("foto")  # remove para evitar erro se template usa {{ foto }}

    jinja_env = jinja2.Environment(undefined=jinja2.ChainableUndefined)
    tpl.render(ctx, jinja_env=jinja_env)

    pasta_saida = pasta_destino if pasta_destino is not None else _pasta_saida()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome_base = contexto.get("nome", "documento").replace(" ", "_")[:40]
    docx_path = pasta_saida / f"{nome_base}_{ts}.docx"
    tpl.save(str(docx_path))
    return docx_path


def converter_para_pdf(docx_path: Path) -> Path:
    """Converte .docx → .pdf via docx2pdf (usa Microsoft Word)."""
    try:
        from docx2pdf import convert
        pdf_path = docx_path.with_suffix(".pdf")
        convert(str(docx_path), str(pdf_path))
        if not pdf_path.exists():
            raise ConversaoPDFError("PDF não foi gerado — Word pode não estar instalado.")
        return pdf_path
    except ImportError:
        raise ConversaoPDFError("docx2pdf não está instalado.")
    except Exception as e:
        raise ConversaoPDFError(f"Erro ao converter para PDF: {e}") from e


def abrir_arquivo(path: Path) -> None:
    """Abre o arquivo com o aplicativo padrão do sistema."""
    import os
    os.startfile(str(path))


def _pasta_saida() -> Path:
    from datetime import datetime
    mes = datetime.now().strftime("%Y-%m")
    pasta = Path.home() / "Documents" / "Atalaia" / "Documentos" / mes
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


TEMPLATES_CURRICULO = [
    ("curriculo_basico_1.docx",   "Básico 1",    "basico"),
    ("curriculo_basico_2.docx",   "Básico 2",    "basico"),
    ("curriculo_basico_3.docx",   "Básico 3",    "basico"),
    ("curriculo_avancado.docx",   "Avançado",    "avancado"),
    ("curriculo_avancado_2.docx", "Avançado 2",  "avancado"),
    ("curriculo_lattes.docx",     "Lattes",      "lattes"),
]
