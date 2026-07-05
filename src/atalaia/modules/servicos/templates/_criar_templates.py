"""
Gera os templates .docx na pasta templates/ se não existirem.
Chamado automaticamente por utils.py na primeira importação.
Requer: python-docx
"""
from __future__ import annotations

from pathlib import Path

_DIR = Path(__file__).parent


def _garantir_templates() -> None:
    _foto_placeholder()
    _basico_1()
    _basico_2()
    _basico_3()
    _avancado()
    _avancado_2()
    _lattes()
    _recibo()


# ── helpers ──────────────────────────────────────────────────────────────────

def _doc():
    from docx import Document
    return Document()


def _heading(doc, txt: str, level: int = 1):
    doc.add_heading(txt, level=level)


def _par(doc, txt: str):
    doc.add_paragraph(txt)


def _foto_placeholder() -> None:
    path = _DIR / "foto_placeholder.png"
    if path.exists():
        return
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (300, 400), color=(180, 180, 180))
        draw = ImageDraw.Draw(img)
        text = "SEM FOTO"
        draw.text((150 - 32, 200 - 8), text, fill=(80, 80, 80))
        img.save(str(path))
    except ImportError:
        # Fallback sem Pillow: PNG cinza mínimo gerado manualmente
        import struct, zlib
        def _chunk(tipo, data):
            c = zlib.crc32(tipo + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + tipo + data + struct.pack(">I", c)
        w, h = 30, 40
        raw = b"".join(b"\x00" + bytes([180] * 3 * w) for _ in range(h))
        png = (b"\x89PNG\r\n\x1a\n"
               + _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
               + _chunk(b"IDAT", zlib.compress(raw))
               + _chunk(b"IEND", b""))
        path.write_bytes(png)


def _salvar(doc, nome: str) -> None:
    path = _DIR / nome
    if not path.exists():
        doc.save(str(path))


def _salvar_forca(doc, nome: str) -> None:
    """Sempre sobrescreve — usado ao atualizar estrutura dos templates principais."""
    doc.save(str(_DIR / nome))


# ── Básico 1 — limpo, cronológico reverso ────────────────────────────────────

def _basico_1() -> None:
    nome = "curriculo_basico_1.docx"
    doc = _doc()

    _heading(doc, "{{ nome }}", 1)
    _par(doc, "{{ telefone }}  |  {{ email }}  |  {{ endereco }}, nº {{ numero }}  |  {{ bairro }}")
    _par(doc, "Nascimento: {{ nascimento }}   Estado Civil: {{ estado_civil }}   Nacionalidade: {{ nacionalidade }}{% if cnh %}   CNH: {{ cnh }}{% endif %}")
    doc.add_paragraph("")

    _heading(doc, "OBJETIVO", 2)
    _par(doc, "{{ objetivo }}")

    _heading(doc, "FORMAÇÃO ACADÊMICA", 2)
    _par(doc,
         "{% for f in formacoes %}"
         "{{ f.grau }} em {{ f.curso }} — {{ f.escola }} ({{ f.ano_conclusao }})\n"
         "{% endfor %}")

    _heading(doc, "EXPERIÊNCIA PROFISSIONAL", 2)
    _par(doc,
         "{% for e in experiencias %}"
         "{{ e.empresa }} | {{ e.cargo }} | {{ e.periodo }}\n"
         "{{ e.descricao }}\n\n"
         "{% endfor %}")

    _heading(doc, "IDIOMAS", 2)
    _par(doc, "{{ idiomas }}")

    _heading(doc, "HABILIDADES", 2)
    _par(doc, "{{ habilidades }}")

    _heading(doc, "DISPONIBILIDADE", 2)
    _par(doc, "{{ disponibilidade }}")

    _salvar_forca(doc, nome)


# ── Básico 2 — dividido em colunas via tabela, com foto ──────────────────────

def _basico_2() -> None:
    nome = "curriculo_basico_2.docx"
    doc = _doc()

    _heading(doc, "{{ nome }}", 1)

    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = "Table Grid"
    c0, c1 = tbl.rows[0].cells
    c0.text = (
        "{{ telefone }}\n{{ email }}\n"
        "{{ endereco }}, nº {{ numero }}\n{{ bairro }} — {{ cidade }}\n"
        "Nascimento: {{ nascimento }}\n"
        "Estado Civil: {{ estado_civil }}"
    )
    c1.paragraphs[0].text = "{{ foto }}"

    doc.add_paragraph("")
    _heading(doc, "OBJETIVO", 2)
    _par(doc, "{{ objetivo }}")

    _heading(doc, "FORMAÇÃO", 2)
    _par(doc,
         "{% for f in formacoes %}"
         "• {{ f.grau }} — {{ f.escola }} / {{ f.curso }} ({{ f.ano_conclusao }})\n"
         "{% endfor %}")

    _heading(doc, "EXPERIÊNCIAS", 2)
    _par(doc,
         "{% for e in experiencias %}"
         "▸ {{ e.empresa }}  —  {{ e.cargo }}  |  {{ e.periodo }}\n"
         "  {{ e.descricao }}\n\n"
         "{% endfor %}")

    _heading(doc, "IDIOMAS", 2)
    _par(doc, "{{ idiomas }}")

    _heading(doc, "HABILIDADES E QUALIFICAÇÕES", 2)
    _par(doc, "{{ habilidades }}")

    _heading(doc, "DISPONIBILIDADE", 2)
    _par(doc, "{{ disponibilidade }}")

    _salvar_forca(doc, nome)


# ── Avançado — rico, com resumo profissional, habilidades e atitudes ──────────

def _avancado() -> None:
    nome = "curriculo_avancado.docx"
    doc = _doc()

    # Cabeçalho: nome+contato à esquerda, foto à direita
    tbl_h = doc.add_table(rows=1, cols=2)
    tbl_h.style = "Table Grid"
    c0, c1 = tbl_h.rows[0].cells
    c0.paragraphs[0].add_run("{{ nome }}").bold = True
    c0.add_paragraph("{{ telefone }}  ·  {{ email }}")
    c0.add_paragraph("{{ endereco }}, nº {{ numero }}, {{ bairro }}, {{ cidade }}")
    c0.add_paragraph("Nascimento: {{ nascimento }}   Estado Civil: {{ estado_civil }}   Nacionalidade: {{ nacionalidade }}")
    c1.paragraphs[0].text = "{{ foto }}"
    doc.add_paragraph("")

    _heading(doc, "RESUMO PROFISSIONAL", 2)
    _par(doc, "{{ resumo_profissional }}{% if not resumo_profissional %}{{ objetivo }}{% endif %}")

    _heading(doc, "FORMAÇÃO ACADÊMICA", 2)
    _par(doc,
         "{% for f in formacoes %}"
         "{{ f.grau }} em {{ f.curso }}\n"
         "{{ f.escola }}  —  Conclusão: {{ f.ano_conclusao }}\n\n"
         "{% endfor %}")

    _heading(doc, "EXPERIÊNCIA PROFISSIONAL", 2)
    _par(doc,
         "{% for e in experiencias %}"
         "{{ e.empresa }}\n"
         "Cargo: {{ e.cargo }}  |  Período: {{ e.periodo }}\n\n"
         "Atividades desenvolvidas:\n"
         "{{ e.descricao }}\n\n"
         "{% endfor %}")

    _heading(doc, "IDIOMAS", 2)
    _par(doc, "{{ idiomas }}")

    _heading(doc, "HABILIDADES E COMPETÊNCIAS", 2)
    _par(doc, "{{ habilidades }}")

    _heading(doc, "ATITUDES / CARACTERÍSTICAS", 2)
    _par(doc, "{{ atitudes }}")

    _heading(doc, "OUTRAS INFORMAÇÕES", 2)
    _par(doc, "{{ outras_informacoes }}")

    _heading(doc, "DISPONIBILIDADE", 2)
    _par(doc, "{{ disponibilidade }}")

    _salvar_forca(doc, nome)


# ── Lattes — estrutura acadêmica com áreas e artigos ─────────────────────────

def _lattes() -> None:
    nome = "curriculo_lattes.docx"
    doc = _doc()

    _heading(doc, "CURRÍCULO LATTES", 1)

    # Cabeçalho: dados pessoais à esquerda, foto à direita
    tbl_h = doc.add_table(rows=1, cols=2)
    tbl_h.style = "Table Grid"
    c0, c1 = tbl_h.rows[0].cells
    c0.paragraphs[0].add_run("{{ nome }}").bold = True
    c0.add_paragraph("Nascimento: {{ nascimento }}   Nacionalidade: {{ nacionalidade }}")
    c0.add_paragraph("Contato: {{ telefone }}  |  {{ email }}")
    c0.add_paragraph("Endereço: {{ endereco }}, nº {{ numero }}, {{ bairro }}, {{ cidade }}")
    c1.paragraphs[0].text = "{{ foto }}"
    doc.add_paragraph("")

    _heading(doc, "1. RESUMO", 2)
    _par(doc, "{{ resumo_profissional }}{% if not resumo_profissional %}{{ objetivo }}{% endif %}")

    _heading(doc, "2. FORMAÇÃO ACADÊMICA / TITULAÇÃO", 2)
    _par(doc,
         "{% for f in formacoes %}"
         "{{ f.ano_conclusao }}  —  {{ f.grau }}\n"
         "{{ f.curso }}, {{ f.escola }}\n\n"
         "{% endfor %}")

    _heading(doc, "3. ATUAÇÃO PROFISSIONAL", 2)
    _par(doc,
         "{% for e in experiencias %}"
         "{{ e.periodo }}  —  {{ e.empresa }}\n"
         "Vínculo: {{ e.cargo }}\n"
         "{{ e.descricao }}\n\n"
         "{% endfor %}")

    _heading(doc, "4. ÁREAS DE ATUAÇÃO", 2)
    _par(doc,
         "{% for a in areas_atuacao %}"
         "{{ a.grande_area }} > {{ a.area }} > {{ a.subarea }}\n"
         "{% endfor %}")

    _heading(doc, "5. IDIOMAS", 2)
    _par(doc, "{{ idiomas }}")

    _heading(doc, "6. HABILIDADES", 2)
    _par(doc, "{{ habilidades }}")

    _heading(doc, "7. ARTIGOS PUBLICADOS", 2)
    _par(doc,
         "{% for art in artigos %}"
         "{{ art.titulo }}\n"
         "{{ art.autores }}\n"
         "{{ art.periodico }}, {{ art.ano }}\n\n"
         "{% endfor %}")

    _heading(doc, "8. OUTRAS INFORMAÇÕES", 2)
    _par(doc, "{{ outras_informacoes }}")

    _salvar_forca(doc, nome)


# ── Básico 3 — modelo simples (campos planos, sem listas) ────────────────────

def _basico_3() -> None:
    nome = "curriculo_basico_3.docx"
    if (_DIR / nome).exists():
        return
    doc = _doc()

    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Cabeçalho — nome em destaque
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("{{ nome }}")
    run.bold = True
    run.font.size = Pt(16)

    # Dados pessoais
    _par(doc, "Data de nascimento: {{ data_nascimento }}   Estado Civil: {{ estado_civil }}   Nacionalidade: {{ nacionalidade }}")
    _par(doc, "Endereço: {{ endereco }}, nº {{ numero }}   Bairro: {{ bairro }}   Cidade: {{ cidade }}")
    _par(doc, "Telefone: {{ telefone }}")
    doc.add_paragraph("")

    _heading(doc, "DOCUMENTOS PESSOAIS", 2)
    _par(doc, "Todos os documentos serão apresentados assim que solicitados.")

    _heading(doc, "ESCOLARIDADE", 2)
    _par(doc, "{{ escolaridade }}")

    _heading(doc, "EXPERIÊNCIA PROFISSIONAL", 2)
    _par(doc, "Empresa: {{ empresa_1 }}   Função: {{ cargo_1 }}   Período: {{ periodo_1 }}")
    doc.add_paragraph("")
    _par(doc, "Empresa: {{ empresa_2 }}   Função: {{ cargo_2 }}   Período: {{ periodo_2 }}")

    _heading(doc, "OUTRAS EXPERIÊNCIAS", 2)
    _par(doc, "{{ outras_experiencias }}")

    _heading(doc, "HABILIDADES / RESUMO DAS QUALIFICAÇÕES", 2)
    _par(doc, "{{ habilidades }}")

    _heading(doc, "ATITUDES / CARACTERÍSTICAS DE PERSONALIDADE", 2)
    _par(doc, "{{ atitudes }}")

    _heading(doc, "OBJETIVO PESSOAL", 2)
    _par(doc, "{{ objetivo }}")

    _heading(doc, "DISPONIBILIDADE", 2)
    _par(doc, "{{ disponibilidade }}")

    _salvar(doc, nome)


# ── Avançado 2 — cabeçalho destacado, campos planos ──────────────────────────

def _avancado_2() -> None:
    nome = "curriculo_avancado_2.docx"
    if (_DIR / nome).exists():
        return
    doc = _doc()

    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Nome em destaque
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("{{ nome }}")
    run.bold = True
    run.font.size = Pt(18)

    doc.add_paragraph("")

    # Bloco de contato via tabela sem borda
    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = "Table Grid"
    c0, c1 = tbl.rows[0].cells
    c0.text = (
        "Endereço: {{ endereco }}, nº {{ numero }}, {{ bairro }}, {{ cidade }}\n"
        "Telefone: {{ telefone }}\n"
        "E-mail: {{ email }}"
    )
    c1.text = "Nacionalidade: {{ nacionalidade }}"

    doc.add_paragraph("")

    _heading(doc, "RESUMO", 2)
    _par(doc, "{{ resumo }}")

    _heading(doc, "ESCOLARIDADE", 2)
    _par(doc, "{{ escolaridade }}")
    _par(doc, "{{ curso }} ({{ periodo_formacao }})")

    _heading(doc, "EXPERIÊNCIA PROFISSIONAL", 2)

    _par(doc, "{{ cargo_1 }}   {{ periodo_emprego_1 }}")
    _par(doc, "{{ empresa_1 }} — {{ cidade_empresa_1 }}")
    _par(doc, "{{ descricao_1 }}")
    doc.add_paragraph("")

    _par(doc, "{{ cargo_2 }}   {{ periodo_emprego_2 }}")
    _par(doc, "{{ empresa_2 }} — {{ cidade_empresa_2 }}")
    _par(doc, "{{ descricao_2 }}")
    doc.add_paragraph("")

    _par(doc, "{{ cargo_3 }}   {{ periodo_emprego_3 }}")
    _par(doc, "{{ empresa_3 }} — {{ cidade_empresa_3 }}")
    _par(doc, "{{ descricao_3 }}")

    _heading(doc, "HABILIDADES / RESUMO DAS QUALIFICAÇÕES", 2)
    _par(doc, "{{ habilidades }}")

    _heading(doc, "ATITUDES / CARACTERÍSTICAS DE PERSONALIDADE", 2)
    _par(doc, "{{ atitudes }}")

    _heading(doc, "DISPONIBILIDADE", 2)
    _par(doc, "{{ disponibilidade }}")

    _salvar(doc, nome)


# ── Recibo ────────────────────────────────────────────────────────────────────

def _recibo() -> None:
    nome = "recibo_simples.docx"
    if (_DIR / nome).exists():
        return
    doc = _doc()

    _heading(doc, "RECIBO", 1)
    _par(doc, "Nº {{ numero_recibo }}                              Data: {{ data }}")
    doc.add_paragraph("")

    _par(doc,
         "Recebi de {{ nome_cliente }} ({{ documento_cliente }}), "
         "a importância de R$ {{ valor }} ({{ valor_extenso }}), "
         "referente a: {{ descricao_servico }}.")
    doc.add_paragraph("")
    _par(doc, "Forma de pagamento: {{ forma_pagamento }}")
    doc.add_paragraph("")
    doc.add_paragraph("")
    _par(doc, "_" * 50)
    _par(doc, "{{ nome_empresa }}")
    _par(doc, "{{ cnpj_empresa }}")
    _par(doc, "{{ endereco_empresa }}")

    _salvar(doc, nome)


if __name__ == "__main__":
    _garantir_templates()
    print("Templates criados em", _DIR)
