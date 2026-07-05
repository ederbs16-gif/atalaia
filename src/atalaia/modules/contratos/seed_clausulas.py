"""Seed idempotente das cláusulas-padrão de cada tipo de contrato.

Execução:
    python -m atalaia.modules.contratos.seed_clausulas
"""
from __future__ import annotations

import json

from sqlalchemy import select

import atalaia.db.models  # noqa: F401 — garante registro de todos os models (incluindo Cliente)
from atalaia.db.session import get_session
from atalaia.modules.contratos.models import Clausula

# ---------------------------------------------------------------------------
# Definições de cláusulas
# cada item: (tipo_contrato, titulo, conteudo, obrigatoria, ordem_padrao,
#              parametros, conflitos_com, substitui, grupo_radio)
# ---------------------------------------------------------------------------

CLAUSULAS: list[dict] = []


def _c(
    tipo: str,
    titulo: str,
    conteudo: str,
    obrigatoria: bool = False,
    ordem: int = 0,
    parametros: list[dict] | None = None,
    conflitos_com: list[str] | None = None,
    substitui: list[str] | None = None,
    grupo_radio: str | None = None,
) -> dict:
    return {
        "tipo_contrato": tipo,
        "titulo": titulo,
        "conteudo": conteudo,
        "obrigatoria": obrigatoria,
        "ordem_padrao": ordem,
        "parametros": parametros,
        "conflitos_com": conflitos_com,
        "substitui": substitui,
        "grupo_radio": grupo_radio,
    }


# ============================================================
# locacao_todos — comuns a residencial e comercial
# ============================================================
CLAUSULAS += [
    _c(
        "locacao_todos",
        "Consumo de Energia e Água",
        "É de responsabilidade exclusiva do LOCATÁRIO o pagamento de serviços "
        "provenientes de consumo de Energia Elétrica, Água e outros que porventura o mesmo "
        "venha a adquirir, responsabilizando-se também pelo pedido e pagamento do consumo "
        "final, entregando-os ao LOCADOR com todas as taxas devidamente quitadas.",
        obrigatoria=True,
        ordem=10,
    ),
    _c(
        "locacao_todos",
        "Incêndio — Sem Responsabilidade do Locador",
        "O LOCADOR não terá responsabilidade em caso de incêndio, ainda que "
        "originado de curto-circuito, estragos ou defeitos nas instalações.",
        obrigatoria=True,
        ordem=20,
    ),
]

# ============================================================
# locacao_residencial
# ============================================================
CLAUSULAS += [
    _c(
        "locacao_residencial",
        "Objeto da Locação",
        "O LOCADOR cede ao LOCATÁRIO, a título de locação residencial, o imóvel situado "
        "em {endereco_imovel}, {complemento}, {bairro}, {cidade}/{uf}, CEP {cep}.",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "endereco_imovel", "label": "Endereço do imóvel", "tipo": "text", "default": ""},
            {"chave": "complemento", "label": "Complemento", "tipo": "text", "default": ""},
            {"chave": "bairro", "label": "Bairro", "tipo": "text", "default": ""},
            {"chave": "cidade", "label": "Cidade", "tipo": "text", "default": ""},
            {"chave": "uf", "label": "UF", "tipo": "text", "default": ""},
            {"chave": "cep", "label": "CEP", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "locacao_residencial",
        "Prazo da Locação",
        "A locação terá prazo de {prazo_meses} ({prazo_meses_extenso}) meses, "
        "com início em {data_inicio} e término em {data_termino}, renovando-se "
        "automaticamente por igual período, caso não haja manifestação contrária "
        "das partes com antecedência de 30 (trinta) dias.",
        obrigatoria=True,
        ordem=20,
        parametros=[
            {"chave": "prazo_meses", "label": "Prazo (meses)", "tipo": "number", "default": "12"},
            {"chave": "prazo_meses_extenso", "label": "Prazo por extenso", "tipo": "text", "default": "doze"},
            {"chave": "data_inicio", "label": "Data de início", "tipo": "date", "default": ""},
            {"chave": "data_termino", "label": "Data de término", "tipo": "date", "default": ""},
        ],
    ),
    _c(
        "locacao_residencial",
        "Valor e Forma de Pagamento",
        "O aluguel mensal fica estipulado em R$ {valor_aluguel} ({valor_extenso}), "
        "com vencimento todo dia {dia_vencimento} de cada mês, a ser pago mediante "
        "{forma_pagamento}.",
        obrigatoria=True,
        ordem=30,
        parametros=[
            {"chave": "valor_aluguel", "label": "Valor do aluguel (R$)", "tipo": "decimal", "default": ""},
            {"chave": "valor_extenso", "label": "Valor por extenso", "tipo": "text", "default": ""},
            {"chave": "dia_vencimento", "label": "Dia de vencimento", "tipo": "number", "default": "10"},
            {"chave": "forma_pagamento", "label": "Forma de pagamento", "tipo": "text", "default": "depósito bancário"},
        ],
    ),
    _c(
        "locacao_residencial",
        "Multa por Rescisão Antecipada",
        "Em caso de rescisão antecipada do contrato por qualquer das partes, "
        "será devida multa compensatória equivalente a {percentual_multa}% "
        "({percentual_extenso}) do valor total dos aluguéis restantes até o "
        "término do prazo contratual.",
        obrigatoria=False,
        ordem=40,
        parametros=[
            {"chave": "percentual_multa", "label": "Percentual da multa (%)", "tipo": "number", "default": "10"},
            {"chave": "percentual_extenso", "label": "Percentual por extenso", "tipo": "text", "default": "dez"},
        ],
    ),
    _c(
        "locacao_residencial",
        "Proibição de Sublocação",
        "É expressamente proibida a sublocação total ou parcial do imóvel, "
        "bem como a cessão ou empréstimo a terceiros, sem prévia e expressa "
        "autorização escrita do LOCADOR.",
        obrigatoria=True,
        ordem=50,
    ),
    _c(
        "locacao_residencial",
        "Conservação do Imóvel",
        "O LOCATÁRIO obriga-se a conservar o imóvel em perfeito estado de "
        "higiene, limpeza e conservação, devolvendo-o ao final da locação "
        "nas mesmas condições em que o recebeu, salvo o desgaste natural "
        "decorrente do uso normal.",
        obrigatoria=True,
        ordem=60,
    ),
    _c(
        "locacao_residencial",
        "Entrega das Chaves",
        "Findo o prazo da locação ou em caso de rescisão, o LOCATÁRIO deverá "
        "entregar as chaves do imóvel ao LOCADOR no prazo máximo de {prazo_entrega} "
        "dias após o término do contrato, sob pena de ser cobrado aluguel "
        "proporcional pelos dias de atraso.",
        obrigatoria=True,
        ordem=70,
        parametros=[
            {"chave": "prazo_entrega", "label": "Prazo de entrega (dias)", "tipo": "number", "default": "30"},
        ],
    ),
    _c(
        "locacao_residencial",
        "IPTU por Conta do Locador",
        "O Imposto Predial e Territorial Urbano (IPTU) e demais taxas "
        "municipais incidentes sobre o imóvel são de responsabilidade do LOCADOR.",
        obrigatoria=False,
        ordem=80,
        grupo_radio="iptu_locacao",
    ),
    _c(
        "locacao_residencial",
        "IPTU por Conta do Locatário",
        "O Imposto Predial e Territorial Urbano (IPTU) e demais taxas "
        "municipais incidentes sobre o imóvel são de responsabilidade do LOCATÁRIO, "
        "que deverá apresentar os comprovantes de pagamento quando solicitado.",
        obrigatoria=False,
        ordem=81,
        grupo_radio="iptu_locacao",
    ),
    _c(
        "locacao_residencial",
        "Pintura do Imóvel",
        "O imóvel é entregue com pintura na cor {cor}. "
        "Qualquer alteração de cor deverá ser previamente aprovada pelo LOCADOR "
        "e, ao término da locação, o imóvel deverá ser devolvido pintado na "
        "cor original.",
        obrigatoria=False,
        ordem=90,
        parametros=[
            {"chave": "cor", "label": "Cor da pintura", "tipo": "text", "default": "BRANCA"},
        ],
    ),
    _c(
        "locacao_residencial",
        "Fiador",
        "Como garantia do presente contrato, o LOCATÁRIO apresenta como fiador "
        "{nome_fiador}, {qualificacao_fiador}, que assina o presente instrumento "
        "como tal, responsabilizando-se solidariamente por todas as obrigações "
        "assumidas pelo LOCATÁRIO.",
        obrigatoria=False,
        ordem=100,
        parametros=[
            {"chave": "nome_fiador", "label": "Nome do fiador", "tipo": "text", "default": ""},
            {"chave": "qualificacao_fiador", "label": "Qualificação do fiador", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "locacao_residencial",
        "Caução",
        "Como garantia locatícia, o LOCATÁRIO deposita caução equivalente a "
        "{meses_caucao} ({meses_extenso}) aluguéis, no valor de R$ {valor_caucao}, "
        "a ser devolvido ao final da locação, descontados eventuais débitos.",
        obrigatoria=False,
        ordem=110,
        parametros=[
            {"chave": "meses_caucao", "label": "Meses de caução", "tipo": "number", "default": "2"},
            {"chave": "meses_extenso", "label": "Meses por extenso", "tipo": "text", "default": "dois"},
            {"chave": "valor_caucao", "label": "Valor da caução (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "locacao_residencial",
        "Animais de Estimação",
        "É {permitido_animais} a permanência de animais de estimação no imóvel. "
        "{obs_animais}",
        obrigatoria=False,
        ordem=120,
        parametros=[
            {"chave": "permitido_animais", "label": "Permitido/Proibido", "tipo": "text", "default": "permitida"},
            {"chave": "obs_animais", "label": "Observações", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "locacao_residencial",
        "Seguro Incêndio",
        "O LOCATÁRIO fica obrigado a manter contrato de seguro contra incêndio "
        "pelo prazo da locação, apresentando a apólice ao LOCADOR no ato da "
        "assinatura e em cada renovação.",
        obrigatoria=False,
        ordem=130,
    ),
    _c(
        "locacao_residencial",
        "Condomínio",
        "As despesas de condomínio são de responsabilidade do {responsavel_condominio}.",
        obrigatoria=False,
        ordem=140,
        parametros=[
            {"chave": "responsavel_condominio", "label": "Responsável pelo condomínio", "tipo": "text", "default": "LOCATÁRIO"},
        ],
    ),
    _c(
        "locacao_residencial",
        "Benfeitorias",
        "As benfeitorias necessárias introduzidas pelo LOCATÁRIO serão "
        "indenizáveis; as benfeitorias úteis e voluptuárias, ainda que autorizadas, "
        "não serão indenizáveis e ficarão incorporadas ao imóvel.",
        obrigatoria=False,
        ordem=150,
    ),
    _c(
        "locacao_residencial",
        "Direito de Preferência",
        "Em caso de venda do imóvel, o LOCATÁRIO terá direito de preferência "
        "na aquisição, nas mesmas condições ofertadas a terceiros, devendo "
        "ser notificado com antecedência mínima de 30 (trinta) dias.",
        obrigatoria=False,
        ordem=160,
    ),
    _c(
        "locacao_residencial",
        "Reajuste",
        "O valor do aluguel será reajustado anualmente com base na variação "
        "do índice {indice_reajuste}, acumulada nos últimos 12 (doze) meses.",
        obrigatoria=False,
        ordem=170,
        parametros=[
            {"chave": "indice_reajuste", "label": "Índice de reajuste", "tipo": "text", "default": "IGPM"},
        ],
    ),
    _c(
        "locacao_residencial",
        "Cláusula Especial",
        "{clausula_especial_texto}",
        obrigatoria=False,
        ordem=999,
        parametros=[
            {"chave": "clausula_especial_texto", "label": "Texto da cláusula especial", "tipo": "textarea", "default": ""},
        ],
    ),
]

# ============================================================
# locacao_comercial
# ============================================================
CLAUSULAS += [
    _c(
        "locacao_comercial",
        "Objeto da Locação Comercial",
        "O LOCADOR cede ao LOCATÁRIO, a título de locação comercial, o imóvel situado "
        "em {endereco_imovel}, {complemento}, {bairro}, {cidade}/{uf}, CEP {cep}.",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "endereco_imovel", "label": "Endereço do imóvel", "tipo": "text", "default": ""},
            {"chave": "complemento", "label": "Complemento", "tipo": "text", "default": ""},
            {"chave": "bairro", "label": "Bairro", "tipo": "text", "default": ""},
            {"chave": "cidade", "label": "Cidade", "tipo": "text", "default": ""},
            {"chave": "uf", "label": "UF", "tipo": "text", "default": ""},
            {"chave": "cep", "label": "CEP", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "locacao_comercial",
        "Prazo da Locação",
        "A locação terá prazo de {prazo_meses} ({prazo_meses_extenso}) meses, "
        "com início em {data_inicio} e término em {data_termino}.",
        obrigatoria=True,
        ordem=20,
        parametros=[
            {"chave": "prazo_meses", "label": "Prazo (meses)", "tipo": "number", "default": "24"},
            {"chave": "prazo_meses_extenso", "label": "Prazo por extenso", "tipo": "text", "default": "vinte e quatro"},
            {"chave": "data_inicio", "label": "Data de início", "tipo": "date", "default": ""},
            {"chave": "data_termino", "label": "Data de término", "tipo": "date", "default": ""},
        ],
    ),
    _c(
        "locacao_comercial",
        "Valor e Forma de Pagamento",
        "O aluguel mensal fica estipulado em R$ {valor_aluguel} ({valor_extenso}), "
        "com vencimento todo dia {dia_vencimento} de cada mês.",
        obrigatoria=True,
        ordem=30,
        parametros=[
            {"chave": "valor_aluguel", "label": "Valor do aluguel (R$)", "tipo": "decimal", "default": ""},
            {"chave": "valor_extenso", "label": "Valor por extenso", "tipo": "text", "default": ""},
            {"chave": "dia_vencimento", "label": "Dia de vencimento", "tipo": "number", "default": "10"},
        ],
    ),
    _c(
        "locacao_comercial",
        "Finalidade Exclusivamente Comercial",
        "O imóvel locado destina-se exclusivamente ao exercício da atividade "
        "de {tipo_comercio}, sendo expressamente vedada qualquer outra finalidade "
        "sem autorização prévia e escrita do LOCADOR.",
        obrigatoria=True,
        ordem=40,
        parametros=[
            {"chave": "tipo_comercio", "label": "Ramo/atividade permitida", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "locacao_comercial",
        "Responsabilidade por Danos e Legislação",
        "O LOCATÁRIO é responsável por todos os danos causados ao imóvel e a "
        "terceiros em decorrência de sua atividade, bem como pelo cumprimento "
        "de todas as normas legais, municipais, estaduais e federais aplicáveis "
        "ao seu ramo de atividade.",
        obrigatoria=True,
        ordem=50,
    ),
    _c(
        "locacao_comercial",
        "Conservação e Posturas Municipais",
        "O LOCATÁRIO obriga-se a conservar o imóvel em perfeito estado e a "
        "cumprir todas as posturas municipais relativas ao funcionamento de "
        "estabelecimento comercial, incluindo alvarás, licenças e normas de "
        "higiene e segurança.",
        obrigatoria=True,
        ordem=60,
    ),
    _c(
        "locacao_comercial",
        "Tributos Futuros por Conta do Locatário",
        "Quaisquer tributos, taxas ou contribuições que vierem a incidir sobre "
        "o imóvel ou sobre a atividade do LOCATÁRIO, criados após a assinatura "
        "deste contrato, serão de responsabilidade exclusiva do LOCATÁRIO.",
        obrigatoria=True,
        ordem=70,
    ),
    _c(
        "locacao_comercial",
        "Benfeitorias Incorporadas sem Indenização",
        "Todas as benfeitorias realizadas pelo LOCATÁRIO no imóvel, sejam "
        "necessárias, úteis ou voluptuárias, ficarão incorporadas ao imóvel "
        "sem direito a indenização ou retenção, salvo acordo expresso em contrário.",
        obrigatoria=True,
        ordem=80,
    ),
    _c(
        "locacao_comercial",
        "Seguro Total Obrigatório",
        "O LOCATÁRIO fica obrigado a contratar e manter, pelo prazo da locação, "
        "seguro total do imóvel contra incêndio, raio e explosão, em valor "
        "equivalente ao custo de reconstrução, apresentando a apólice ao "
        "LOCADOR no ato da assinatura e em cada renovação.",
        obrigatoria=True,
        ordem=90,
    ),
    _c(
        "locacao_comercial",
        "Letreiros e Faixas Externas",
        "A instalação de letreiros, faixas, placas ou qualquer tipo de "
        "identificação externa depende de prévia aprovação escrita do LOCADOR "
        "e do cumprimento das normas municipais aplicáveis.",
        obrigatoria=False,
        ordem=100,
    ),
    _c(
        "locacao_comercial",
        "Multa por Rescisão Antecipada",
        "Em caso de rescisão antecipada por qualquer das partes, será devida "
        "multa de {percentual_multa}% ({percentual_extenso}) do valor dos "
        "aluguéis restantes.",
        obrigatoria=False,
        ordem=110,
        parametros=[
            {"chave": "percentual_multa", "label": "Percentual da multa (%)", "tipo": "number", "default": "10"},
            {"chave": "percentual_extenso", "label": "Percentual por extenso", "tipo": "text", "default": "dez"},
        ],
    ),
    _c(
        "locacao_comercial",
        "Proibição de Sublocação",
        "É expressamente proibida a sublocação total ou parcial do imóvel "
        "sem prévia e expressa autorização escrita do LOCADOR.",
        obrigatoria=True,
        ordem=120,
    ),
    _c(
        "locacao_comercial",
        "IPTU por Conta do Locador",
        "O IPTU e demais taxas municipais são de responsabilidade do LOCADOR.",
        obrigatoria=False,
        ordem=130,
        grupo_radio="iptu_locacao",
    ),
    _c(
        "locacao_comercial",
        "IPTU por Conta do Locatário",
        "O IPTU e demais taxas municipais incidentes sobre o imóvel são de "
        "responsabilidade do LOCATÁRIO.",
        obrigatoria=False,
        ordem=131,
        grupo_radio="iptu_locacao",
    ),
    _c(
        "locacao_comercial",
        "Fiador",
        "Como garantia do presente contrato, o LOCATÁRIO apresenta como fiador "
        "{nome_fiador}, que assina o presente instrumento como tal, respondendo "
        "solidariamente por todas as obrigações.",
        obrigatoria=False,
        ordem=140,
        parametros=[
            {"chave": "nome_fiador", "label": "Nome do fiador", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "locacao_comercial",
        "Caução",
        "Como garantia locatícia, o LOCATÁRIO deposita caução de R$ {valor_caucao}.",
        obrigatoria=False,
        ordem=150,
        parametros=[
            {"chave": "valor_caucao", "label": "Valor da caução (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "locacao_comercial",
        "Reajuste",
        "O valor do aluguel será reajustado anualmente pelo {indice_reajuste}.",
        obrigatoria=False,
        ordem=160,
        parametros=[
            {"chave": "indice_reajuste", "label": "Índice de reajuste", "tipo": "text", "default": "IGPM"},
        ],
    ),
    _c(
        "locacao_comercial",
        "Entrega das Chaves",
        "Findo o prazo ou em caso de rescisão, o LOCATÁRIO deverá entregar as "
        "chaves do imóvel no prazo de {prazo_entrega} dias.",
        obrigatoria=True,
        ordem=170,
        parametros=[
            {"chave": "prazo_entrega", "label": "Prazo de entrega (dias)", "tipo": "number", "default": "30"},
        ],
    ),
]

# ============================================================
# venda_imovel
# ============================================================
CLAUSULAS += [
    _c(
        "venda_imovel",
        "Objeto da Venda",
        "O VENDEDOR vende ao COMPRADOR o imóvel {descricao_imovel}, situado em "
        "{endereco_imovel}, {cidade}/{uf}, matriculado sob nº {matricula} no "
        "{cartorio}.",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "descricao_imovel", "label": "Descrição do imóvel", "tipo": "text", "default": ""},
            {"chave": "endereco_imovel", "label": "Endereço", "tipo": "text", "default": ""},
            {"chave": "cidade", "label": "Cidade", "tipo": "text", "default": ""},
            {"chave": "uf", "label": "UF", "tipo": "text", "default": ""},
            {"chave": "matricula", "label": "Matrícula", "tipo": "text", "default": ""},
            {"chave": "cartorio", "label": "Cartório", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "venda_imovel",
        "Preço e Condições de Pagamento",
        "O preço da venda é de R$ {preco} ({preco_extenso}), pago da seguinte forma: {forma_pagamento}.",
        obrigatoria=True,
        ordem=20,
        parametros=[
            {"chave": "preco", "label": "Preço (R$)", "tipo": "decimal", "default": ""},
            {"chave": "preco_extenso", "label": "Preço por extenso", "tipo": "text", "default": ""},
            {"chave": "forma_pagamento", "label": "Forma de pagamento", "tipo": "textarea", "default": ""},
        ],
    ),
    _c(
        "venda_imovel",
        "Obrigações do Comprador",
        "O COMPRADOR declara conhecer o imóvel e aceita as condições do presente "
        "contrato, obrigando-se a pagar o preço nas datas e condições acordadas.",
        obrigatoria=True,
        ordem=30,
    ),
    _c(
        "venda_imovel",
        "Despesas de Transferência",
        "Todas as despesas relativas à transferência do imóvel, incluindo ITBI, "
        "custas cartorárias, escritura pública e registro, são de exclusiva "
        "responsabilidade do COMPRADOR.",
        obrigatoria=True,
        ordem=40,
    ),
    _c(
        "venda_imovel",
        "Foro",
        "As partes elegem o foro da Comarca de {cidade_foro}/{uf_foro} para "
        "dirimir quaisquer controvérsias oriundas do presente contrato.",
        obrigatoria=True,
        ordem=900,
        parametros=[
            {"chave": "cidade_foro", "label": "Cidade do foro", "tipo": "text", "default": ""},
            {"chave": "uf_foro", "label": "UF do foro", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "venda_imovel",
        "Débitos Existentes",
        "O VENDEDOR declara que o imóvel está livre de débitos de IPTU, "
        "condomínio e demais taxas até a data da assinatura, comprometendo-se "
        "a quitar qualquer saldo devedor anterior.",
        obrigatoria=False,
        ordem=50,
    ),
    _c(
        "venda_imovel",
        "Financiamento Assumido pelo Comprador",
        "O COMPRADOR declara ter conhecimento do saldo devedor do financiamento "
        "existente sobre o imóvel junto à {instituicao_financeira}, no valor "
        "aproximado de R$ {saldo_financiamento}, e concorda em assumi-lo.",
        obrigatoria=False,
        ordem=60,
        parametros=[
            {"chave": "instituicao_financeira", "label": "Instituição financeira", "tipo": "text", "default": ""},
            {"chave": "saldo_financiamento", "label": "Saldo devedor (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "venda_imovel",
        "Entrega da Documentação",
        "O VENDEDOR obriga-se a entregar toda a documentação necessária à "
        "transferência do imóvel no prazo de {prazo_documentacao} dias contados "
        "da assinatura deste instrumento.",
        obrigatoria=False,
        ordem=70,
        parametros=[
            {"chave": "prazo_documentacao", "label": "Prazo para documentação (dias)", "tipo": "number", "default": "30"},
        ],
    ),
    _c(
        "venda_imovel",
        "Prazo de Desocupação",
        "O VENDEDOR compromete-se a desocupar o imóvel no prazo de "
        "{prazo_desocupacao} dias contados da assinatura deste contrato.",
        obrigatoria=False,
        ordem=80,
        grupo_radio="posse_imovel",
        parametros=[
            {"chave": "prazo_desocupacao", "label": "Prazo de desocupação (dias)", "tipo": "number", "default": "30"},
        ],
    ),
    _c(
        "venda_imovel",
        "Imissão Imediata na Posse",
        "O COMPRADOR recebe a imissão imediata na posse do imóvel na data de "
        "assinatura do presente instrumento.",
        obrigatoria=False,
        ordem=81,
        grupo_radio="posse_imovel",
    ),
    _c(
        "venda_imovel",
        "Ônus e Vícios",
        "O VENDEDOR declara que o imóvel está livre de quaisquer ônus reais, "
        "encargos, ações judiciais, hipotecas ou gravames de qualquer natureza, "
        "exceto os expressamente declarados neste instrumento.",
        obrigatoria=False,
        ordem=90,
    ),
    _c(
        "venda_imovel",
        "Posse desde o Ano",
        "O VENDEDOR declara que exerce posse mansa, pacífica e ininterrupta "
        "do imóvel desde o ano de {ano_posse}.",
        obrigatoria=False,
        ordem=100,
        parametros=[
            {"chave": "ano_posse", "label": "Ano de início da posse", "tipo": "number", "default": ""},
        ],
    ),
    _c(
        "venda_imovel",
        "Observações",
        "{observacoes_venda_imovel}",
        obrigatoria=False,
        ordem=999,
        parametros=[
            {"chave": "observacoes_venda_imovel", "label": "Observações", "tipo": "textarea", "default": ""},
        ],
    ),
]

# ============================================================
# venda_veiculo
# ============================================================
CLAUSULAS += [
    _c(
        "venda_veiculo",
        "Objeto da Venda",
        "O VENDEDOR vende ao COMPRADOR o veículo {marca} {modelo}, ano de "
        "fabricação {ano_fab}/{ano_mod}, cor {cor}, placa {placa}, RENAVAM "
        "{renavam}, chassi {chassi}.",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "marca", "label": "Marca", "tipo": "text", "default": ""},
            {"chave": "modelo", "label": "Modelo", "tipo": "text", "default": ""},
            {"chave": "ano_fab", "label": "Ano de fabricação", "tipo": "number", "default": ""},
            {"chave": "ano_mod", "label": "Ano do modelo", "tipo": "number", "default": ""},
            {"chave": "cor", "label": "Cor", "tipo": "text", "default": ""},
            {"chave": "placa", "label": "Placa", "tipo": "text", "default": ""},
            {"chave": "renavam", "label": "RENAVAM", "tipo": "text", "default": ""},
            {"chave": "chassi", "label": "Chassi", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "venda_veiculo",
        "Estado de Conservação",
        "O COMPRADOR declara ter examinado o veículo e o aceita no estado em que "
        "se encontra, com quilometragem de {quilometragem} km, ciente das condições "
        "de conservação verificadas.",
        obrigatoria=True,
        ordem=20,
        parametros=[
            {"chave": "quilometragem", "label": "Quilometragem", "tipo": "number", "default": ""},
        ],
    ),
    _c(
        "venda_veiculo",
        "Preço e Forma de Pagamento",
        "O preço da venda é de R$ {preco} ({preco_extenso}), pago da seguinte "
        "forma: {forma_pagamento}.",
        obrigatoria=True,
        ordem=30,
        parametros=[
            {"chave": "preco", "label": "Preço (R$)", "tipo": "decimal", "default": ""},
            {"chave": "preco_extenso", "label": "Preço por extenso", "tipo": "text", "default": ""},
            {"chave": "forma_pagamento", "label": "Forma de pagamento", "tipo": "textarea", "default": ""},
        ],
    ),
    _c(
        "venda_veiculo",
        "Responsabilidades Pós-Assinatura",
        "A partir da data de assinatura deste instrumento, todas as multas, "
        "tributos, encargos e responsabilidades civis e criminais decorrentes "
        "do uso do veículo passam a ser de exclusiva responsabilidade do COMPRADOR.",
        obrigatoria=True,
        ordem=40,
    ),
    _c(
        "venda_veiculo",
        "Despesas de Transferência",
        "As despesas relativas à transferência do veículo junto ao DETRAN, "
        "incluindo taxas e eventuais multas anteriores à assinatura, são de "
        "responsabilidade do {responsavel_transferencia}.",
        obrigatoria=True,
        ordem=50,
        parametros=[
            {"chave": "responsavel_transferencia", "label": "Responsável pela transferência", "tipo": "text", "default": "COMPRADOR"},
        ],
    ),
    _c(
        "venda_veiculo",
        "Foro",
        "As partes elegem o foro da Comarca de {cidade_foro}/{uf_foro} para "
        "dirimir quaisquer controvérsias oriundas do presente contrato.",
        obrigatoria=True,
        ordem=900,
        parametros=[
            {"chave": "cidade_foro", "label": "Cidade do foro", "tipo": "text", "default": ""},
            {"chave": "uf_foro", "label": "UF do foro", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "venda_veiculo",
        "Entrega do DUT",
        "O VENDEDOR obriga-se a entregar o DUT (Documento Único de Transferência) "
        "devidamente assinado e autenticado em cartório no prazo de {prazo_dut} dias.",
        obrigatoria=False,
        ordem=60,
        parametros=[
            {"chave": "prazo_dut", "label": "Prazo para entrega do DUT (dias)", "tipo": "number", "default": "5"},
        ],
    ),
    _c(
        "venda_veiculo",
        "Entrega do Veículo",
        "O veículo será entregue ao COMPRADOR em {local_entrega} na data de "
        "{data_entrega}, acompanhado de todos os seus acessórios originais e "
        "documentação.",
        obrigatoria=False,
        ordem=70,
        parametros=[
            {"chave": "local_entrega", "label": "Local de entrega", "tipo": "text", "default": ""},
            {"chave": "data_entrega", "label": "Data de entrega", "tipo": "date", "default": ""},
        ],
    ),
    _c(
        "venda_veiculo",
        "Garantia legal de câmbio e motor",
        "Nos termos do Código Civil, o VENDEDOR responde pelos vícios ocultos "
        "do veículo, especialmente câmbio e motor, pelo prazo de 90 (noventa) "
        "dias contados da data de assinatura.",
        obrigatoria=False,
        ordem=80,
        grupo_radio="garantia_veiculo",
    ),
    _c(
        "venda_veiculo",
        "VEÍCULO VENDIDO NO ESTADO — SEM GARANTIA",
        "O veículo é vendido no estado em que se encontra, sem qualquer garantia "
        "por parte do VENDEDOR, sendo o COMPRADOR ciente de suas condições atuais.",
        obrigatoria=False,
        ordem=81,
        grupo_radio="garantia_veiculo",
        substitui=["Garantia legal de câmbio e motor"],
    ),
    _c(
        "venda_veiculo",
        "Observações",
        "{observacoes_venda_veiculo}",
        obrigatoria=False,
        ordem=999,
        parametros=[
            {"chave": "observacoes_venda_veiculo", "label": "Observações", "tipo": "textarea", "default": ""},
        ],
    ),
]

# ============================================================
# cessao_direitos
# ============================================================
CLAUSULAS += [
    _c(
        "cessao_direitos",
        "Objeto e Cessão",
        "O CEDENTE cede e transfere ao CESSIONÁRIO todos os direitos que possui "
        "sobre {descricao_objeto}, localizado/identificado em {identificacao_objeto}, "
        "pelo valor de R$ {valor_cessao} ({valor_extenso}).",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "descricao_objeto", "label": "Descrição do objeto da cessão", "tipo": "text", "default": ""},
            {"chave": "identificacao_objeto", "label": "Localização/identificação", "tipo": "text", "default": ""},
            {"chave": "valor_cessao", "label": "Valor da cessão (R$)", "tipo": "decimal", "default": ""},
            {"chave": "valor_extenso", "label": "Valor por extenso", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "cessao_direitos",
        "Transmissão e Despesas",
        "Com a assinatura do presente instrumento, todos os direitos cedidos "
        "passam ao CESSIONÁRIO, que assume todas as despesas, taxas e obrigações "
        "decorrentes da cessão.",
        obrigatoria=True,
        ordem=20,
    ),
    _c(
        "cessao_direitos",
        "Caráter Irrevogável",
        "A presente cessão tem caráter irrevogável e irretratável, sendo firmada "
        "em caráter definitivo pelas partes.",
        obrigatoria=True,
        ordem=30,
    ),
    _c(
        "cessao_direitos",
        "Foro",
        "As partes elegem o foro da Comarca de {cidade_foro}/{uf_foro} para "
        "dirimir quaisquer controvérsias oriundas do presente contrato.",
        obrigatoria=True,
        ordem=900,
        parametros=[
            {"chave": "cidade_foro", "label": "Cidade do foro", "tipo": "text", "default": ""},
            {"chave": "uf_foro", "label": "UF do foro", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "cessao_direitos",
        "Financiamento Assumido pelo Cessionário",
        "O CESSIONÁRIO declara ter ciência do financiamento existente junto à "
        "{instituicao_financeira}, saldo devedor de R$ {saldo_financiamento}, "
        "e concorda em assumi-lo integralmente.",
        obrigatoria=False,
        ordem=40,
        parametros=[
            {"chave": "instituicao_financeira", "label": "Instituição financeira", "tipo": "text", "default": ""},
            {"chave": "saldo_financiamento", "label": "Saldo devedor (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "cessao_direitos",
        "Assistência do Cedente",
        "O CEDENTE compromete-se a prestar toda a assistência necessária ao "
        "CESSIONÁRIO para a efetivação da transferência, assinando os documentos "
        "que se fizerem necessários.",
        obrigatoria=False,
        ordem=50,
    ),
    _c(
        "cessao_direitos",
        "Declaração de Ônus",
        "O CEDENTE declara que os direitos cedidos estão livres de quaisquer "
        "ônus, encargos ou litígios que possam afetar a cessão.",
        obrigatoria=False,
        ordem=60,
        conflitos_com=["Financiamento Assumido pelo Cessionário"],
    ),
    _c(
        "cessao_direitos",
        "Prazo de Desocupação",
        "O CEDENTE compromete-se a desocupar o bem em {prazo_desocupacao} dias "
        "contados da assinatura.",
        obrigatoria=False,
        ordem=70,
        parametros=[
            {"chave": "prazo_desocupacao", "label": "Prazo de desocupação (dias)", "tipo": "number", "default": "30"},
        ],
    ),
]

# ============================================================
# permuta
# ============================================================
CLAUSULAS += [
    _c(
        "permuta",
        "Qualificação dos Bens Permutados",
        "O PERMUTANTE 1 é proprietário/possuidor de {descricao_bem_1} e o "
        "PERMUTANTE 2 é proprietário/possuidor de {descricao_bem_2}.",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "descricao_bem_1", "label": "Descrição do bem do Permutante 1", "tipo": "textarea", "default": ""},
            {"chave": "descricao_bem_2", "label": "Descrição do bem do Permutante 2", "tipo": "textarea", "default": ""},
        ],
    ),
    _c(
        "permuta",
        "Permuta",
        "As partes realizam entre si a presente permuta, transferindo "
        "reciprocamente os bens acima qualificados, em caráter definitivo e "
        "irrevogável.",
        obrigatoria=True,
        ordem=20,
    ),
    _c(
        "permuta",
        "Multa por Desistência",
        "Em caso de desistência injustificada de qualquer das partes, será devida "
        "multa de R$ {valor_multa} ({valor_extenso}) à parte inocente.",
        obrigatoria=True,
        ordem=30,
        parametros=[
            {"chave": "valor_multa", "label": "Valor da multa (R$)", "tipo": "decimal", "default": ""},
            {"chave": "valor_extenso", "label": "Valor por extenso", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "permuta",
        "Foro",
        "As partes elegem o foro da Comarca de {cidade_foro}/{uf_foro} para "
        "dirimir quaisquer controvérsias oriundas do presente contrato.",
        obrigatoria=True,
        ordem=900,
        parametros=[
            {"chave": "cidade_foro", "label": "Cidade do foro", "tipo": "text", "default": ""},
            {"chave": "uf_foro", "label": "UF do foro", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "permuta",
        "Torna",
        "Em razão da diferença de valores, o {quem_paga} pagará ao outro "
        "permutante a título de torna o valor de R$ {valor_torna} ({valor_extenso}), "
        "por meio de {instrumento}.",
        obrigatoria=False,
        ordem=40,
        parametros=[
            {"chave": "quem_paga", "label": "Quem paga a torna", "tipo": "text", "default": "PERMUTANTE 1"},
            {"chave": "valor_torna", "label": "Valor da torna (R$)", "tipo": "decimal", "default": ""},
            {"chave": "valor_extenso", "label": "Valor por extenso", "tipo": "text", "default": ""},
            {"chave": "instrumento", "label": "Instrumento de pagamento", "tipo": "text", "default": "PIX"},
        ],
    ),
    _c(
        "permuta",
        "Declaração de Ônus",
        "Cada permutante declara que o bem por ele ofertado está livre de "
        "quaisquer ônus, encargos ou litígios.",
        obrigatoria=False,
        ordem=50,
        conflitos_com=["Débitos Existentes"],
    ),
    _c(
        "permuta",
        "Documentação Anexa",
        "Os documentos comprobatórios dos bens permutados ficam arquivados em "
        "poder das partes e fazem parte integrante deste instrumento.",
        obrigatoria=False,
        ordem=60,
    ),
]

# ============================================================
# prestacao_servico
# ============================================================
CLAUSULAS += [
    _c(
        "prestacao_servico",
        "Objeto do Contrato",
        "O CONTRATADO compromete-se a executar para o CONTRATANTE os seguintes "
        "serviços: {descricao_servicos}, no imóvel/local situado em {local_servico}.",
        obrigatoria=True,
        ordem=10,
        parametros=[
            {"chave": "descricao_servicos", "label": "Descrição dos serviços", "tipo": "textarea", "default": ""},
            {"chave": "local_servico", "label": "Local de execução", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "prestacao_servico",
        "Valor e Forma de Pagamento",
        "O valor total dos serviços é de R$ {valor_total} ({valor_extenso}), "
        "pago da seguinte forma: {forma_pagamento}.",
        obrigatoria=True,
        ordem=20,
        parametros=[
            {"chave": "valor_total", "label": "Valor total (R$)", "tipo": "decimal", "default": ""},
            {"chave": "valor_extenso", "label": "Valor por extenso", "tipo": "text", "default": ""},
            {"chave": "forma_pagamento", "label": "Forma de pagamento", "tipo": "textarea", "default": ""},
        ],
    ),
    _c(
        "prestacao_servico",
        "Prazo de Execução",
        "Os serviços deverão ser concluídos no prazo de {prazo_dias} dias "
        "corridos contados da {marco_inicial}.",
        obrigatoria=True,
        ordem=30,
        parametros=[
            {"chave": "prazo_dias", "label": "Prazo (dias)", "tipo": "number", "default": "30"},
            {"chave": "marco_inicial", "label": "Marco inicial do prazo", "tipo": "text", "default": "assinatura do contrato"},
        ],
    ),
    _c(
        "prestacao_servico",
        "Resolução por Descumprimento",
        "O descumprimento de qualquer cláusula deste contrato por qualquer das "
        "partes autoriza a parte inocente a resolver o contrato, com as penalidades "
        "cabíveis.",
        obrigatoria=True,
        ordem=40,
    ),
    _c(
        "prestacao_servico",
        "Foro",
        "As partes elegem o foro da Comarca de {cidade_foro}/{uf_foro} para "
        "dirimir quaisquer controvérsias oriundas do presente contrato.",
        obrigatoria=True,
        ordem=900,
        parametros=[
            {"chave": "cidade_foro", "label": "Cidade do foro", "tipo": "text", "default": ""},
            {"chave": "uf_foro", "label": "UF do foro", "tipo": "text", "default": ""},
        ],
    ),
    _c(
        "prestacao_servico",
        "Funcionários por Conta do Contratado",
        "Todos os funcionários e colaboradores empregados na execução dos "
        "serviços são de responsabilidade exclusiva do CONTRATADO, sem qualquer "
        "vínculo empregatício com o CONTRATANTE.",
        obrigatoria=False,
        ordem=50,
    ),
    _c(
        "prestacao_servico",
        "Equipamentos de Segurança",
        "O CONTRATADO obriga-se a fornecer a todos os seus funcionários os "
        "equipamentos de proteção individual (EPIs) exigidos pela legislação "
        "vigente, assumindo total responsabilidade por acidentes de trabalho.",
        obrigatoria=False,
        ordem=60,
    ),
    _c(
        "prestacao_servico",
        "Limpeza e Organização",
        "Ao término dos serviços, o CONTRATADO deverá remover todos os entulhos "
        "e materiais sobressalentes, entregando o local em perfeitas condições "
        "de limpeza e organização.",
        obrigatoria=False,
        ordem=70,
    ),
    _c(
        "prestacao_servico",
        "Garantia dos Serviços",
        "O CONTRATADO garante os serviços executados pelo prazo de {garantia_dias} "
        "dias contra defeitos de execução, a contar da data de conclusão.",
        obrigatoria=False,
        ordem=80,
        grupo_radio="garantia_servico",
        parametros=[
            {"chave": "garantia_dias", "label": "Prazo de garantia (dias)", "tipo": "number", "default": "90"},
        ],
    ),
    _c(
        "prestacao_servico",
        "Sem Garantia dos Serviços",
        "Os serviços são prestados sem garantia formal, sendo o CONTRATANTE "
        "responsável pela avaliação e aprovação durante a execução.",
        obrigatoria=False,
        ordem=81,
        grupo_radio="garantia_servico",
    ),
    _c(
        "prestacao_servico",
        "Peças Não Inclusas no Valor",
        "O valor contratado não inclui peças, componentes ou materiais "
        "necessários à execução dos serviços, que serão cobrados à parte.",
        obrigatoria=False,
        ordem=90,
        grupo_radio="pecas_servico",
    ),
    _c(
        "prestacao_servico",
        "Peças Inclusas no Valor",
        "O valor contratado inclui todas as peças e componentes necessários "
        "à execução dos serviços.",
        obrigatoria=False,
        ordem=91,
        grupo_radio="pecas_servico",
    ),
    _c(
        "prestacao_servico",
        "Materiais por Conta do Contratado",
        "Todos os materiais necessários à execução dos serviços serão "
        "fornecidos pelo CONTRATADO e estão inclusos no valor contratado.",
        obrigatoria=False,
        ordem=100,
        grupo_radio="materiais_servico",
    ),
    _c(
        "prestacao_servico",
        "Materiais por Conta do Contratante",
        "Todos os materiais necessários à execução dos serviços serão "
        "fornecidos pelo CONTRATANTE, não estando inclusos no valor contratado.",
        obrigatoria=False,
        ordem=101,
        grupo_radio="materiais_servico",
    ),
    _c(
        "prestacao_servico",
        "Fornecimento de Materiais com Acréscimo",
        "Os materiais serão fornecidos pelo CONTRATADO com acréscimo de "
        "R$ {acrescimo_por_m2} por m² sobre o custo de aquisição.",
        obrigatoria=False,
        ordem=102,
        grupo_radio="materiais_servico",
        parametros=[
            {"chave": "acrescimo_por_m2", "label": "Acréscimo por m² (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "prestacao_servico",
        "Auto de Vistoria Inicial",
        "As partes realizam vistoria inicial do local antes do início dos "
        "serviços, registrando as condições pré-existentes em laudo assinado "
        "por ambas.",
        obrigatoria=False,
        ordem=110,
    ),
    _c(
        "prestacao_servico",
        "Força Maior",
        "Nenhuma das partes será responsável pelo atraso ou inadimplemento "
        "de obrigações decorrentes de caso fortuito ou força maior, devendo "
        "a parte afetada notificar a outra imediatamente.",
        obrigatoria=False,
        ordem=120,
    ),
    _c(
        "prestacao_servico",
        "Não Exclusividade",
        "O presente contrato não impede o CONTRATADO de prestar serviços a "
        "outros clientes, exceto quando houver conflito de interesses.",
        obrigatoria=False,
        ordem=130,
    ),
    _c(
        "prestacao_servico",
        "Subcontratação Autorizada",
        "O CONTRATADO poderá subcontratar parte dos serviços, mantendo, "
        "contudo, total responsabilidade perante o CONTRATANTE.",
        obrigatoria=False,
        ordem=140,
        grupo_radio="subcontratacao",
    ),
    _c(
        "prestacao_servico",
        "Subcontratação Proibida",
        "É expressamente vedada a subcontratação total ou parcial dos serviços "
        "sem prévia autorização escrita do CONTRATANTE.",
        obrigatoria=False,
        ordem=141,
        grupo_radio="subcontratacao",
    ),
    _c(
        "prestacao_servico",
        "Regime Jurídico sem Vínculo Empregatício",
        "O presente contrato é de prestação de serviços autônoma, não gerando "
        "qualquer vínculo empregatício, previdenciário ou trabalhista entre as "
        "partes.",
        obrigatoria=False,
        ordem=150,
    ),
    _c(
        "prestacao_servico",
        "Sigilo e Confidencialidade",
        "O CONTRATADO obriga-se a manter sigilo sobre todas as informações "
        "confidenciais do CONTRATANTE obtidas durante a execução dos serviços, "
        "mesmo após o término do contrato.",
        obrigatoria=False,
        ordem=160,
    ),
    _c(
        "prestacao_servico",
        "Deslocamento",
        "O CONTRATANTE pagará ao CONTRATADO o valor de R$ {valor_deslocamento} "
        "por deslocamento realizado para execução dos serviços.",
        obrigatoria=False,
        ordem=170,
        parametros=[
            {"chave": "valor_deslocamento", "label": "Valor por deslocamento (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "prestacao_servico",
        "Visita Técnica",
        "As visitas técnicas de diagnóstico/avaliação serão cobradas ao valor "
        "de R$ {valor_visita} cada, sendo descontadas do valor final caso o "
        "serviço seja contratado.",
        obrigatoria=False,
        ordem=180,
        parametros=[
            {"chave": "valor_visita", "label": "Valor da visita técnica (R$)", "tipo": "decimal", "default": ""},
        ],
    ),
    _c(
        "prestacao_servico",
        "Atendimento Remoto",
        "Parte dos serviços poderá ser realizada de forma remota, por meios "
        "digitais, mediante aceite do CONTRATANTE.",
        obrigatoria=False,
        ordem=190,
    ),
    _c(
        "prestacao_servico",
        "Cláusula Especial",
        "{clausula_especial_texto}",
        obrigatoria=False,
        ordem=999,
        parametros=[
            {"chave": "clausula_especial_texto", "label": "Texto da cláusula especial", "tipo": "textarea", "default": ""},
        ],
    ),
]


# ---------------------------------------------------------------------------
# Seed
# ---------------------------------------------------------------------------

def _seed() -> None:
    with get_session() as session:
        existentes: set[tuple[str, str]] = set(
            session.execute(
                select(Clausula.tipo_contrato, Clausula.titulo)
            ).all()
        )

        inseridos = 0
        for dados in CLAUSULAS:
            chave = (dados["tipo_contrato"], dados["titulo"])
            if chave in existentes:
                continue
            clausula = Clausula(
                tipo_contrato=dados["tipo_contrato"],
                titulo=dados["titulo"],
                conteudo=dados["conteudo"],
                obrigatoria=dados["obrigatoria"],
                ordem_padrao=dados["ordem_padrao"],
                parametros=json.dumps(dados["parametros"], ensure_ascii=False) if dados.get("parametros") else None,
                conflitos_com=json.dumps(dados["conflitos_com"], ensure_ascii=False) if dados.get("conflitos_com") else None,
                substitui=json.dumps(dados["substitui"], ensure_ascii=False) if dados.get("substitui") else None,
                grupo_radio=dados.get("grupo_radio"),
            )
            session.add(clausula)
            inseridos += 1

        print(f"Seed concluído: {inseridos} cláusulas inseridas, {len(existentes)} já existiam.")


if __name__ == "__main__":
    _seed()
