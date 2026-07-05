"""Service de autenticação e gestão de usuários."""
from __future__ import annotations

import bcrypt
from sqlalchemy import func, select

from atalaia.db.models.usuario import PerfilEnum, Usuario
from atalaia.db.session import get_session


def contar_usuarios() -> int:
    """Retorna quantos usuários existem na tabela."""
    with get_session() as session:
        return session.execute(select(func.count()).select_from(Usuario)).scalar_one()


def criar_usuario(
    login: str,
    senha: str,
    nome: str | None = None,
    perfil: PerfilEnum = PerfilEnum.admin,
) -> Usuario:
    """Cria usuário com senha hasheada via bcrypt."""
    senha_hash = bcrypt.hashpw(
        senha.encode("utf-8"), bcrypt.gensalt(rounds=12)
    ).decode("utf-8")
    with get_session() as session:
        u = Usuario(
            login=login,
            nome=nome or login,
            senha_hash=senha_hash,
            perfil=perfil,
            ativo=True,
        )
        session.add(u)
        session.flush()
        session.expunge(u)
        return u


def autenticar(login: str, senha: str) -> Usuario | None:
    """Verifica login e senha. Retorna Usuario se válido, None caso contrário."""
    with get_session() as session:
        u = session.execute(
            select(Usuario)
            .where(Usuario.login == login)
            .where(Usuario.ativo == True)  # noqa: E712
        ).scalar_one_or_none()
        if u is None:
            return None
        if not bcrypt.checkpw(senha.encode("utf-8"), u.senha_hash.encode("utf-8")):
            return None
        session.expunge(u)
        return u
