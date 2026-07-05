"""
Remove cláusulas inseridas pelos testes automatizados.
Critério: título contém 'Teste', 'teste', 'UI 2026' ou 'JSON Válido'.
Executar uma única vez após identificar contaminação do banco.
"""
from __future__ import annotations

from sqlalchemy import delete, or_

import atalaia.db.models  # noqa: F401
from atalaia.db.session import get_session
from atalaia.modules.contratos.models import Clausula


def limpar() -> int:
    with get_session() as session:
        result = session.execute(
            delete(Clausula).where(
                or_(
                    Clausula.titulo.ilike("%Teste%"),
                    Clausula.titulo.ilike("%UI 2026%"),
                    Clausula.titulo.ilike("%JSON Válido%"),
                    Clausula.titulo.ilike("%JSON Valido%"),
                )
            )
        )
        removidos = result.rowcount
    print(f"Removidas {removidos} cláusula(s) de teste.")
    return removidos


if __name__ == "__main__":
    limpar()
