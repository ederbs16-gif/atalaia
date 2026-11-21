"""Testes do sistema de temas visuais."""
from __future__ import annotations

from unittest.mock import patch

import pytest


_CHAVES_ESPERADAS = {
    "id", "fundo_principal", "fundo_secundario", "fundo_widget", "fundo_input",
    "fundo_hover", "destaque", "destaque_hover", "texto_principal", "texto_secundario",
    "texto_desabilitado", "borda", "borda_foco", "cabecalho_tabela", "linha_alternada",
    "selecao", "sucesso", "erro", "aviso", "sidebar_fundo", "sidebar_texto", "sidebar_ativo",
}


def test_get_tema_padrao():
    from atalaia.utils.temas import get_tema
    t = get_tema("Escuro Padrão")
    assert isinstance(t, dict)
    assert _CHAVES_ESPERADAS.issubset(t.keys())


def test_get_tema_todos_existentes():
    from atalaia.utils.temas import TEMAS, get_tema
    for nome in TEMAS:
        t = get_tema(nome)
        assert _CHAVES_ESPERADAS.issubset(t.keys()), f"Tema '{nome}' faltando chaves"


def test_get_tema_fallback_inexistente():
    from atalaia.utils.temas import get_tema, TEMAS, TEMA_PADRAO
    t = get_tema("tema_que_nao_existe")
    assert t is TEMAS[TEMA_PADRAO]


def test_gerar_stylesheet_nao_vazio():
    from atalaia.utils.temas import get_tema, gerar_stylesheet
    css = gerar_stylesheet(get_tema("Escuro Padrão"))
    assert isinstance(css, str)
    assert len(css) > 100
    assert "background-color" in css


def test_gerar_stylesheet_todos_temas():
    from atalaia.utils.temas import TEMAS, get_tema, gerar_stylesheet
    for nome in TEMAS:
        css = gerar_stylesheet(get_tema(nome))
        assert "background-color" in css, f"Stylesheet vazio para tema '{nome}'"


def test_get_tema_atual_retorna_string():
    from atalaia.config_local import get_tema_atual
    resultado = get_tema_atual()
    assert isinstance(resultado, str)
    assert len(resultado) > 0


def test_set_tema_persiste(tmp_path):
    from atalaia.config_local import ConfigLocal
    import configparser

    cfg_path = tmp_path / "config.ini"
    instancia = ConfigLocal(path=cfg_path)

    with patch.object(ConfigLocal, "_instance", instancia):
        from atalaia.config_local import set_tema, get_tema_atual
        set_tema("Escuro Azul")
        assert get_tema_atual() == "Escuro Azul"


def test_smoke_seletor_tema(qtbot):
    """Aba Interface deve conter QComboBox com 4 temas."""
    from unittest.mock import MagicMock, patch

    patches = [
        patch("atalaia.modules.configuracoes.service.get_configs_empresa", return_value={}),
        patch("atalaia.modules.configuracoes.service.get_configs_pix", return_value={}),
        patch("atalaia.modules.configuracoes.service.get_configs_sistema", return_value={}),
        patch("atalaia.modules.configuracoes.backup_service.verificar_senha_programador", return_value=False),
        patch("atalaia.modules.configuracoes.ui.tela_configuracoes.NetworkScanner", MagicMock()),
    ]
    for p in patches:
        p.start()

    try:
        from atalaia.modules.configuracoes.ui.tela_configuracoes import TelaConfiguracoes
        from atalaia.utils.temas import TEMAS
        w = TelaConfiguracoes()
        qtbot.addWidget(w)
        assert w.iface_tema.count() == len(TEMAS)
    finally:
        for p in patches:
            p.stop()
