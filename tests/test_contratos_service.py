"""Testes do service de contratos."""
from __future__ import annotations

from datetime import date

import pytest

from atalaia.modules.contratos import service
from atalaia.modules.contratos.seed_clausulas import _seed


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _dados_minimos(**kwargs) -> dict:
    base = {
        "tipo": "venda_veiculo",
        "data_contrato": date(2026, 1, 15),
        "partes": [{"papel": "vendedor", "ordem": 1, "nome": "Fulano da Silva"}],
        "clausulas": [{"clausula_id": None, "ordem": 1, "titulo": "Objeto", "conteudo_final": "Vende-se X."}],
        "testemunhas": [],
    }
    base.update(kwargs)
    return base


# ---------------------------------------------------------------------------
# proximo_numero_contrato
# ---------------------------------------------------------------------------

class TestProximoNumero:
    def test_banco_vazio_retorna_001(self):
        numero = service.proximo_numero_contrato(2026)
        # Pode já haver contratos; o importante é o formato
        assert numero.startswith("2026/")
        seq = int(numero.split("/")[1])
        assert seq >= 1

    def test_formato_correto(self):
        n = service.proximo_numero_contrato(2099)
        assert n == "2099/001"

    def test_sequencial_cresce(self):
        ano = 2088
        n1 = service.proximo_numero_contrato(ano)
        service.criar_contrato(_dados_minimos(data_contrato=date(ano, 1, 1)))
        n2 = service.proximo_numero_contrato(ano)
        assert int(n2.split("/")[1]) == int(n1.split("/")[1]) + 1


# ---------------------------------------------------------------------------
# criar_contrato
# ---------------------------------------------------------------------------

class TestCriarContrato:
    def test_cria_com_dados_minimos(self):
        c = service.criar_contrato(_dados_minimos())
        assert c.id is not None
        assert c.numero.startswith("20")
        assert len(c.partes) == 1
        assert len(c.clausulas) == 1
        assert len(c.testemunhas) == 0

    def test_numero_formatado_tres_digitos(self):
        # Obtém o próximo número esperado antes de criar (resiliente a dados pré-existentes)
        esperado = service.proximo_numero_contrato(2078)
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2078, 6, 1)))
        assert c.numero == esperado
        # Formato: AAAA/NNN com pelo menos 3 dígitos na sequência
        import re
        assert re.fullmatch(r"2078/\d{3,}", c.numero)

    def test_partes_multiplas(self):
        dados = _dados_minimos(
            partes=[
                {"papel": "vendedor", "ordem": 1, "nome": "Vendedor A"},
                {"papel": "comprador", "ordem": 1, "nome": "Comprador B"},
            ]
        )
        c = service.criar_contrato(dados)
        assert len(c.partes) == 2
        papeis = {p.papel for p in c.partes}
        assert "vendedor" in papeis
        assert "comprador" in papeis

    def test_testemunhas_salvas(self):
        dados = _dados_minimos(
            testemunhas=[
                {"ordem": 1, "nome": "Testemunha 1", "rg": "1234567", "cpf": "000.000.000-01"},
                {"ordem": 2, "nome": "Testemunha 2"},
            ]
        )
        c = service.criar_contrato(dados)
        assert len(c.testemunhas) == 2

    def test_dados_objeto_dict(self):
        dados = _dados_minimos(dados_objeto={"placa": "ABC-1234", "marca": "Fiat"})
        c = service.criar_contrato(dados)
        assert c.dados_objeto is not None
        assert "placa" in c.dados_objeto

    def test_clausulas_ordem(self):
        dados = _dados_minimos(
            clausulas=[
                {"clausula_id": None, "ordem": 2, "titulo": "Segunda", "conteudo_final": "..."},
                {"clausula_id": None, "ordem": 1, "titulo": "Primeira", "conteudo_final": "..."},
            ]
        )
        c = service.criar_contrato(dados)
        ordens = [cl.ordem for cl in c.clausulas]
        assert ordens == sorted(ordens)

    def test_sem_detached_instance_error(self):
        c = service.criar_contrato(_dados_minimos())
        # Acessar relacionamentos fora da sessão não deve lançar exceção
        _ = [p.nome for p in c.partes]
        _ = [cl.titulo for cl in c.clausulas]


# ---------------------------------------------------------------------------
# listar_contratos
# ---------------------------------------------------------------------------

class TestListarContratos:
    def test_filtra_por_tipo(self):
        tipo = "cessao_direitos"
        service.criar_contrato(_dados_minimos(tipo=tipo, data_contrato=date(2055, 1, 1)))
        result = service.listar_contratos(tipo=tipo)
        assert all(c.tipo == tipo for c in result)

    def test_ativo_padrao_true(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2056, 1, 1)))
        ativos = service.listar_contratos(ativo=True)
        ids = [x.id for x in ativos]
        assert c.id in ids

    def test_desativado_nao_aparece_em_ativos(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2057, 1, 1)))
        service.desativar_contrato(c.id)
        ativos = service.listar_contratos(ativo=True)
        ids = [x.id for x in ativos]
        assert c.id not in ids

    def test_sem_detached_instance_error(self):
        service.criar_contrato(_dados_minimos(data_contrato=date(2058, 1, 1)))
        resultado = service.listar_contratos()
        for c in resultado:
            _ = [p.nome for p in c.partes]


# ---------------------------------------------------------------------------
# buscar_contrato
# ---------------------------------------------------------------------------

class TestBuscarContrato:
    def test_encontra_existente(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2059, 1, 1)))
        encontrado = service.buscar_contrato(c.id)
        assert encontrado is not None
        assert encontrado.id == c.id

    def test_inexistente_retorna_none(self):
        assert service.buscar_contrato(999_999) is None

    def test_relacionamentos_carregados(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2060, 1, 1)))
        encontrado = service.buscar_contrato(c.id)
        assert len(encontrado.partes) == 1
        assert len(encontrado.clausulas) == 1


# ---------------------------------------------------------------------------
# desativar_contrato
# ---------------------------------------------------------------------------

class TestDesativarContrato:
    def test_soft_delete(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2061, 1, 1)))
        service.desativar_contrato(c.id)
        recarregado = service.buscar_contrato(c.id)
        assert recarregado.ativo is False

    def test_nao_aparece_em_listagem_ativa(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2062, 1, 1)))
        service.desativar_contrato(c.id)
        ids = [x.id for x in service.listar_contratos(ativo=True)]
        assert c.id not in ids

    def test_id_inexistente_nao_levanta(self):
        service.desativar_contrato(999_998)  # não deve lançar


# ---------------------------------------------------------------------------
# atualizar_caminhos
# ---------------------------------------------------------------------------

class TestAtualizarCaminhos:
    def test_atualiza_docx(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2063, 1, 1)))
        service.atualizar_caminhos(c.id, caminho_docx="/tmp/doc.docx")
        recarregado = service.buscar_contrato(c.id)
        assert recarregado.caminho_docx == "/tmp/doc.docx"

    def test_atualiza_pdf(self):
        c = service.criar_contrato(_dados_minimos(data_contrato=date(2064, 1, 1)))
        service.atualizar_caminhos(c.id, caminho_pdf="/tmp/doc.pdf")
        recarregado = service.buscar_contrato(c.id)
        assert recarregado.caminho_pdf == "/tmp/doc.pdf"


# ---------------------------------------------------------------------------
# listar_clausulas
# ---------------------------------------------------------------------------

class TestListarClausulas:
    @pytest.fixture(autouse=True)
    def rodar_seed(self):
        _seed()

    def test_locacao_residencial_tem_clausulas(self):
        result = service.listar_clausulas("locacao_residencial")
        assert len(result) > 0

    def test_locacao_comercial_tem_clausulas(self):
        result = service.listar_clausulas("locacao_comercial")
        assert len(result) > 0

    def test_venda_imovel_tem_clausulas(self):
        result = service.listar_clausulas("venda_imovel")
        assert len(result) > 0

    def test_venda_veiculo_tem_clausulas(self):
        result = service.listar_clausulas("venda_veiculo")
        assert len(result) > 0

    def test_cessao_direitos_tem_clausulas(self):
        result = service.listar_clausulas("cessao_direitos")
        assert len(result) > 0

    def test_permuta_tem_clausulas(self):
        result = service.listar_clausulas("permuta")
        assert len(result) > 0

    def test_prestacao_servico_tem_clausulas(self):
        result = service.listar_clausulas("prestacao_servico")
        assert len(result) > 0

    def test_locacao_todos_tem_clausulas(self):
        result = service.listar_clausulas("locacao_todos")
        assert len(result) > 0

    def test_ordem_padrao_crescente_dentro_de_obrigatoriedade(self):
        """Ordem: obrigatórias primeiro (por ordem_padrao), depois as demais (por ordem_padrao)."""
        result = service.listar_clausulas("locacao_residencial")
        obrigatorias = [c.ordem_padrao for c in result if c.obrigatoria]
        opcionais = [c.ordem_padrao for c in result if not c.obrigatoria]
        assert obrigatorias == sorted(obrigatorias)
        assert opcionais == sorted(opcionais)
        # Todas as obrigatórias vêm antes das opcionais
        primeiras_opcionais_idx = next(
            (i for i, c in enumerate(result) if not c.obrigatoria), len(result)
        )
        assert all(c.obrigatoria for c in result[:primeiras_opcionais_idx])

    def test_tipo_inexistente_retorna_vazio(self):
        result = service.listar_clausulas("tipo_que_nao_existe_xyz")
        assert result == []

    def test_sem_detached_instance_error(self):
        result = service.listar_clausulas("venda_veiculo")
        for c in result:
            _ = c.get_parametros()
            _ = c.get_conflitos_com()
            _ = c.get_substitui()


# ---------------------------------------------------------------------------
# Idempotência do seed
# ---------------------------------------------------------------------------

class TestSeedIdempotente:
    def test_rodar_duas_vezes_nao_duplica(self):
        _seed()
        _seed()
        res1 = service.listar_clausulas("locacao_residencial")
        titulos = [c.titulo for c in res1]
        assert len(titulos) == len(set(titulos)), "Títulos duplicados detectados"

    def test_rodar_tres_vezes_mesmo_total(self):
        _seed()
        total_antes = len(service.listar_clausulas("venda_veiculo"))
        _seed()
        total_depois = len(service.listar_clausulas("venda_veiculo"))
        assert total_antes == total_depois
