from __future__ import annotations

from pathlib import Path

# Estrutura canônica de subdiretórios sob a pasta raiz de documentos.
# Listas vazias indicam diretórios folha; dicts indicam diretórios intermediários.
ESTRUTURA_DOCS: dict = {
    "curriculos": [],
    "recibos": [],
    "contratos": {
        "locacao": [],
        "compra_venda": {
            "casa_apt": [],
            "terreno": [],
            "comodato": [],
            "veiculos": [],
        },
        "servicos": [],
    },
    "declaracoes": [],
    "procuracao": [],
}

# Mapeamento tipo_documento → subdiretório relativo
_TIPO_PARA_SUBDIR: dict[str, str] = {
    "curriculo":          "curriculos",
    "recibo":             "recibos",
    "contrato_locacao":   "contratos/locacao",
    "contrato_casa_apt":  "contratos/compra_venda/casa_apt",
    "contrato_terreno":   "contratos/compra_venda/terreno",
    "contrato_comodato":  "contratos/compra_venda/comodato",
    "contrato_veiculo":   "contratos/compra_venda/veiculos",
    "contrato_servico":   "contratos/servicos",
    "declaracao":         "declaracoes",
    "procuracao":         "procuracao",
}


def _listar_caminhos(estrutura: dict, prefixo: str = "") -> list[str]:
    """Retorna lista plana com todos os caminhos relativos da estrutura."""
    caminhos: list[str] = []
    for nome, sub in estrutura.items():
        caminho = f"{prefixo}/{nome}" if prefixo else nome
        caminhos.append(caminho)
        if isinstance(sub, dict):
            caminhos.extend(_listar_caminhos(sub, caminho))
    return caminhos


def criar_estrutura(pasta_raiz: str | Path) -> tuple[bool, list[str]]:
    """
    Cria recursivamente todos os subdiretórios esperados sob pasta_raiz.

    Retorna (True, []) em caso de sucesso total.
    Retorna (False, [lista de erros]) se algum diretório não pôde ser criado.
    Idempotente: exist_ok=True garante que chamar duas vezes não gera erro.
    """
    raiz = Path(pasta_raiz)
    erros: list[str] = []
    for caminho_rel in _listar_caminhos(ESTRUTURA_DOCS):
        alvo = raiz / caminho_rel
        try:
            alvo.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            erros.append(f"{caminho_rel}: {exc}")
    return (len(erros) == 0, erros)


def verificar_estrutura(pasta_raiz: str | Path) -> dict[str, bool]:
    """
    Retorna dict {caminho_relativo: existe} para cada diretório esperado.
    Permite diagnóstico antes de criar ou após criação parcial.
    """
    raiz = Path(pasta_raiz)
    return {
        caminho: (raiz / caminho).is_dir()
        for caminho in _listar_caminhos(ESTRUTURA_DOCS)
    }


def pasta_para_tipo(tipo_documento: str) -> str:
    """
    Mapeia tipo_documento para o subdiretório relativo correto.
    Lança ValueError para tipos desconhecidos.
    """
    try:
        return _TIPO_PARA_SUBDIR[tipo_documento]
    except KeyError:
        raise ValueError(
            f"Tipo de documento desconhecido: '{tipo_documento}'. "
            f"Válidos: {list(_TIPO_PARA_SUBDIR)}"
        )
