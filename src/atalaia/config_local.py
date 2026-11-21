from __future__ import annotations

import configparser
from pathlib import Path

from atalaia.paths import get_config_dir

_CONFIG_PATH = get_config_dir() / "config.ini"

_DEFAULTS: dict[str, dict[str, str]] = {
    "documentos": {
        "pasta_raiz": "",
    },
    "email": {
        "smtp":      "",
        "porta":     "587",
        "tls":       "true",
        "remetente": "",
        "nome":      "",
    },
    "interface": {
        "fonte_tamanho_geral": "11",
        "fonte_tamanho_pdv": "14",
        "fonte_tamanho_titulo": "16",
        "campo_altura_minima": "30",
        "tema": "Escuro Padrão",
    },
    "impressora": {
        "modo": "simulacao",           # simulacao | usb | serial | network | win32
        "vendor_id": "0x0000",         # USB: vendor ID hex (ex: 0x0416 Bematech)
        "product_id": "0x0000",        # USB: product ID hex
        "porta_com": "COM1",           # Serial: porta COM
        "baudrate": "9600",            # Serial: velocidade
        "host_rede": "192.168.1.100",  # Network: IP da impressora
        "porta_rede": "9100",          # Network: porta TCP
        "nome_win32": "",              # Win32: nome da impressora no Windows
        "largura_colunas": "48",       # 48 para 80mm, 32 para 58mm
        "cortar_papel": "true",        # Cortar papel ao final
        # legado (mantido para não quebrar config.ini já existente)
        "escpos_ativada": "false",
        "escpos_porta": "",
        "escpos_modelo": "",
    },
    "banco": {
        "host": "localhost",
        "porta": "3306",
        "usuario": "atalaia_app",
        "senha": "",
    },
    "backup": {
        "pasta_destino": "",
        "horario_automatico": "18:00",
        "backup_automatico": "true",
    },
    "sistema": {
        "mysqldump_path": "tools/mysqldump.exe",
    },
    "pdv": {
        "fonte_itens": "16",
    },
    "atualizacao": {
        "owner": "",
        "repo": "",
        "token": "",
        "verificar_ao_iniciar": "true",
        "ultimo_check": "",
    },
}


class ConfigLocal:
    _instance: "ConfigLocal | None" = None

    def __init__(self, path: Path | None = None):
        self._path = path or _CONFIG_PATH
        self._parser = configparser.ConfigParser()
        self._load()

    @classmethod
    def instancia(cls) -> "ConfigLocal":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load(self) -> None:
        if self._path.exists():
            self._parser.read(self._path, encoding="utf-8")
        for section, keys in _DEFAULTS.items():
            if not self._parser.has_section(section):
                self._parser.add_section(section)
            for key, val in keys.items():
                if not self._parser.has_option(section, key):
                    self._parser.set(section, key, val)
        self.save()

    def get(self, secao: str, chave: str, fallback: str = "") -> str:
        return self._parser.get(secao, chave, fallback=fallback)

    def set(self, secao: str, chave: str, valor: str) -> None:
        if not self._parser.has_section(secao):
            self._parser.add_section(secao)
        self._parser.set(secao, chave, valor)

    def save(self) -> None:
        with open(self._path, "w", encoding="utf-8") as f:
            self._parser.write(f)


# ── Funções de conveniência para pasta de documentos ─────────────────────────

def get_pasta_config() -> Path:
    """Retorna a pasta onde o config.ini está salvo (pasta local do sistema)."""
    return _CONFIG_PATH.parent


def get_pasta_docs() -> Path | None:
    """Retorna Path da pasta raiz de documentos ou None se não configurada."""
    valor = ConfigLocal.instancia().get("documentos", "pasta_raiz", "").strip()
    return Path(valor) if valor else None


def get_config_impressora() -> dict:
    """Retorna configurações da impressora da seção [impressora] do config.ini."""
    cfg = ConfigLocal.instancia()
    chaves = [
        "modo", "vendor_id", "product_id", "porta_com", "baudrate",
        "host_rede", "porta_rede", "nome_win32", "largura_colunas", "cortar_papel",
    ]
    return {k: cfg.get("impressora", k) for k in chaves}


def get_config_atualizacao() -> dict:
    """Retorna configurações de atualização da seção [atualizacao] do config.ini."""
    cfg = ConfigLocal.instancia()
    chaves = ["owner", "repo", "token", "verificar_ao_iniciar", "ultimo_check"]
    return {k: cfg.get("atualizacao", k) for k in chaves}


def get_tema_atual() -> str:
    """Retorna o nome do tema visual salvo em config.ini."""
    return ConfigLocal.instancia().get("interface", "tema", "Escuro Padrão")


def set_tema(nome: str) -> None:
    """Salva o nome do tema em config.ini e persiste."""
    c = ConfigLocal.instancia()
    c.set("interface", "tema", nome)
    c.save()


def set_pasta_docs(caminho: str | Path) -> None:
    """Salva o caminho no config.ini, seção [documentos], chave pasta_raiz."""
    cfg = ConfigLocal.instancia()
    cfg.set("documentos", "pasta_raiz", str(caminho))
    cfg.save()
