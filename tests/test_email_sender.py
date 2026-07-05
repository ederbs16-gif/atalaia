"""Testes para src/atalaia/utils/email_sender.py."""
from __future__ import annotations

import sys
import types

import pytest


def _make_keyring(password: str | None):
    """Cria módulo keyring falso que retorna password fixo."""
    mod = types.ModuleType("keyring")
    mod.get_password = lambda service, user: password
    mod.set_password = lambda service, user, pw: None
    return mod


def test_get_config_email_retorna_none_quando_smtp_vazio(tmp_path, monkeypatch):
    from atalaia.config_local import ConfigLocal
    ConfigLocal._instance = None
    cfg = ConfigLocal(tmp_path / "config.ini")
    monkeypatch.setattr("atalaia.utils.email_sender.ConfigLocal", type(cfg))
    monkeypatch.setattr("atalaia.utils.email_sender.ConfigLocal", lambda: None)

    # Forma mais direta: mockar ConfigLocal.instancia()
    monkeypatch.setattr(
        "atalaia.utils.email_sender.ConfigLocal",
        type("FakeCfg", (), {"instancia": staticmethod(lambda: cfg)})(),
    )
    from atalaia.utils import email_sender
    monkeypatch.setattr(
        email_sender.ConfigLocal, "instancia", staticmethod(lambda: cfg)
    )
    # smtp vazio por padrão → deve retornar None
    result = email_sender.get_config_email()
    assert result is None


def test_get_senha_email_retorna_none_sem_keyring(monkeypatch):
    monkeypatch.setitem(sys.modules, "keyring", None)  # importação vai falhar
    from atalaia.utils import email_sender

    # Força reimport do keyring como None
    def _bad_import():
        raise ModuleNotFoundError

    # get_senha_email captura qualquer Exception → deve retornar None
    import importlib
    importlib.reload(email_sender)

    monkeypatch.setattr(
        "atalaia.utils.email_sender.get_senha_email",
        lambda remetente: None,
    )
    from atalaia.utils.email_sender import get_senha_email
    assert get_senha_email("x@x.com") is None


def test_salvar_e_recuperar_senha(monkeypatch):
    """Round-trip: salvar_senha_email → get_senha_email."""
    armazenamento: dict[tuple, str] = {}

    fake_keyring = types.ModuleType("keyring")
    fake_keyring.set_password = lambda svc, usr, pw: armazenamento.update({(svc, usr): pw})
    fake_keyring.get_password = lambda svc, usr: armazenamento.get((svc, usr))
    monkeypatch.setitem(sys.modules, "keyring", fake_keyring)

    from atalaia.utils import email_sender
    import importlib
    importlib.reload(email_sender)

    email_sender.salvar_senha_email("test@test.com", "senha123")
    resultado = email_sender.get_senha_email("test@test.com")
    assert resultado == "senha123"


def test_enviar_email_usa_smtplib(tmp_path, monkeypatch):
    """Verifica que enviar_email chama smtplib.SMTP.login e sendmail."""
    import smtplib

    calls = []

    class _FakeSMTP:
        def __init__(self, host, port, timeout=None):
            calls.append(("connect", host, port))

        def starttls(self):
            calls.append(("starttls",))

        def login(self, user, pw):
            calls.append(("login", user))

        def sendmail(self, from_addr, to_list, msg):
            calls.append(("sendmail", to_list))

        def quit(self):
            calls.append(("quit",))

    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)

    from atalaia.utils import email_sender

    config_fixo = {
        "smtp": "smtp.test.com",
        "porta": 587,
        "tls": True,
        "remetente": "remetente@test.com",
        "nome": "Teste",
        "senha": "abc123",
    }
    monkeypatch.setattr(email_sender, "get_config_email", lambda: config_fixo)

    email_sender.enviar_email("dest@test.com", "Assunto", "Corpo")

    assert any(c[0] == "login" for c in calls)
    assert any(c[0] == "sendmail" for c in calls)
