"""
Migração da planilha de controle de estoque para o banco de dados Atalaia.

Uso:
    $env:PYTHONPATH="src"
    .venv/Scripts/python.exe tools/migrar_planilha.py "caminho/para/planilha.xlsm"

O script é idempotente: pode ser executado mais de uma vez.
- Fornecedores: pula se já existe um com o mesmo nome.
- Produtos: pula se já existe um com o mesmo código de barras.
  Produtos sem código de barras são inseridos mesmo em re-execuções (sem chave única).
- Estoque: aplica o saldo atual SOMENTE em produtos recém-criados nesta execução.

Mapeamento de campos:
    Planilha PRODUTOS          → Atalaia produtos
    ─────────────────────────────────────────────
    Código do Produto          → codigo_barras (str, nullable)
    Item                       → nome
    Medida (unidade/undade/…)  → unidade_medida (normalizado para "UN")
    Estoque Mínimo             → estoque_minimo
    Custo Unitário             → preco_custo + custo_medio
    Preço Unitário             → preco_venda
    categoria padrão criada    → "Importado" (única categoria criada pelo script)

    Planilha Estoque           → campo estoque_atual
    ─────────────────────────────────────────────
    Saldo                      → estoque_atual (somente se > 0; negativo vira 0)

    Planilha Fornecedores      → Atalaia fornecedores
    ─────────────────────────────────────────────
    Empresa                    → nome
    Telefone                   → telefone
    E-mail                     → email
    (demais colunas ignoradas)
"""

from __future__ import annotations

import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import openpyxl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

# garante que src/ está no path quando executado diretamente
_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_root / "src"))

from atalaia.db.session import get_session
from atalaia.db.models.categoria import Categoria
from atalaia.db.models.fornecedor import Fornecedor
from atalaia.db.models.produto import Produto, TipoEnum

# ── Constantes ────────────────────────────────────────────────────────────────

CATEGORIA_PADRAO = "Importado"

MEDIDA_PARA_UN: dict[str, str] = {
    "unidade": "UN",
    "undade":  "UN",
    "medida":  "UN",  # cabeçalho — ignorado na leitura
    "un":      "UN",
    "kg":      "KG",
    "g":       "G",
    "l":       "L",
    "ml":      "ML",
    "m":       "M",
    "cx":      "CX",
    "pc":      "PC",
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _dec(v) -> Decimal | None:
    if v is None:
        return None
    try:
        return Decimal(str(v)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def _int_pos(v) -> int:
    """Converte para int, retorna 0 se None, negativo ou inválido."""
    if v is None:
        return 0
    try:
        i = int(v)
        return max(i, 0)
    except (ValueError, TypeError):
        return 0


def _normaliza_medida(v) -> str:
    if not v:
        return "UN"
    return MEDIDA_PARA_UN.get(str(v).strip().lower(), "UN")


def _str_codigo(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    # remove ".0" de floats (ex: 7899085122546.0)
    if s.endswith(".0"):
        s = s[:-2]
    # normaliza para uppercase — MySQL com collation ci trata '120w' == '120W'
    return s.upper() if s else None


# ── Leitura da planilha ───────────────────────────────────────────────────────

def carregar_planilha(caminho: str):
    wb = openpyxl.load_workbook(caminho, keep_vba=True, data_only=True)

    # Produtos (aba PRODUTOS, dados a partir da linha 4 — linha 2 é cabeçalho, linha 3 repetição)
    ws_prod = wb["PRODUTOS"]
    produtos_xls: list[dict] = []
    for row in ws_prod.iter_rows(min_row=4, values_only=True):
        codigo, nome, medida, est_min, custo, preco = row[1], row[2], row[3], row[4], row[5], row[6]
        nome_limpo = str(nome).strip() if nome else ""
        if not nome_limpo:
            continue
        produtos_xls.append({
            "codigo_barras": _str_codigo(codigo),
            "nome": nome_limpo,
            "unidade_medida": _normaliza_medida(medida),
            "estoque_minimo": _int_pos(est_min),
            "preco_custo": _dec(custo),
            "preco_venda": _dec(preco) or Decimal("0.01"),
        })

    # Estoque (aba Estoque, dados a partir da linha 3)
    ws_est = wb["Estoque"]
    saldo_por_codigo: dict[str, int] = {}
    for row in ws_est.iter_rows(min_row=3, values_only=True):
        cod, saldo = row[1], row[5]
        c = _str_codigo(cod)
        if c:
            saldo_por_codigo[c] = _int_pos(saldo)

    # Fornecedores (aba Fornecedores, dados a partir da linha 3)
    ws_forn = wb["Fornecedores"]
    fornecedores_xls: list[dict] = []
    for row in ws_forn.iter_rows(min_row=3, values_only=True):
        nome_col = row[1]
        telefone_col = row[2]
        email_col = row[3]
        nome_f = str(nome_col).strip() if nome_col else ""
        # ignora cabeçalho repetido e vazios
        if not nome_f or nome_f.lower() in ("empresa", "nome"):
            continue
        fornecedores_xls.append({
            "nome": nome_f,
            "telefone": str(telefone_col).strip() if telefone_col else None,
            "email": str(email_col).strip() if email_col else None,
        })

    return produtos_xls, saldo_por_codigo, fornecedores_xls


# ── Migração ──────────────────────────────────────────────────────────────────

def migrar(caminho: str):
    print(f"Lendo planilha: {caminho}")
    produtos_xls, saldo_por_codigo, fornecedores_xls = carregar_planilha(caminho)
    print(f"  → {len(produtos_xls)} produtos | {len(fornecedores_xls)} fornecedores")

    # ── 1. Garantir categoria padrão ─────────────────────────────────────────
    with get_session() as session:
        cat = session.execute(
            select(Categoria).where(Categoria.nome == CATEGORIA_PADRAO)
        ).scalar_one_or_none()
        if cat is None:
            cat = Categoria(nome=CATEGORIA_PADRAO)
            session.add(cat)
            session.flush()
            print(f"  Categoria criada: '{CATEGORIA_PADRAO}'")
        else:
            print(f"  Categoria já existe: '{CATEGORIA_PADRAO}' (id={cat.id})")
        categoria_id = cat.id

    # ── 2. Fornecedores ──────────────────────────────────────────────────────
    inseridos_forn = 0
    pulados_forn = 0
    with get_session() as session:
        nomes_existentes: set[str] = set(
            session.execute(select(Fornecedor.nome)).scalars().all()
        )
        for f in fornecedores_xls:
            if f["nome"] in nomes_existentes:
                pulados_forn += 1
                continue
            forn = Fornecedor(
                nome=f["nome"],
                telefone=f["telefone"],
                email=f["email"],
                ativo=True,
            )
            session.add(forn)
            nomes_existentes.add(f["nome"])
            inseridos_forn += 1
    print(f"  Fornecedores: {inseridos_forn} inseridos, {pulados_forn} já existiam")

    # ── 3. Produtos ──────────────────────────────────────────────────────────
    inseridos_prod = 0
    pulados_prod = 0

    with get_session() as session:
        # codigos de barras já cadastrados (ignora None)
        codigos_existentes: set[str] = set(
            session.execute(
                select(Produto.codigo_barras).where(Produto.codigo_barras != None)  # noqa: E711
            ).scalars().all()
        )

    for p in produtos_xls:
        cb = p["codigo_barras"]

        # pula se código de barras já existe no banco
        if cb and cb in codigos_existentes:
            pulados_prod += 1
            continue

        # estoque atual: busca pelo código de barras no saldo
        estoque_inicial = saldo_por_codigo.get(cb, 0) if cb else 0

        try:
            with get_session() as session:
                produto = Produto(
                    nome=p["nome"],
                    tipo=TipoEnum.produto,
                    categoria_id=categoria_id,
                    codigo_barras=cb,
                    unidade_medida=p["unidade_medida"],
                    estoque_minimo=p["estoque_minimo"],
                    estoque_atual=estoque_inicial,
                    controla_estoque=True,
                    preco_custo=p["preco_custo"],
                    custo_medio=p["preco_custo"],
                    preco_venda=p["preco_venda"],
                    permite_desconto=False,
                    desconto_maximo_percentual=Decimal("0"),
                    ativo=True,
                )
                session.add(produto)
        except IntegrityError:
            # código de barras duplicado no banco (ex: colisão case-insensitive)
            if cb:
                codigos_existentes.add(cb)
            pulados_prod += 1
            continue

        if cb:
            codigos_existentes.add(cb)
        inseridos_prod += 1

        if inseridos_prod % 100 == 0:
            print(f"    ... {inseridos_prod} produtos inseridos")

    print(f"  Produtos: {inseridos_prod} inseridos, {pulados_prod} já existiam")
    print("Migração concluída.")


# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python tools/migrar_planilha.py <caminho_para_planilha.xlsm>")
        sys.exit(1)
    migrar(sys.argv[1])
