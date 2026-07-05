"""Testes de autenticação e gestão de usuários."""
from __future__ import annotations

from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from atalaia.db.base import Base
import atalaia.db.models  # noqa: F401

from atalaia.modules.usuarios import service as usuario_service


# ── Infra SQLite ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    e = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(e)
    yield e
    Base.metadata.drop_all(e)
    e.dispose()


@pytest.fixture()
def SM(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(autouse=True)
def patch_session(SM, monkeypatch):
    @contextmanager
    def _session():
        s = SM()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    monkeypatch.setattr(usuario_service, "get_session", _session)
    yield
    with SM() as s:
        s.execute(text("DELETE FROM usuarios"))
        s.commit()


# ── Testes de service ──────────────────────────────────────────────────────────

def test_contar_usuarios_tabela_vazia():
    assert usuario_service.contar_usuarios() == 0


def test_criar_usuario_e_autenticar_com_credenciais_corretas():
    usuario_service.criar_usuario("admin", "senha123")
    u = usuario_service.autenticar("admin", "senha123")
    assert u is not None
    assert u.login == "admin"


def test_autenticar_senha_errada_retorna_none():
    usuario_service.criar_usuario("op1", "correta")
    assert usuario_service.autenticar("op1", "errada") is None


def test_autenticar_usuario_inexistente_retorna_none():
    assert usuario_service.autenticar("naoexiste", "qualquer") is None


def test_contar_usuarios_apos_criacao():
    usuario_service.criar_usuario("u1", "abc123")
    usuario_service.criar_usuario("u2", "abc123")
    assert usuario_service.contar_usuarios() == 2


# ── Smoke tests da UI ──────────────────────────────────────────────────────────

def test_smoke_dialogo_login(qtbot):
    from atalaia.ui.login import DialogoLogin
    dlg = DialogoLogin()
    qtbot.addWidget(dlg)
    assert dlg._btn_entrar.isEnabled()
    assert dlg._lbl_erro.isHidden()


def test_smoke_dialogo_cadastro_inicial(qtbot):
    from atalaia.ui.login import DialogoCadastroInicial
    dlg = DialogoCadastroInicial()
    qtbot.addWidget(dlg)
    assert dlg._btn_criar.isEnabled()
    # Botão fechar deve estar desabilitado (sem botão X)
    assert not (dlg.windowFlags() & 0x08000000)  # Qt.WindowCloseButtonHint
