"""Consulta de CEP via ViaCEP (stdlib apenas)."""
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass


@dataclass
class DadosCEP:
    logradouro: str
    bairro: str
    cidade: str
    uf: str


def buscar_cep(cep: str) -> DadosCEP | None:
    """
    Consulta ViaCEP. Retorna DadosCEP ou None se não encontrado/erro.
    cep: qualquer formato — apenas dígitos são usados, deve ter 8.
    Timeout: 5 segundos.
    """
    cep_limpo = "".join(c for c in cep if c.isdigit())
    if len(cep_limpo) != 8:
        return None
    try:
        url = f"https://viacep.com.br/ws/{cep_limpo}/json/"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read())
        if data.get("erro"):
            return None
        return DadosCEP(
            logradouro=data.get("logradouro", ""),
            bairro=data.get("bairro", ""),
            cidade=data.get("localidade", ""),
            uf=data.get("uf", ""),
        )
    except Exception:
        return None
