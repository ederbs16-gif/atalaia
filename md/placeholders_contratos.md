# Lista Completa de Placeholders — Módulo Contratos Atalaia
# Use estes placeholders ao editar cláusulas na tela de Configurações → Cláusulas
# Formato: {nome_placeholder}
# Gerado automaticamente a partir da análise do wizard_contrato.py e pagina_clausulas.py

==============================================================================
## PLACEHOLDERS GLOBAIS (disponíveis em TODOS os tipos de contrato)
==============================================================================

### Dados gerais do contrato
{numero_contrato}          → Ex: 2026/001
{data_contrato}            → Ex: 28/06/2026
{data_contrato_extenso}    → Ex: 28 de junho de 2026
{cidade_foro}              → Ex: Campo Grande – MS (padrão, editável na cláusula Foro)

==============================================================================
## LOCAÇÃO RESIDENCIAL E LOCAÇÃO COMERCIAL
==============================================================================

### Tela: Partes — Locador (lado A)
{nome_locador}             → Nome completo em maiúsculas
{nacionalidade_locador}    → Ex: brasileiro
{estado_civil_locador}     → Ex: casado
{profissao_locador}        → Ex: comerciante
{rg_locador}               → Ex: 123456
{orgao_rg_locador}         → Ex: SSP/MS
{cpf_locador}              → Ex: 000.000.000-00
{endereco_locador}         → Ex: Rua das Flores, nº 10, Bairro Y, Campo Grande – MS
{qualificacao_locador}     → Qualificação completa formatada (nome, nac., estado civil, RG, CPF, endereço)

### Tela: Partes — Locatário (lado B)
{nome_locatario}
{nacionalidade_locatario}
{estado_civil_locatario}
{profissao_locatario}
{rg_locatario}
{orgao_rg_locatario}
{cpf_locatario}
{qualificacao_locatario}   → Qualificação completa formatada

### Tela: Fiador (quando incluído)
{nome_fiador}
{nacionalidade_fiador}
{estado_civil_fiador}
{profissao_fiador}
{rg_fiador}
{orgao_rg_fiador}
{cpf_fiador}
{endereco_fiador}
{qualificacao_fiador}      → Qualificação completa formatada

### Tela: Dados do Imóvel
{endereco_imovel}          → Ex: Rua 111
{numero_imovel}            → Ex: 75
{complemento}              → Ex: Apto 12
{bairro}                   → Ex: Nova Campo Grande
{cidade}                   → Ex: Campo Grande
{uf}                       → Ex: MS
{cep}                      → Ex: 79104-250
{tipo_imovel}              → Ex: Casa, Apartamento, Sala Comercial
{descricao_comodos}        → Ex: 2 quartos, 1 sala, cozinha, 1 banheiro, garagem
{area_construida}          → Ex: 80,00 m² (venda)
{area_terreno}             → Ex: 200,00 m² (venda)
{matricula}                → Número da matrícula no cartório (venda)
{cartorio}                 → Nome do cartório (venda)
{inscricao_municipal}      → Inscrição municipal/prefeitura (venda)

### Tela: Dados do Negócio — Locação
{valor_aluguel}            → Ex: R$ 500,00
{valor_aluguel_extenso}    → Ex: quinhentos reais
{dia_vencimento}           → Ex: 10
{instrumento_pagamento}    → Ex: PIX, depósito bancário
{data_inicio}              → Ex: 28/06/2026
{data_inicio_extenso}      → Ex: 28 de junho de 2026
{data_termino}             → Ex: 28/06/2027
{data_termino_extenso}     → Ex: 28 de junho de 2027
{prazo_meses}              → Ex: 12
{prazo_meses_extenso}      → Ex: doze
{indice_reajuste}          → Ex: IGPM, IPCA, INPC
{caucao_meses}             → Ex: 3
{caucao_valor}             → Ex: R$ 1.500,00
{multa_meses}              → Ex: 3
{multa_meses_fmt}          → Ex: 03 (dois dígitos)
{multa_meses_extenso}      → Ex: três
{finalidade}               → Ex: RESIDENCIAL ou COMERCIAL

### Locação Comercial (adicional)
{tipo_comercio}            → Ex: restaurante, escritório de advocacia

### Cláusula Foro (parâmetro editável)
{foro}                     → Ex: Campo Grande (padrão; editável pelo operador)

==============================================================================
## VENDA DE IMÓVEL
==============================================================================

### Tela: Partes — Vendedor (lado A)
{nome_vendedor}
{nacionalidade_vendedor}
{estado_civil_vendedor}
{profissao_vendedor}
{rg_vendedor}
{orgao_rg_vendedor}
{cpf_vendedor}
{endereco_vendedor}
{qualificacao_vendedor}

### Tela: Partes — Comprador (lado B)
{nome_comprador}
{nacionalidade_comprador}
{estado_civil_comprador}
{profissao_comprador}
{rg_comprador}
{orgao_rg_comprador}
{cpf_comprador}
{endereco_comprador}
{qualificacao_comprador}

### Tela: Dados do Imóvel (mesmos da locação +)
{endereco_imovel}, {numero_imovel}, {complemento}, {bairro}, {cidade}, {uf}, {cep}
{tipo_imovel}              → Casa, Apartamento, Sala Comercial, Terreno, Galpão
{descricao_comodos}        → Para casa/apto
{area_construida}          → m²
{area_terreno}             → m²
{frente}                   → metros (terreno/área de posse)
{lateral_direita}          → metros
{lateral_esquerda}         → metros
{fundo}                    → metros
{area_total}               → m²
{matricula}
{cartorio}
{inscricao_municipal}
{tem_matricula}            → "sim" ou "não"
{possuidor_desde_ano}      → Ex: 2010 (área de posse)
{debitos_existentes}       → Texto livre
{observacoes}              → Texto livre

### Tela: Dados do Negócio — Venda
{valor_total}              → Ex: R$ 150.000,00
{valor_total_extenso}      → Ex: cento e cinquenta mil reais
{forma_pagamento}          → Ex: à vista, parcelado
{instrumento_avista}       → Ex: PIX, dinheiro, cheque
{valor_entrada}            → Ex: R$ 30.000,00
{valor_entrada_extenso}
{valor_parcela}            → Ex: R$ 5.000,00
{valor_parcela_extenso}
{qtd_parcelas}             → Ex: 24
{qtd_parcelas_extenso}     → Ex: vinte e quatro
{data_primeira_parcela}    → Ex: 01/08/2026
{instrumento_parcela}      → Ex: nota promissória, boleto
{banco_financiamento}      → Ex: Caixa Econômica Federal
{numero_contrato_financ}   → Número do contrato de financiamento
{valor_parcela_financ}     → Ex: R$ 1.200,00
{qtd_parcelas_financ}      → Ex: 120
{saldo_devedor}            → Ex: R$ 144.000,00
{assume_financiamento}     → "assume integralmente" ou texto equivalente

==============================================================================
## VENDA DE VEÍCULO
==============================================================================

### Tela: Partes — Vendedor e Comprador
(mesmos campos de venda de imóvel: {nome_vendedor}, {qualificacao_vendedor},
{nome_comprador}, {qualificacao_comprador} etc.)

### Tela: Dados do Veículo
{tipo_veiculo}             → Ex: automóvel, motocicleta
{marca}                    → Ex: Volkswagen
{modelo}                   → Ex: Gol
{ano_fabricacao}           → Ex: 2018
{ano_modelo}               → Ex: 2019
{cor}                      → Ex: prata
{placa}                    → Ex: ABC-1234
{renavam}                  → Ex: 00123456789
{chassi}                   → Ex: 9BWZZZ377VT004251
{proprietario_detran}      → Nome registrado no DETRAN (pode diferir do vendedor)
{estado_conservacao}       → Ex: seminovo, usado
{observacoes_veiculo}      → Texto livre

### Tela: Dados do Negócio — Venda de Veículo
{valor_total}, {valor_total_extenso}
{instrumento_avista}
{valor_entrada}, {valor_entrada_extenso}
{valor_parcela}, {valor_parcela_extenso}
{qtd_parcelas}, {qtd_parcelas_extenso}
{data_primeira_parcela}
{dia_vencimento}
{instrumento_parcela}

==============================================================================
## PERMUTA
==============================================================================

### Tela: Partes — Permutante 1 e Permutante 2
{nome_permutante_1}, {qualificacao_permutante_1}
{nome_permutante_2}, {qualificacao_permutante_2}

### Tela: Bem do Permutante 1
{descricao_bem_1}          → Descrição completa do bem 1
{valor_bem_1}              → Ex: R$ 120.000,00
{valor_bem_1_extenso}      → Ex: cento e vinte mil reais
(para imóvel: mesmos placeholders de endereço e dados do imóvel com sufixo _1)
(para veículo: mesmos placeholders de veículo com sufixo _1)

### Tela: Bem do Permutante 2
{descricao_bem_2}, {valor_bem_2}, {valor_bem_2_extenso}
(mesmos com sufixo _2)

### Tela: Torna (quando há diferença de valores)
{tem_torna}                → "sim" ou "não"
{torna_quem_paga}          → Ex: Permutante 2
{torna_valor}              → Ex: R$ 20.000,00
{torna_valor_extenso}      → Ex: vinte mil reais
{torna_instrumento}        → Ex: PIX, dinheiro
{multa_desistencia_pct}    → Ex: 15
{multa_desistencia_extenso}→ Ex: quinze

==============================================================================
## PRESTAÇÃO DE SERVIÇOS
==============================================================================

### Tela: Partes — Contratante e Contratado
{nome_contratante}, {qualificacao_contratante}
{nome_contratado}, {qualificacao_contratado}

### Tela: Dados do Negócio — Serviços
{descricao_servico}        → Texto livre descrevendo o serviço
{local_execucao}           → Endereço onde será executado
{valor_total}, {valor_total_extenso}
{modalidade_cobranca}      → Ex: valor fixo, por m², por hora
{valor_por_m2}             → Ex: R$ 80,00
{area_m2}                  → Ex: 120,00
{valor_entrada}, {valor_entrada_extenso}
{forma_pagamento_restante} → Ex: mensal, quinzenal, por etapa
{prazo_meses}
{prazo_meses_extenso}
{data_inicio}, {data_inicio_extenso}
{data_termino}, {data_termino_extenso}
{garantia_dias}            → Ex: 90
{garantia_dias_extenso}    → Ex: noventa
{valor_deslocamento}       → Ex: R$ 50,00 (cláusula de deslocamento)
{valor_visita}             → Ex: R$ 100,00 (cláusula de visita técnica)
{acrescimo_material}       → Ex: R$ 15,00 por m² (cláusula de materiais)
{aviso_dias}               → Ex: 30 (cláusula de renovação/rescisão)

==============================================================================
## NOTAS IMPORTANTES PARA EDIÇÃO DE CLÁUSULAS
==============================================================================

1. Use sempre {chave} com chaves simples, sem espaços dentro
2. Placeholders com _extenso são gerados automaticamente a partir dos valores numéricos
3. {qualificacao_X} monta o texto completo de qualificação da parte (nome, estado civil,
   profissão, RG, CPF, endereço) — use este nas cláusulas de abertura
4. Placeholders não preenchidos são REMOVIDOS do documento gerado (não aparecem em branco)
5. Para parâmetros editáveis pelo operador em cada contrato (ex: {foro}, {cor},
   {tipo_comercio}), configure em Configurações → Cláusulas → campo Parâmetros (JSON):
   [{"chave": "nome_chave", "label": "Texto exibido", "tipo": "text", "default": "valor"}]
6. O campo Número do imóvel é {numero_imovel} (não confundir com {numero_contrato})
