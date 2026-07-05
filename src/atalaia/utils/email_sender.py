from __future__ import annotations

import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from atalaia.config_local import ConfigLocal

_SECAO = "email"


def get_config_email() -> dict | None:
    """
    Retorna dict com smtp, porta, tls, remetente, nome, senha.
    Retorna None se smtp ou remetente estiverem vazios, ou se a senha não estiver no keyring.
    """
    cfg = ConfigLocal.instancia()
    smtp = cfg.get(_SECAO, "smtp", "").strip()
    porta = cfg.get(_SECAO, "porta", "587").strip()
    remetente = cfg.get(_SECAO, "remetente", "").strip()
    nome = cfg.get(_SECAO, "nome", "").strip()
    tls = cfg.get(_SECAO, "tls", "true").strip().lower() == "true"

    if not smtp or not remetente:
        return None

    senha = get_senha_email(remetente)
    if not senha:
        return None

    return {
        "smtp":      smtp,
        "porta":     int(porta) if porta.isdigit() else 587,
        "tls":       tls,
        "remetente": remetente,
        "nome":      nome,
        "senha":     senha,
    }


def salvar_config_email(
    smtp: str,
    porta: int,
    tls: bool,
    remetente: str,
    nome: str,
) -> None:
    """Salva configurações de e-mail no config.ini (exceto senha)."""
    cfg = ConfigLocal.instancia()
    cfg.set(_SECAO, "smtp",      smtp)
    cfg.set(_SECAO, "porta",     str(porta))
    cfg.set(_SECAO, "tls",       "true" if tls else "false")
    cfg.set(_SECAO, "remetente", remetente)
    cfg.set(_SECAO, "nome",      nome)
    cfg.save()


def salvar_senha_email(remetente: str, senha: str) -> None:
    """Armazena a senha no Windows Credential Store via keyring."""
    import keyring
    keyring.set_password("atalaia", remetente, senha)


def get_senha_email(remetente: str) -> str | None:
    """Recupera a senha do keyring. Retorna None se não encontrada."""
    try:
        import keyring
        return keyring.get_password("atalaia", remetente)
    except Exception:
        return None


def enviar_email(
    destinatario: str,
    assunto: str,
    corpo: str,
    anexo_pdf: Path | None = None,
) -> None:
    """
    Envia e-mail via smtplib usando as configurações salvas.
    Lança RuntimeError em caso de falha de autenticação ou envio.
    """
    config = get_config_email()
    if config is None:
        raise RuntimeError("Configurações de e-mail não encontradas ou incompletas.")

    msg = MIMEMultipart()
    remetente = config["remetente"]
    nome = config.get("nome", "")
    msg["From"] = f"{nome} <{remetente}>" if nome else remetente
    msg["To"] = destinatario
    msg["Subject"] = assunto
    msg.attach(MIMEText(corpo, "plain", "utf-8"))

    if anexo_pdf is not None:
        with open(anexo_pdf, "rb") as f:
            parte = MIMEBase("application", "octet-stream")
            parte.set_payload(f.read())
        encoders.encode_base64(parte)
        parte.add_header(
            "Content-Disposition",
            f"attachment; filename={Path(anexo_pdf).name}",
        )
        msg.attach(parte)

    try:
        if config["tls"]:
            conn = smtplib.SMTP(config["smtp"], config["porta"], timeout=15)
            conn.starttls()
        else:
            conn = smtplib.SMTP_SSL(config["smtp"], config["porta"], timeout=15)
        conn.login(remetente, config["senha"])
        conn.sendmail(remetente, [destinatario], msg.as_string())
        conn.quit()
    except Exception as exc:
        raise RuntimeError(f"Falha ao enviar e-mail: {exc}") from exc
