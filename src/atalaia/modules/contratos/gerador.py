"""Gerador de DOCX para contratos."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

if TYPE_CHECKING:
    from atalaia.modules.contratos.models import Contrato

# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------

_MESES = [
    "", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

_ROMANOS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"),  (90, "XC"),  (50,  "L"), (40,  "XL"),
    (10,  "X"),  (9,  "IX"),  (5,   "V"), (4,   "IV"), (1, "I"),
]

# Nomes femininos comuns no Brasil
_NOMES_FEMININOS = {
    "ana", "maria", "julia", "juliana", "paula", "fernanda", "patricia",
    "sandra", "claudia", "marcia", "lucia", "rosa", "beatriz", "bianca",
    "jessica", "amanda", "leticia", "gabriela", "camila", "larissa",
    "natalia", "carolina", "vanessa", "renata", "aline", "adriana",
    "simone", "tatiana", "cristina", "viviane", "eliana", "luciana",
    "debora", "bruna", "rafaela", "miriam", "edilene", "rosangela",
    "aparecida", "fatima", "conceicao", "vera", "alice", "helena",
    "diana", "monica", "luana", "priscila", "carla", "silvana",
}

_NOMES_MASCULINOS = {
    "jose", "joao", "antonio", "francisco", "carlos", "paulo", "pedro",
    "lucas", "luiz", "marcos", "gabriel", "rafael", "daniel", "marcelo",
    "rodrigo", "anderson", "fabio", "alex", "bruno", "diego", "eduardo",
    "felipe", "gustavo", "henrique", "igor", "leandro", "mateus", "nelson",
    "otavio", "renan", "sergio", "tiago", "victor", "wagner", "william",
    "andre", "claudio", "davi", "erick", "fabricio", "gilson", "hugo",
    "ivan", "jorge", "kevin", "leonardo", "mauricio", "nicolas", "osvaldo",
}

_TITULO_CONTRATO: dict[str, str] = {
    "locacao_residencial": "CONTRATO PARTICULAR DE LOCAÇÃO RESIDENCIAL",
    "locacao_comercial":   "CONTRATO PARTICULAR DE LOCAÇÃO COMERCIAL",
    "venda_imovel":        "CONTRATO PARTICULAR DE COMPRA E VENDA DE IMÓVEL",
    "venda_veiculo":       "CONTRATO PARTICULAR DE COMPRA E VENDA DE VEÍCULO",
    "cessao_direitos":     "CONTRATO DE CESSÃO DE DIREITOS",
    "permuta":             "CONTRATO DE PERMUTA",
    "prestacao_servico":   "CONTRATO DE PRESTAÇÃO DE SERVIÇOS",
}

_PAPEL_SINGULAR_PLURAL: dict[str, tuple[str, str]] = {
    "locador":       ("LOCADOR",       "LOCADORES"),
    "locatario":     ("LOCATÁRIO",     "LOCATÁRIOS"),
    "vendedor":      ("VENDEDOR",      "VENDEDORES"),
    "comprador":     ("COMPRADOR",     "COMPRADORES"),
    "cedente":       ("CEDENTE",       "CEDENTES"),
    "cessionario":   ("CESSIONÁRIO",   "CESSIONÁRIOS"),
    "permutante_1":  ("PERMUTANTE 1",  "PERMUTANTES 1"),
    "permutante_2":  ("PERMUTANTE 2",  "PERMUTANTES 2"),
    "contratante":   ("CONTRATANTE",   "CONTRATANTES"),
    "contratado":    ("CONTRATADO",    "CONTRATADOS"),
    "fiador":        ("FIADOR",        "FIADORES"),
}

_ORDEM_PAPEIS: dict[str, list[str]] = {
    "locacao_residencial": ["locador", "locatario", "fiador"],
    "locacao_comercial":   ["locador", "locatario", "fiador"],
    "venda_imovel":        ["vendedor", "comprador"],
    "venda_veiculo":       ["vendedor", "comprador"],
    "cessao_direitos":     ["cedente", "cessionario"],
    "permuta":             ["permutante_1", "permutante_2"],
    "prestacao_servico":   ["contratante", "contratado"],
}


def _ordem_papeis(tipo: str) -> list[str]:
    return _ORDEM_PAPEIS.get(tipo, [])


_TIPO_CONTRATO_DESCRICAO: dict[str, str] = {
    "locacao_residencial": "contrato de locação",
    "locacao_comercial":   "contrato de locação",
    "venda_imovel":        "contrato de compra e venda",
    "venda_veiculo":       "contrato de compra e venda",
    "cessao_direitos":     "contrato de cessão de direitos",
    "permuta":             "contrato de permuta",
    "prestacao_servico":   "contrato de prestação de serviços",
}

_CAMINHO_MAPA: dict[str, str | dict] = {
    "locacao_residencial": "contratos/locacao",
    "locacao_comercial":   "contratos/locacao",
    "venda_imovel": {
        "residencial": "contratos/compra_venda/casa_apt",
        "comercial":   "contratos/compra_venda/casa_apt",
        "terreno":     "contratos/compra_venda/terreno",
        "area_posse":  "contratos/compra_venda/comodato",
        None:          "contratos/compra_venda/casa_apt",
    },
    "venda_veiculo":    "contratos/compra_venda/veiculos",
    "cessao_direitos":  "contratos/compra_venda/casa_apt",
    "permuta":          "contratos/compra_venda/casa_apt",
    "prestacao_servico":"contratos/servicos",
}


# ---------------------------------------------------------------------------
# Funções utilitárias públicas
# ---------------------------------------------------------------------------

def numero_romano(n: int) -> str:
    """Converte inteiro para numeral romano. Ex: 4 → 'IV'."""
    if n <= 0:
        return str(n)
    resultado = ""
    for valor, simbolo in _ROMANOS:
        while n >= valor:
            resultado += simbolo
            n -= valor
    return resultado


def _numero_ordinal(n: int) -> str:
    """Converte inteiro para ordinal feminino. Ex: 1 → '1ª', 21 → '21ª'."""
    return f"{n}ª"


def data_por_extenso(d: date) -> str:
    """Converte date para texto extenso. Ex: date(2026,6,28) → '28 de junho de 2026'."""
    return f"{d.day} de {_MESES[d.month]} de {d.year}"


def formatar_cpf(cpf: str) -> str:
    """Formata CPF removendo não-dígitos e aplicando máscara."""
    digitos = "".join(c for c in (cpf or "") if c.isdigit())
    if len(digitos) == 11:
        return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    return cpf or ""


def _limpar_placeholders(texto: str) -> str:
    """Remove qualquer {placeholder} não substituído do texto final."""
    return re.sub(r"\{[^}]+\}", "", texto).strip()


def formatar_moeda(valor: float) -> str:
    """Formata valor monetário. Ex: 1234.50 → 'R$ 1.234,50'."""
    s = f"{valor:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def _normalizar_nome(nome: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFD", nome).encode("ascii", "ignore").decode().lower()


def _inferir_genero_pelo_nome(nome: str) -> str | None:
    """Infere gênero pelo primeiro nome. Retorna 'F', 'M' ou None."""
    primeiro = _normalizar_nome(nome.strip().split()[0]) if nome.strip() else ""
    if primeiro in _NOMES_FEMININOS:
        return "F"
    if primeiro in _NOMES_MASCULINOS:
        return "M"
    # Terminações femininas comuns
    for suf in ("ane", "iane", "iene", "ine", "ela", "ila"):
        if primeiro.endswith(suf):
            return "F"
    # Terminação genérica 'a' (exceto exceções comuns)
    if primeiro.endswith("a") and primeiro not in ("lua",):
        return "F"
    return None


# ---------------------------------------------------------------------------
# Formatação do documento Word
# ---------------------------------------------------------------------------

def _configurar_documento(doc: Document) -> None:
    """Configura margens e estilos padrão do documento."""
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)

    # Estilo Normal
    estilo = doc.styles["Normal"]
    fonte = estilo.font
    fonte.name = "Times New Roman"
    fonte.size = Pt(12)


def _add_paragrafo(doc: Document, texto: str = "", negrito: bool = False,
                   centralizado: bool = False, justificado: bool = False,
                   espaco_antes: int = 0, espaco_depois: int = 6) -> object:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(espaco_antes)
    p.paragraph_format.space_after = Pt(espaco_depois)
    p.paragraph_format.line_spacing = Pt(13.8)  # ~1.15 × 12pt
    if centralizado:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif justificado:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if texto:
        run = p.add_run(texto)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.bold = negrito
    return p


def _add_linha_assinatura(doc: Document, papel: str, nomes: list[str], lado: str = "esq") -> None:
    """Adiciona linha de assinatura para um papel com 1 ou mais pessoas."""
    for i, nome in enumerate(nomes):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        if i == 0:
            run = p.add_run("_" * 40)
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
        else:
            run = p.add_run("_" * 40)
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)

        p2 = doc.add_paragraph()
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(12)
        label = papel if i == 0 else ""
        r2 = p2.add_run(f"{label} – {nome}" if label else nome)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(11)


# ---------------------------------------------------------------------------
# Qualificação das partes
# ---------------------------------------------------------------------------

def _qualificar_pessoa(pessoa: object, incluir_endereco: bool = True) -> str:
    """Monta texto de qualificação de uma única pessoa."""
    partes_qualificacao: list[str] = []

    nome = getattr(pessoa, "nome", "") or ""
    nac = getattr(pessoa, "nacionalidade", "brasileiro(a)") or "brasileiro(a)"
    ec = getattr(pessoa, "estado_civil", "") or ""
    profissao = getattr(pessoa, "profissao", "") or ""
    rg = getattr(pessoa, "rg", "") or ""
    orgao = getattr(pessoa, "orgao_emissor_rg", "") or ""
    cpf = getattr(pessoa, "cpf", "") or ""
    end = getattr(pessoa, "endereco", "") or ""
    num_end = getattr(pessoa, "numero_end", "") or ""
    bairro = getattr(pessoa, "bairro", "") or ""
    cidade = getattr(pessoa, "cidade", "Campo Grande") or "Campo Grande"
    uf = getattr(pessoa, "uf", "MS") or "MS"

    partes_qualificacao.append(nome.upper())

    if nac:
        partes_qualificacao.append(nac.lower())
    if ec:
        partes_qualificacao.append(ec.lower())
    if profissao:
        partes_qualificacao.append(profissao.lower())

    if rg:
        rg_texto = f"portador(a) do RG nº {rg}"
        if orgao:
            rg_texto += f" {orgao}"
        partes_qualificacao.append(rg_texto)

    if cpf:
        partes_qualificacao.append(f"CPF nº {formatar_cpf(cpf)}")

    endereco_parts = []
    if end:
        endereco_parts.append(f"residente e domiciliado(a) na {end}")
        if num_end:
            endereco_parts[-1] += f", nº {num_end}"
    if bairro:
        endereco_parts.append(f"Bairro {bairro}")
    if cidade:
        cid_texto = f"nesta cidade de {cidade}"
        if uf:
            cid_texto += f" – {uf}"
        endereco_parts.append(cid_texto)

    if endereco_parts and incluir_endereco:
        partes_qualificacao.append(", ".join(endereco_parts))

    return ", ".join(partes_qualificacao)


def _endereco_resumido(p) -> str:
    """Resumo do endereço de uma pessoa, para comparação e texto de 'ambos residentes'."""
    def get(attr):
        return getattr(p, attr, "") or ""
    end = get("endereco")
    num = get("numero_end")
    bairro = get("bairro")
    cidade = get("cidade")
    uf = get("uf")
    if not end:
        return ""
    texto = f"{end}, nº {num}" if num else end
    if bairro:
        texto += f", Bairro {bairro}"
    if cidade:
        texto += f", {cidade}"
        if uf:
            texto += f" – {uf}"
    return texto


def _qualificar_papel(papel_key: str, pessoas: list) -> str:
    """Monta parágrafo de qualificação para um papel com 1 ou mais pessoas."""
    singular, plural = _PAPEL_SINGULAR_PLURAL.get(papel_key, (papel_key.upper(), papel_key.upper() + "S"))

    if len(pessoas) == 1:
        label = singular
        texto_q = _qualificar_pessoa(pessoas[0])
        return f"{label}: {texto_q};"

    # 2+ pessoas
    label = plural
    enderecos = [_endereco_resumido(p) for p in pessoas]
    endereco_comum = len(set(enderecos)) == 1 and enderecos[0]
    partes = []
    for i, p in enumerate(pessoas):
        q = _qualificar_pessoa(p, incluir_endereco=not endereco_comum)
        if i == 0:
            partes.append(q)
        else:
            # Inferir conector
            ec1 = getattr(pessoas[0], "estado_civil", "") or ""
            ec2 = getattr(p, "estado_civil", "") or ""
            nome2 = getattr(p, "nome", "") or ""
            if "casado" in ec1.lower() and "casado" in ec2.lower():
                genero = _inferir_genero_pelo_nome(nome2)
                if genero == "F":
                    conector = "e sua esposa"
                elif genero == "M":
                    conector = "e seu esposo"
                else:
                    conector = "e"
            else:
                conector = "e"
            partes.append(f"{conector} {q}")

    texto = f"{label}: {', '.join(partes)}"
    if endereco_comum:
        texto += f", ambos residentes e domiciliados em {enderecos[0]}"
    texto += ";"
    return texto


# ---------------------------------------------------------------------------
# Seção de vistoria
# ---------------------------------------------------------------------------

def _adicionar_vistoria(doc: Document, dados_objeto: dict) -> None:
    if not dados_objeto.get("vistoria"):
        return

    _add_paragrafo(doc, "", espaco_antes=12)
    _add_paragrafo(doc, "ANEXO I — TERMO DE VISTORIA DO IMÓVEL",
                   negrito=True, centralizado=True, espaco_antes=12)

    data_vis = dados_objeto.get("data_vistoria", "")
    if data_vis:
        _add_paragrafo(doc, f"Data da vistoria: {data_vis}")

    comodos = dados_objeto.get("comodos", [])
    for comodo in comodos:
        nome_comodo = comodo.get("nome", "Cômodo")
        _add_paragrafo(doc, nome_comodo.upper(), negrito=True, espaco_antes=8)
        itens = comodo.get("itens", {})
        for item, avaliacao in itens.items():
            _add_paragrafo(doc, f"  {item}: {avaliacao}", espaco_depois=2)
        obs_comodo = comodo.get("obs", "")
        if obs_comodo:
            _add_paragrafo(doc, f"  Observações: {obs_comodo}", espaco_depois=4)

    obs_geral = dados_objeto.get("obs_geral", "")
    if obs_geral:
        _add_paragrafo(doc, "Observações gerais:", negrito=True, espaco_antes=8)
        _add_paragrafo(doc, obs_geral)


# ---------------------------------------------------------------------------
# Caminho de destino
# ---------------------------------------------------------------------------

def _caminho_destino_contrato(contrato) -> Path:
    from atalaia.utils.config import get_pasta_docs

    pasta_raiz = get_pasta_docs()
    if pasta_raiz is None:
        raise RuntimeError(
            "Pasta de documentos não configurada. "
            "Acesse Configurações → Sistema e defina a pasta."
        )

    subpath_info = _CAMINHO_MAPA.get(contrato.tipo)
    if isinstance(subpath_info, dict):
        subtipo = getattr(contrato, "subtipo", None)
        # Tenta dados_objeto para subtipo se não tiver no model
        if subtipo is None and contrato.dados_objeto:
            try:
                do = json.loads(contrato.dados_objeto)
                subtipo = do.get("subtipo")
            except Exception:
                pass
        subpath = subpath_info.get(subtipo) or subpath_info.get(None, "contratos/locacao")
    else:
        subpath = subpath_info or "contratos/locacao"

    pasta = pasta_raiz / subpath
    pasta.mkdir(parents=True, exist_ok=True)

    nome_parte = ""
    if contrato.partes:
        nome_parte = "_" + contrato.partes[0].nome.replace(" ", "_")[:30]
    numero_safe = contrato.numero.replace("/", "_")
    nome_arquivo = f"{numero_safe}{nome_parte}.docx"
    return pasta / nome_arquivo


# ---------------------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------------------

def gerar_docx_contrato(contrato, caminho_destino: Path | None = None) -> Path:
    """
    Gera o .docx do contrato a partir dos dados persistidos no banco.
    Retorna o caminho do arquivo gerado.
    """
    if caminho_destino is None:
        caminho_destino = _caminho_destino_contrato(contrato)

    # Carregar dados_objeto e dados_negocio
    dados_objeto: dict = {}
    dados_negocio: dict = {}
    try:
        if contrato.dados_objeto:
            dados_objeto = json.loads(contrato.dados_objeto)
    except Exception:
        pass
    try:
        if contrato.dados_negocio:
            dados_negocio = json.loads(contrato.dados_negocio)
    except Exception:
        pass

    doc = Document()
    _configurar_documento(doc)

    # ── 1. Título ─────────────────────────────────────────────────────────
    titulo = _TITULO_CONTRATO.get(contrato.tipo, "CONTRATO PARTICULAR")
    _add_paragrafo(doc, titulo, negrito=True, centralizado=True,
                   espaco_antes=0, espaco_depois=18)

    # ── 2. Qualificação das partes ────────────────────────────────────────
    # Agrupa partes por papel, respeitando a ordem
    papeis_dict: dict[str, list] = {}
    for parte in sorted(contrato.partes, key=lambda p: (p.papel, p.ordem)):
        papeis_dict.setdefault(parte.papel, []).append(parte)

    ordem_preferida = _ordem_papeis(contrato.tipo)
    papeis_vistos = [p for p in ordem_preferida if p in papeis_dict]
    papeis_vistos += [p for p in papeis_dict if p not in papeis_vistos]

    for papel_key in papeis_vistos:
        pessoas = papeis_dict[papel_key]
        texto_qual = _qualificar_papel(papel_key, pessoas)
        p = _add_paragrafo(doc, texto_qual, justificado=True, espaco_depois=8)

    # ── 3. Parágrafo de abertura ──────────────────────────────────────────
    descricao = _TIPO_CONTRATO_DESCRICAO.get(contrato.tipo, "contrato")
    abertura = (
        f"As partes acima identificadas têm, entre si, justo e acertado o presente "
        f"{descricao}, que se regerá pelas cláusulas e condições abaixo descritas."
    )
    _add_paragrafo(doc, abertura, justificado=True, espaco_antes=12, espaco_depois=12)

    # ── 4. Cláusulas ──────────────────────────────────────────────────────
    # Substituições globais derivadas dos dados persistidos do contrato
    subs_globais: dict[str, str] = {
        "{cidade_foro}": "Campo Grande",
        "{uf_foro}": "MS",
    }
    for papel_key, pessoas in papeis_dict.items():
        if pessoas:
            nome = getattr(pessoas[0], "nome", "") or ""
            subs_globais[f"{{{papel_key}}}"] = nome
    if dados_negocio:
        valor = dados_negocio.get("valor_total", 0)
        if valor:
            subs_globais["{valor_aluguel}"] = formatar_moeda(valor)
            subs_globais["{preco}"] = formatar_moeda(valor)

    clausulas = sorted(contrato.clausulas, key=lambda c: c.ordem)
    for i, clausula in enumerate(clausulas, start=1):
        titulo_clausula = (
            f"Cláusula {_numero_ordinal(i)} – {clausula.titulo.upper()}"
        )
        _add_paragrafo(doc, titulo_clausula, negrito=True,
                       espaco_antes=8, espaco_depois=4)
        # Ordem correta: conteudo_final → substituições globais → limpeza residual
        texto = clausula.conteudo_final or ""
        for chave, valor in subs_globais.items():
            texto = texto.replace(chave, valor)
        conteudo = _limpar_placeholders(texto)
        _add_paragrafo(doc, conteudo, justificado=True, espaco_depois=8)

    # ── 5. Local, data e assinaturas ─────────────────────────────────────
    data_contrato = contrato.data_contrato
    if isinstance(data_contrato, date):
        data_texto = f"Campo Grande – MS, {data_por_extenso(data_contrato)}"
    else:
        data_texto = "Campo Grande – MS"
    _add_paragrafo(doc, "", espaco_antes=18)
    _add_paragrafo(doc, data_texto, centralizado=True, espaco_depois=24)

    # Linhas de assinatura por papel
    for papel_key in papeis_vistos:
        if papel_key == "fiador":
            continue  # fiador assina separado
        pessoas = papeis_dict[papel_key]
        nomes = [getattr(p, "nome", "") for p in pessoas]
        sing, plu = _PAPEL_SINGULAR_PLURAL.get(papel_key, (papel_key.upper(), papel_key.upper()))
        label = plu if len(pessoas) > 1 else sing
        _add_linha_assinatura(doc, label, nomes)

    # Fiador(es) se existir
    if "fiador" in papeis_dict:
        _add_paragrafo(doc, "FIADOR(ES):", negrito=True, espaco_antes=12)
        for p in papeis_dict["fiador"]:
            _add_linha_assinatura(doc, "FIADOR", [getattr(p, "nome", "")])

    # Testemunhas
    testemunhas = list(contrato.testemunhas)
    if testemunhas:
        _add_paragrafo(doc, "TESTEMUNHAS:", negrito=True, espaco_antes=16)
        for t in testemunhas:
            nome_t = getattr(t, "nome", "")
            rg_t = getattr(t, "rg", "") or ""
            cpf_t = getattr(t, "cpf", "") or ""
            p_assin = doc.add_paragraph()
            p_assin.paragraph_format.space_after = Pt(2)
            r = p_assin.add_run("_" * 40)
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)

            p_info = doc.add_paragraph()
            p_info.paragraph_format.space_after = Pt(10)
            info_parts = [f"Nome: {nome_t}"]
            if rg_t:
                info_parts.append(f"RG: {rg_t}")
            if cpf_t:
                info_parts.append(f"CPF: {formatar_cpf(cpf_t)}")
            r2 = p_info.add_run("   ".join(info_parts))
            r2.font.name = "Times New Roman"
            r2.font.size = Pt(11)

    # ── 6. Vistoria (Anexo I) ─────────────────────────────────────────────
    _adicionar_vistoria(doc, dados_objeto)

    doc.save(str(caminho_destino))
    return caminho_destino
