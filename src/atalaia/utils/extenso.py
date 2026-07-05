"""Converte valores monetários para extenso em português brasileiro."""
from __future__ import annotations

_UNIDADES = [
    "", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove",
    "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis",
    "dezessete", "dezoito", "dezenove",
]

_DEZENAS = [
    "", "", "vinte", "trinta", "quarenta", "cinquenta",
    "sessenta", "setenta", "oitenta", "noventa",
]

_CENTENAS = [
    "", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos",
    "seiscentos", "setecentos", "oitocentos", "novecentos",
]


def _centenas_para_extenso(n: int) -> str:
    """Converte inteiro 1–999 para extenso."""
    if n == 0:
        return ""
    if n == 100:
        return "cem"
    partes = []
    c = n // 100
    resto = n % 100
    if c:
        partes.append(_CENTENAS[c])
    if resto < 20:
        if resto:
            partes.append(_UNIDADES[resto])
    else:
        d = resto // 10
        u = resto % 10
        partes.append(_DEZENAS[d])
        if u:
            partes.append(_UNIDADES[u])
    return " e ".join(partes)


def _inteiro_para_extenso(n: int) -> str:
    """Converte inteiro não-negativo para extenso."""
    if n == 0:
        return "zero"

    grupos = []
    # Divide em grupos de 3 da direita para a esquerda
    bilhoes = n // 1_000_000_000
    n %= 1_000_000_000
    milhoes = n // 1_000_000
    n %= 1_000_000
    milhares = n // 1_000
    unidades = n % 1_000

    partes = []

    if bilhoes:
        ext = _centenas_para_extenso(bilhoes)
        sufixo = "bilhão" if bilhoes == 1 else "bilhões"
        partes.append(f"{ext} {sufixo}")

    if milhoes:
        ext = _centenas_para_extenso(milhoes)
        sufixo = "milhão" if milhoes == 1 else "milhões"
        partes.append(f"{ext} {sufixo}")

    if milhares:
        if milhares == 1:
            partes.append("mil")
        else:
            ext = _centenas_para_extenso(milhares)
            partes.append(f"{ext} mil")

    if unidades:
        partes.append(_centenas_para_extenso(unidades))

    # Conecta com "e" quando o último grupo < 100 e há grupos anteriores
    if len(partes) > 1 and unidades and unidades < 100:
        return ", ".join(partes[:-1]) + " e " + partes[-1]
    return ", ".join(partes)


def valor_por_extenso(valor: float) -> str:
    """Converte valor monetário (float) para extenso em reais.

    Exemplos:
        1000      → "mil reais"
        23500.50  → "vinte e três mil quinhentos reais e cinquenta centavos"
        1.01      → "um real e um centavo"
        0.50      → "cinquenta centavos"
    """
    if valor < 0:
        return "menos " + valor_por_extenso(-valor)

    centavos_total = round(valor * 100)
    reais = centavos_total // 100
    centavos = centavos_total % 100

    partes = []

    if reais:
        ext = _inteiro_para_extenso(reais)
        sufixo = "real" if reais == 1 else "reais"
        partes.append(f"{ext} {sufixo}")

    if centavos:
        ext = _inteiro_para_extenso(centavos)
        sufixo = "centavo" if centavos == 1 else "centavos"
        partes.append(f"{ext} {sufixo}")

    if not partes:
        return "zero reais"

    return " e ".join(partes)


def numero_por_extenso(n: int) -> str:
    """Converte inteiro 0–99 para extenso em português. Suficiente para meses/prazo."""
    if n < 0:
        return f"menos {numero_por_extenso(-n)}"
    if n == 0:
        return "zero"
    if n < 20:
        return _UNIDADES[n]
    d, u = divmod(n, 10)
    return _DEZENAS[d] + (" e " + _UNIDADES[u] if u else "")
