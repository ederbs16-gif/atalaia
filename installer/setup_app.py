"""
Utilitário de configuração pós-instalação do Atalaia.
Chamado pelo instalador Inno Setup com os parâmetros coletados no wizard.

O Inno Setup chama com cwd={app}, portanto Path.cwd() aponta para a pasta
raiz da instalação — onde ficam atalaia.exe, alembic.ini e alembic/.

Uso:
    atalaia_setup.exe --modo servidor --db-host localhost --db-user atalaia_app
                      --db-pass SENHA --db-name atalaia [--xlsm CAMINHO.xlsm]

    atalaia_setup.exe --modo cliente --db-host 192.168.1.10 --db-user atalaia_app
                      --db-pass SENHA --db-name atalaia
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# ── Localiza o diretório de instalação ───────────────────────────────────────
# Inno Setup chama: Exec(exe, args, '{app}', ...) — cwd = {app}
# Durante desenvolvimento: usa a raiz do projeto
if getattr(sys, "frozen", False):
    INSTALL_DIR = Path.cwd()          # cwd definido pelo Inno Setup como {app}
else:
    INSTALL_DIR = Path(__file__).resolve().parent.parent

ENV_PATH    = INSTALL_DIR / ".env"
ALEMBIC_INI = INSTALL_DIR / "alembic.ini"
SRC_DIR     = INSTALL_DIR / "src"


def _configurar_env_path():
    """Adiciona src/ ao sys.path para imports dos módulos do Atalaia."""
    src = str(SRC_DIR)
    if src not in sys.path:
        sys.path.insert(0, src)
    # Garante que as variáveis de ambiente do .env sejam carregadas
    if ENV_PATH.exists():
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=str(ENV_PATH), override=True)


def escrever_env(host: str, port: str, user: str, password: str, name: str):
    conteudo = (
        f"DB_HOST={host}\n"
        f"DB_PORT={port}\n"
        f"DB_USER={user}\n"
        f"DB_PASSWORD={password}\n"
        f"DB_NAME={name}\n"
    )
    ENV_PATH.write_text(conteudo, encoding="utf-8")
    print(f"[OK] .env gravado em {ENV_PATH}")


def rodar_migrations(db_host: str, db_port: str, db_user: str,
                     db_pass: str, db_name: str):
    """
    Cria todas as tabelas e registra a versão no alembic_version.

    Em ambiente frozen usa create_all + stamp manual com engine próprio
    (driver pure Python, sem depender de atalaia.config nem do C extension).
    Em desenvolvimento usa alembic upgrade head normalmente.
    """
    _configurar_env_path()

    try:
        if getattr(sys, "frozen", False):
            _criar_tabelas_frozen(db_host, db_port, db_user, db_pass, db_name)
        else:
            _alembic_upgrade()
        print("[OK] Banco de dados criado e atualizado")
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"[ERRO] Falha nas migrations: {exc}")
        sys.exit(1)


def _alembic_upgrade():
    """Alembic upgrade head — usado apenas em desenvolvimento."""
    from alembic.config import Config
    from alembic import command as alembic_cmd

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(INSTALL_DIR / "alembic"))
    cfg.set_main_option("prepend_sys_path", str(SRC_DIR))
    alembic_cmd.upgrade(cfg, "head")


def _criar_tabelas_frozen(db_host: str, db_port: str, db_user: str,
                          db_pass: str, db_name: str):
    """
    Frozen: cria todas as tabelas via SQLAlchemy (driver pure Python) e stampa HEAD.
    - Usa use_pure=True para evitar problemas do C extension no ambiente frozen.
    - Cria engine próprio sem passar por atalaia.config/session.
    """
    from sqlalchemy import create_engine, text
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    # Driver pure Python — mais confiável em ambiente frozen
    url = (
        f"mysql+mysqlconnector://{db_user}:{db_pass}"
        f"@{db_host}:{db_port}/{db_name}"
        "?use_pure=true&charset=utf8mb4"
    )
    engine = create_engine(url, pool_pre_ping=True)

    # Importa todos os models para registrar na Base
    import atalaia.db.models  # noqa
    from atalaia.db.base import Base

    # 1. Criar todas as tabelas
    Base.metadata.create_all(engine)
    print("    Tabelas criadas com sucesso")

    # 2. Descobrir HEAD revision sem rodar env.py
    cfg = Config()
    cfg.set_main_option("script_location", str(INSTALL_DIR / "alembic"))
    scripts = ScriptDirectory.from_config(cfg)
    head_rev = scripts.get_current_head()

    # 3. Registrar versão na tabela alembic_version
    with engine.connect() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS alembic_version "
            "(version_num VARCHAR(32) NOT NULL, "
            " CONSTRAINT pk_alembic_version PRIMARY KEY (version_num))"
        ))
        existing = conn.execute(
            text("SELECT version_num FROM alembic_version")
        ).fetchone()
        if not existing:
            conn.execute(
                text("INSERT INTO alembic_version VALUES (:rev)"),
                {"rev": head_rev}
            )
        conn.commit()
    print(f"    Alembic version: {head_rev}")


def importar_planilha(xlsm_path: str):
    """Importa dados da planilha XLSM in-process."""
    _configurar_env_path()

    # Importa a função diretamente do módulo bundled
    tools_dir = str(INSTALL_DIR / "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)

    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "migrar_planilha",
            str(INSTALL_DIR / "tools" / "migrar_planilha.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.migrar(xlsm_path)
        print("[OK] Dados da planilha importados com sucesso")
    except Exception as exc:
        print(f"[AVISO] Importação da planilha concluiu com erro: {exc}")


def main():
    parser = argparse.ArgumentParser(description="Configuração pós-instalação Atalaia")
    parser.add_argument("--modo", choices=["servidor", "cliente"], required=True)
    parser.add_argument("--db-host", default="localhost")
    parser.add_argument("--db-port", default="3306")
    parser.add_argument("--db-user", required=True)
    parser.add_argument("--db-pass", required=True)
    parser.add_argument("--db-name", default="atalaia")
    parser.add_argument("--xlsm", default="")

    args = parser.parse_args()

    print(f"=== Configuração Atalaia — modo: {args.modo} ===")
    print(f"    Diretório: {INSTALL_DIR}")

    # 1. Gravar .env
    escrever_env(args.db_host, args.db_port, args.db_user, args.db_pass, args.db_name)

    # 2. Se servidor: aplicar migrations e importar planilha
    if args.modo == "servidor":
        rodar_migrations(args.db_host, args.db_port, args.db_user, args.db_pass, args.db_name)

        if args.xlsm and Path(args.xlsm).exists():
            print(f"Importando planilha: {args.xlsm}")
            importar_planilha(args.xlsm)
        elif args.xlsm:
            print(f"[AVISO] Planilha não encontrada: {args.xlsm}")

    print("=== Configuração concluída ===")


if __name__ == "__main__":
    main()
