"""
Gerador de PDF profissional para relatórios do sistema Atalaia.
Usa ReportLab para geração programática independente de qualquer UI.
"""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ── Paleta de cores ──────────────────────────────────────────────────────────
COR_PRIMARIA  = colors.HexColor("#FF6600")
COR_CABECALHO = colors.HexColor("#1a1a2e")
COR_ZEBRA     = colors.HexColor("#f5f5f5")
COR_TOTAL     = colors.HexColor("#fff3e0")
COR_TEXTO     = colors.HexColor("#222222")

_LARGURA_UTIL = A4[0] - 4 * cm


def gerar_pdf_relatorio(
    titulo: str,
    periodo: str,
    secoes: list[dict],
    caminho_saida: Path | None = None,
    nome_empresa: str = "Cyber e Papelaria Atalaia",
) -> bytes:
    """
    Gera um PDF profissional de relatório.

    secoes: lista de dicts, cada um com tipo:
        {"tipo": "tabela",  "titulo": str, "colunas": [...], "dados": [[...]], "totais": [...], "larguras": [...]}
        {"tipo": "grafico", "titulo": str, "imagem_bytes": bytes}
        {"tipo": "texto",   "conteudo": str}
        {"tipo": "kpis",    "titulo": str, "itens": [{"label": str, "valor": str}, ...]}

    Retorna bytes do PDF gerado.
    Se caminho_saida informado, salva também em disco.
    """
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
        title=titulo,
        author=nome_empresa,
    )

    styles = _get_styles()
    story: list = []

    story += _cabecalho(nome_empresa, titulo, periodo, styles)
    story.append(Spacer(1, 0.5 * cm))

    for secao in secoes:
        tipo = secao.get("tipo")
        if tipo == "kpis":
            story += _secao_kpis(secao, styles)
        elif tipo == "tabela":
            story += _secao_tabela(secao, styles)
        elif tipo == "grafico":
            story += _secao_grafico(secao, styles)
        elif tipo == "texto":
            story.append(Paragraph(secao["conteudo"], styles["corpo"]))
        story.append(Spacer(1, 0.4 * cm))

    doc.build(story, onFirstPage=_rodape, onLaterPages=_rodape)

    pdf_bytes = buf.getvalue()
    if caminho_saida:
        caminho_saida.write_bytes(pdf_bytes)

    return pdf_bytes


def matplotlib_para_bytes(fig) -> bytes:
    """
    Converte uma figura matplotlib para bytes PNG em alta resolução.
    dpi=150 garante boa qualidade no PDF sem tamanho excessivo.
    """
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    buf.seek(0)
    return buf.read()


# ── Estilos ──────────────────────────────────────────────────────────────────

def _get_styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "titulo_relatorio": ParagraphStyle(
            "titulo_relatorio",
            parent=base["Title"],
            fontSize=18,
            textColor=COR_PRIMARIA,
            spaceAfter=4,
            alignment=TA_CENTER,
        ),
        "subtitulo": ParagraphStyle(
            "subtitulo",
            parent=base["Normal"],
            fontSize=10,
            textColor=colors.gray,
            spaceAfter=2,
            alignment=TA_CENTER,
        ),
        "titulo_secao": ParagraphStyle(
            "titulo_secao",
            parent=base["Heading2"],
            fontSize=12,
            textColor=COR_CABECALHO,
            spaceBefore=8,
            spaceAfter=4,
        ),
        "corpo": ParagraphStyle(
            "corpo",
            parent=base["Normal"],
            fontSize=9,
            textColor=COR_TEXTO,
            leading=14,
        ),
        "kpi_label": ParagraphStyle(
            "kpi_label",
            parent=base["Normal"],
            fontSize=8,
            textColor=colors.gray,
            alignment=TA_CENTER,
        ),
        "kpi_valor": ParagraphStyle(
            "kpi_valor",
            parent=base["Normal"],
            fontSize=16,
            textColor=COR_PRIMARIA,
            fontName="Helvetica-Bold",
            alignment=TA_CENTER,
        ),
    }


# ── Blocos de conteúdo ────────────────────────────────────────────────────────

def _cabecalho(empresa: str, titulo: str, periodo: str, styles: dict) -> list:
    return [
        Paragraph(empresa, styles["subtitulo"]),
        Paragraph(titulo, styles["titulo_relatorio"]),
        Paragraph(f"Período: {periodo}", styles["subtitulo"]),
        Paragraph(
            f"Gerado em: {datetime.now().strftime('%d/%m/%Y às %H:%M')}",
            styles["subtitulo"],
        ),
        HRFlowable(width="100%", thickness=2, color=COR_PRIMARIA, spaceAfter=6),
    ]


def _secao_kpis(secao: dict, styles: dict) -> list:
    itens = secao.get("itens", [])
    if not itens:
        return []
    story = []
    if secao.get("titulo"):
        story.append(Paragraph(secao["titulo"], styles["titulo_secao"]))

    largura_col = _LARGURA_UTIL / len(itens)
    dados = [
        [Paragraph(i["valor"], styles["kpi_valor"]) for i in itens],
        [Paragraph(i["label"], styles["kpi_label"]) for i in itens],
    ]
    t = Table(dados, colWidths=[largura_col] * len(itens))
    t.setStyle(TableStyle([
        ("BOX",         (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("INNERGRID",   (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("BACKGROUND",  (0, 0), (-1, 0),  COR_TOTAL),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    return story


def _secao_tabela(secao: dict, styles: dict) -> list:
    story = []
    if secao.get("titulo"):
        story.append(Paragraph(secao["titulo"], styles["titulo_secao"]))

    colunas = secao.get("colunas", [])
    dados   = secao.get("dados", [])
    totais  = secao.get("totais")
    larguras = secao.get("larguras")

    if not dados:
        story.append(Paragraph("Sem dados para o período selecionado.", styles["corpo"]))
        return story

    if larguras:
        col_widths = [l * cm for l in larguras]
    else:
        col_widths = [_LARGURA_UTIL / max(len(colunas), 1)] * len(colunas)

    tabela_dados = [colunas] + [[str(c) for c in row] for row in dados]
    if totais:
        tabela_dados.append([str(c) for c in totais])

    t = Table(tabela_dados, colWidths=col_widths, repeatRows=1)

    estilo = [
        ("BACKGROUND",    (0, 0), (-1, 0), COR_CABECALHO),
        ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0), 9),
        ("ALIGN",         (0, 0), (-1, 0), "CENTER"),
        ("FONTSIZE",      (0, 1), (-1, -1), 8),
        ("TEXTCOLOR",     (0, 1), (-1, -1), COR_TEXTO),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("GRID",          (0, 0), (-1, -1), 0.25, colors.lightgrey),
        *[("BACKGROUND", (0, i), (-1, i), COR_ZEBRA)
          for i in range(2, len(tabela_dados), 2)],
    ]

    if totais:
        estilo += [
            ("BACKGROUND", (0, -1), (-1, -1), COR_TOTAL),
            ("FONTNAME",   (0, -1), (-1, -1), "Helvetica-Bold"),
            ("LINEABOVE",  (0, -1), (-1, -1), 1, COR_PRIMARIA),
        ]

    t.setStyle(TableStyle(estilo))
    story.append(t)
    return story


def _secao_grafico(secao: dict, styles: dict) -> list:
    story = []
    if secao.get("titulo"):
        story.append(Paragraph(secao["titulo"], styles["titulo_secao"]))

    img_bytes = secao.get("imagem_bytes")
    if not img_bytes:
        return story

    img = RLImage(BytesIO(img_bytes), width=_LARGURA_UTIL, height=_LARGURA_UTIL * 0.5)
    story.append(img)
    return story


def _rodape(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.gray)
    canvas.drawString(2 * cm, 1.2 * cm, "Atalaia — Sistema de Gestão")
    canvas.drawRightString(
        A4[0] - 2 * cm,
        1.2 * cm,
        f"Página {doc.page}  |  {datetime.now().strftime('%d/%m/%Y')}",
    )
    canvas.restoreState()
