"""
Utilitário de configuração pós-instalação do Atalaia.
Chamado pelo instalador Inno Setup com os parâmetros coletados no wizard.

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

# ── localiza o diretório de instalação ───────────────────────────────────────
# No executável PyInstaller: sys.executable aponta para atalaia_setup.exe
# Durante desenvolvimento: usa o diretório do script
if getattr(sys, "frozen", False):
    INSTALL_DIR = Path(sys.executable).parent
else:
    INSTALL_DIR = Path(__file__).parent.parent  # raiz do projeto

ENV_PATH = INSTALL_DIR / ".env"
ALEMBIC_INI = INSTALL_DIR / "alembic.ini"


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


def rodar_migrations():
    """Aplica todas as migrations Alembic via subprocess."""
    import subprocess

    exe = sys.executable
    cmd = [exe, "-m", "alembic", "-c", str(ALEMBIC_INI), "upgrade", "head"]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(INSTALL_DIR / "src")

    result = subprocess.run(cmd, cwd=str(INSTALL_DIR), env=env,
                            capture_output=True, text=True)
    if result.returncode != 0:
        print("[ERRO] Falha nas migrations:")
        print(result.stderr)
        sys.exit(1)
    print("[OK] Banco de dados criado e atualizado")


def importar_planilha(xlsm_path: str):
    """Importa dados da planilha XLSM para o banco."""
    import subprocess

    exe = sys.executable
    script = str(INSTALL_DIR / "tools" / "migrar_planilha.py")
    cmd = [exe, script, xlsm_path]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(INSTALL_DIR / "src")

    result = subprocess.run(cmd, cwd=str(INSTALL_DIR), env=env,
                            capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0:
        print("[AVISO] Importação da planilha concluiu com erros:")
        print(result.stderr)
    else:
        print("[OK] Dados da planilha importados com sucesso")


def main():
    parser = argparse.ArgumentParser(description="Configuração pós-instalação Atalaia")
    parser.add_argument("--modo", choices=["servidor", "cliente"], required=True)
    parser.add_argument("--db-host", default="localhost")
    parser.add_argument("--db-port", default="3306")
    parser.add_argument("--db-user", required=True)
    parser.add_argument("--db-pass", required=True)
    parser.add_argument("--db-name", default="atalaia")
    parser.add_argument("--xlsm", default="", help="Caminho para planilha XLSM (opcional, servidor)")

    args = parser.parse_args()

    print(f"=== Configuração Atalaia — modo: {args.modo} ===")

    # 1. Gravar .env
    escrever_env(args.db_host, args.db_port, args.db_user, args.db_pass, args.db_name)

    # 2. Se servidor: aplicar migrations
    if args.modo == "servidor":
        # Aguarda o MySQL estar pronto (já garantido pelo script PS antes de chamar este exe)
        rodar_migrations()

        # 3. Importar planilha se fornecida
        if args.xlsm and Path(args.xlsm).exists():
            print(f"Importando planilha: {args.xlsm}")
            importar_planilha(args.xlsm)

    print("=== Configuração concluída ===")


if __name__ == "__main__":
    main()
