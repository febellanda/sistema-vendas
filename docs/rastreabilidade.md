# Rastreabilidade: requisito → código → teste

Os IDs vêm do documento de requisitos (RF = funcional, RN = regra de negócio, RNF = não funcional, HU = história de usuário).

## Requisitos funcionais

| ID | Onde está implementado | Onde é testado |
| --- | --- | --- |
| RF01–RF03 | `services/clientes.py` (`cadastrar`, `atualizar`, `inativar`, `buscar`) | `tests/test_clientes.py` |
| RF04 | `services/vendas.py` (`listar`, `saldo_cliente`), `ui/tela_clientes.py` (`FichaCliente`) | `tests/test_vendas.py::test_devedores_ordenados_por_saldo` |
| RF05–RF06 | `services/produtos.py` (`cadastrar`, `atualizar`, `inativar`), `ui/tela_cadastro_produto.py` | `tests/test_estoque.py`, `tests/test_ui.py` |
| RF07 | `ProdutoService.registrar_entrada` | `test_entrada_atualiza_estoque_e_historico`, `test_entrada_lanca_gasto_de_mercadoria` |
| RF08 | `VendaService.registrar` (baixa o estoque na mesma transação) | `test_venda_baixa_estoque_e_congela_preco` |
| RF09 | `VendaService.cancelar` | `test_cancelar_devolve_estoque` |
| RF10 | `ProdutoService.ajustar` | `test_ajuste_registra_motivo` |
| RF11 | `ProdutoService.abaixo_do_minimo` | `test_abaixo_do_minimo` |
| RF12 | `ProdutoService.movimentacoes` | `test_entrada_atualiza_estoque_e_historico` |
| RF13 | `VendaService.registrar`, `ui/tela_vendas.py` (`NovaVenda`) | `tests/test_vendas.py`, `tests/test_ui.py::test_nova_venda_pela_tela_baixa_estoque` |
| RF14 | `VendaService.registrar(desconto_centavos=...)` | `test_desconto` |
| RF15 | `VendaService.cancelar` | `test_cancelar_devolve_estoque` |
| RF16 | `VendaService.listar` | `test_listar_filtra_periodo_e_cliente` |
| RF17 | `VendaService.registrar(tipo="fiado")` | `test_fiado_pagamento_parcial_e_quitacao` |
| RF18 | `VendaService.registrar_pagamento` | `test_fiado_pagamento_parcial_e_quitacao` |
| RF19 | `VendaService.devedores` | `test_devedores_ordenados_por_saldo` |
| RF20–RF21 | `services/gastos.py` | `tests/test_gastos_relatorios.py` |
| RF22 | `RelatorioService.resumo_mensal`, `ui/tela_painel.py` | `test_lucro_do_mes`, `test_painel_mostra_lucro` |
| RF23–RF24 | `relatorios/geradores.py`, `ui/tela_relatorios.py` | `tests/test_pdf.py`, `test_gerar_relatorio_pela_tela` |

## Regras de negócio

| ID | Garantia | Teste |
| --- | --- | --- |
| RN01 | Transação desfaz o pedido inteiro se faltar um item | `test_estoque_insuficiente_nao_grava_nada`, `test_mesmo_produto_duas_vezes_soma_quantidade` |
| RN02 | `CHECK` no banco + `UPDATE` condicional | `test_estoque_nunca_negativo` |
| RN03 | Preço copiado para `itens_venda` | `test_venda_baixa_estoque_e_congela_preco` |
| RN04 | Cancelamento devolve itens; receita ignora canceladas | `test_cancelar_devolve_estoque` |
| RN05 | Cancelar exige estorno dos pagamentos | `test_cancelar_fiado_com_pagamento_exige_estorno` |
| RN06 | Saldo derivado na view; pagamento limitado ao saldo | `test_pagamento_maior_que_saldo` |
| RN07 | "Em aberto" até zerar, depois "Quitada" | `test_fiado_pagamento_parcial_e_quitacao` |
| RN08–RN10 | `VendaService.receita`, `GastoService.total`, `ResumoMensal.lucro_centavos` | `test_lucro_do_mes` |
| RN11 | Campo `ativo`; sem exclusão | `test_inativar_esconde_da_busca_mas_preserva` |
| RN12 | `movimentos_estoque` em toda alteração | `test_entrada_atualiza_estoque_e_historico`, `test_ajuste_registra_motivo` |

## Requisitos não funcionais

| ID | Como é atendido |
| --- | --- |
| RNF01 | Programa desktop local, sem servidor (ADR 0001) |
| RNF02 | Nova venda em uma única janela, com busca por digitação |
| RNF03 | Interface em português, `R$` e `dd/mm/aaaa` (`formatos.py`) |
| RNF05 | `banco.fazer_backup` a cada abertura (`__main__.py`) e botão "Fazer backup agora"; teste `test_backup_mantem_as_mais_recentes` |
| RNF06 | Centavos inteiros (ADR 0002) |
| RNF07 | `banco.transacao` |
| RNF09 | `relatorios/pdf.py`: A4, título, período, data de emissão e "Página X de Y" |
| RNF10 | Git + pytest |
| RNF11 | Dados só no computador do vendedor; `.gitignore` impede subir `.db` e PDFs |

## Pontos em aberto que afetam o código

- **RN08** (competência × caixa): hoje a venda fiado conta no lucro do mês em que foi feita. Mudar para regime de caixa altera apenas `VendaService.receita`.
- **Compra de mercadoria vira gasto automático:** hoje `registrar_entrada` lança o gasto "Mercadoria" por padrão, com opção de desmarcar na tela.
