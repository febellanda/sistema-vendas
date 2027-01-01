# ADR 0003: plano de melhorias do Sistema Vendas

- **Status:** proposta
- **Data:** 2026-12-24
- **Quem decide:** Felipe (técnico) e o vendedor (perguntas de negócio, marcadas com 🟡)

## Ideia central

Pense numa loja bem arrumada: as prateleiras são organizadas e o caixa não erra a conta (regras testadas, dinheiro em centavos, estoque que não fica negativo). Só que ela não tem alarme de incêndio (erros somem sem deixar rastro), não tem seguro (o único backup fica no mesmo computador) e não tem planta para reforma (o banco não sabe se atualizar sem perder dados). O plano abaixo cuida disso nessa ordem, antes de acrescentar funções novas.

## Contexto: como o sistema está hoje

Medido em 24/12/2026 sobre o branch `aba-cadastrar-produto`:

| Item | Situação |
| --- | --- |
| Tamanho | cerca de 4.100 linhas (código, testes e schema) |
| Arquitetura | `ui/` chama `services/`, que chama `banco.py`; as regras não dependem do Tkinter (ADR 0001) |
| Testes | 61 passando, 82% de cobertura; `services/` entre 79% e 100%, telas entre 50% e 68% |
| Lint e tipos | `ruff` (regras E, F, W, B, UP, SIM, linha de 120): 13 apontamentos; `mypy`: 12 erros em 6 arquivos |
| CI | testes em Ubuntu (Python 3.10 e 3.12); o build do `.exe` roda em Windows, mas sem os testes de tela |

**Pontos fortes que devem ser preservados:** dinheiro em centavos inteiros, transação em toda gravação, saldo devedor calculado (nunca gravado), preço congelado na venda, rastreabilidade requisito → código → teste.

## Diagnóstico

Ordenado por risco para o vendedor, que usa o sistema com dados reais.

| # | Achado | Gravidade | Evidência |
| --- | --- | --- | --- |
| F1 | O banco não tem migrações | Alta | `banco.py`: `VERSAO_ESQUEMA = 1` e `CREATE TABLE IF NOT EXISTS`. O `user_version` só serve para semear as categorias. Uma coluna nova **não chega** ao banco de quem já tem dados |
| F2 | Erros inesperados são invisíveis no `.exe` | Alta | `protegido` só captura `ErroSistema`. Não há log, nem `report_callback_exception`, nem `busy_timeout`. Sem console no `.exe`, um `database is locked` (duas janelas abertas) ou um `PermissionError` não mostram nada |
| F3 | O "lucro" muda conforme o dia do mês | Alta (regra) | Veja a seção abaixo |
| F4 | Backup só local, por quantidade, sem restauração | Média/alta | Cópias em `~/SistemaMarta/backups`, as 30 mais recentes. Abrir o programa 30 vezes apaga as antigas. Não existe tela de restaurar |
| F5 | Teste que falha dependendo do dia | Média | `test_painel_mostra_lucro` espera um texto começando com `R$`; com lucro negativo o texto é `-R$`. Passou em 16/12 e falhou em 24/12 (reproduzido) |
| F6 | Um produto por tamanho e por cor, sem checar duplicado | Média | Blusa M preta e blusa P branca são linhas separadas; nada impede cadastrar a mesma duas vezes. A aba nova cadastra um de cada vez |
| F7 | Qualidade automática incompleta | Média | Sem `ruff`, `mypy` ou piso de cobertura no CI; o Windows (onde o programa roda) não testa as telas |
| F8 | Toda troca de aba atualiza as 8 telas | Baixa hoje | `NotebookTabChanged` chama `dados_mudaram()`, e todas consultam o banco. Fica lento só com muitos milhares de vendas |
| F9 | Nome e pasta de dados misturados (`marta`, `SistemaMarta`, `sistema-vendas`) | Baixa | Renomear a pasta de dados sem cuidado "esconde" os dados antigos |
| F10 | Menores | Baixa | Estornar pagamento apaga a linha (sem trilha de auditoria); `VendaService.registrar` lê preços antes de abrir a transação (inofensivo com 1 usuário, e grátis de corrigir); dados dos clientes (telefone, endereço) ficam sem criptografia, inclusive nos backups |

### F3 em detalhe (a armadilha mais comum em sistemas de venda)

O programa define lucro = receita do mês − gastos do mês (RN10). A receita conta pela **data da venda**; a compra de mercadoria entra como gasto **inteiro, na data da compra**. Com os dados de exemplo (mesmas vendas, mesmas compras) o resultado muda só porque o mês virou:

| Data de hoje | Receita | Gastos | Lucro |
| --- | --- | --- | --- |
| 16/12 (compras caem em novembro) | R$ 987,90 | R$ 223,50 | R$ 764,40 |
| 24/12 (compras caem em dezembro) | R$ 987,90 | R$ 2.127,40 | −R$ 1.139,50 |

Comprar estoque não é perder dinheiro: a peça continua na prateleira. Existem três jeitos corretos de medir, e cada um responde a uma pergunta diferente:

| Critério | Pergunta que responde | O que precisa |
| --- | --- | --- |
| Competência simples (hoje) | "Vendi mais do que gastei neste mês?" | nada; é o que existe |
| Caixa | "Quanto dinheiro entrou e saiu?" | usar a data do pagamento do fiado |
| Custo da mercadoria vendida (CMV) | "Quanto lucrei nas peças que vendi?" | **guardar o custo da peça em cada item vendido** (hoje só o preço é congelado), o que exige mudança no schema (F1) |

🟡 **Perguntas ao vendedor:** (1) a venda fiado conta no mês da venda ou do recebimento? (2) ele quer ver o lucro das peças que vendeu, ou quanto sobrou no caixa?

## Decisão

Seguir as fases abaixo, nesta ordem. A **Fase 1 vem antes de qualquer função nova** porque F1 e F2 protegem os dados que o vendedor já lançou, e porque as fases 2 e 3 dependem de F1.

### Fase 0: arrumar a casa (1 dia)

| Ação | Esforço | Pronto quando |
| --- | --- | --- |
| Fazer o merge de `aba-cadastrar-produto` | P | PR aprovado, CI verde |
| Corrigir F5: `popular(con, hoje=data_fixa)` e comparar valores exatos | P | o teste passa em qualquer dia (rodar com 3 datas) |
| Publicar a Release `v0.1.0` (botão do workflow) | P | `.exe` na página de Releases |
| Decidir o nome (F9) e perguntar ao vendedor se já lançou dados | P | decisão registrada no ADR |
| Fazer as 2 perguntas do F3 ao vendedor | P | respostas anotadas |

### Fase 1: proteger os dados e enxergar os erros (3 a 4 dias)

**1.1 Migrações do banco (F1).** Opções:

| Opção | Complexidade | Prós | Contras |
| --- | --- | --- | --- |
| **A. Scripts SQL numerados + `PRAGMA user_version`** | Baixa | Sem dependência nova; cabe em ~40 linhas; cada script é testável | Você mantém a ordem à mão |
| B. Alembic + SQLAlchemy | Alta | Ferramenta padrão | Reescreve a camada de dados e aumenta o `.exe` |
| C. Criar banco novo e importar | Média | Simples de entender | Risco de perder dados e não resolve a próxima mudança |

Escolha: **A**. Pasta `src/marta/migracoes/0001_inicial.sql`, `0002_...sql`. Ao abrir: fazer backup, aplicar em ordem os scripts com número maior que o `user_version`, tudo em transação, e gravar o novo `user_version`. O `schema.sql` atual vira a migração 0001.
*Pronto quando:* teste que cria um banco "antigo" (v1 com dados), aplica a migração seguinte e confere que os dados continuam lá; banco novo e banco migrado ficam com o mesmo schema.

**1.2 Erros visíveis (F2), esforço M.**
- `logging` em `~/SistemaVendas/logs/` com rotação.
- `Aplicacao.report_callback_exception` mostra "Algo deu errado, o detalhe foi salvo em ..." em vez de silenciar.
- `PRAGMA busy_timeout = 5000` na conexão.
- Trava de instância única (arquivo de lock): se já está aberto, avisa e sai.
*Pronto quando:* teste abre dois processos; o segundo avisa em vez de travar.

**1.3 Backup de verdade (F4), esforço M.**
- Segunda cópia numa pasta que o vendedor escolhe (pendrive, OneDrive ou Google Drive). A pasta guarda **só os arquivos de backup**.
- Retenção por idade (últimos 7 dias + 1 por semana por 8 semanas), não por quantidade.
- Tela "Restaurar cópia": escolhe um backup, o programa guarda o banco atual antes de substituir.
*Pronto quando:* teste que faz backup, apaga dados, restaura e confere; a restauração nunca apaga o banco atual sem antes copiá-lo.

**1.4 CI mais firme (F7), esforço P/M.**
- Adicionar `ruff` e `coverage` (piso de 80%) ao `ci.yml`; zerar os 13 apontamentos.
- Rodar os testes de tela também no Windows (o `build-exe.yml` hoje ignora `test_ui.py`).
- `mypy` só nos `services/` primeiro; ampliar depois.

### Fase 2: regras de negócio, depois de ouvir o vendedor (2 a 3 dias)

| Ação | Depende de | Esforço |
| --- | --- | --- |
| ADR 0004: critério oficial de lucro (F3) | respostas do vendedor | P |
| Se for CMV: migração 0002 adiciona `custo_unitario_centavos` em `itens_venda`; vendas antigas recebem o custo atual do produto, **marcado como estimado** | 1.1 | M |
| Mostrar no painel e nos PDFs o critério usado, escrito por extenso ("Lucro = vendas − custo das peças vendidas − outros gastos") | ADR 0004 | P |
| Estorno de pagamento vira registro negativo ou ganha `estornado_em`, em vez de `DELETE` (F10) | 1.1 | M |

### Fase 3: produtividade (3 a 4 dias)

| Ação | Esforço | Observação |
| --- | --- | --- |
| Na aba **Cadastrar produto**: campo "quantidade inicial" (lança a entrada junto) | P | já combinado como próximo passo |
| Botão "Salvar e repetir" que mantém nome, categoria e preços para só trocar tamanho e cor | P | cadastra as variações em segundos |
| Aviso de possível duplicado (mesmo nome + tamanho + cor) | P | só avisa; não bloqueia |
| Importar clientes e produtos de CSV (as planilhas atuais do vendedor) | M | validar linha a linha e mostrar um resumo antes de gravar |
| Exportar vendas, gastos e clientes em CSV | P | |
| Atualizar só a aba visível (F8) | P | marca as outras como "desatualizadas" |

Opção descartada por ora: separar `produto` e `variante` em tabelas diferentes. O modelo é mais correto, mas obriga a mexer em vendas, estoque e relatórios; com os atalhos acima o ganho de tempo vem sem essa mudança.

### Fase 4: depois (só se houver demanda)

- Uso no celular (ADR 0001 deixou como melhoria futura). Antes de decidir, medir se o vendedor realmente digita vendas na rua.
- Assinatura digital do `.exe` (hoje o SmartScreen avisa na primeira abertura) e verificação de nova versão.

## Casos que costumam dar errado (para não cair neles)

1. **Banco dentro de pasta sincronizada.** Colocar `marta.db` no OneDrive ou Google Drive parece uma boa ideia de backup, mas o serviço pode copiar o arquivo no meio de uma gravação (corrompe) ou criar "cópia em conflito". Sincronize só a pasta de backups.
2. **Testes que usam `date.today()`.** O teste passa hoje e quebra no mês que vem (foi o que aconteceu no F5). Receba a data como parâmetro nos dados de exemplo.
3. **Migração aplicada sem backup.** Sempre copiar o banco antes de migrar, e testar a migração com dados, não com banco vazio.
4. **Renomear a pasta de dados.** O programa abre uma pasta nova vazia e o vendedor acha que perdeu tudo. Se existir `~/SistemaMarta`, continuar usando (ou mover com cópia de segurança).
5. **Mudar a regra do lucro mexe no passado.** Relatórios antigos já impressos e arquivados em pasta deixam de bater com o painel; registre a data da mudança e o critério nos PDFs.

## Consequências

- Mais fácil: evoluir o banco com segurança, descobrir por que algo falhou no computador do vendedor, recuperar dados após um problema.
- Mais difícil: cada mudança de schema passa a exigir um script numerado e um teste de migração.
- A revisitar: o critério de lucro (F3) se o vendedor mudar a forma de trabalhar; a divisão produto/variante se o catálogo crescer muito.

## Lista de ações

1. [ ] Fase 0: merge, teste instável, Release `v0.1.0`, nome, perguntas ao vendedor
2. [ ] 1.1 Migrações
3. [ ] 1.2 Log, erros visíveis, instância única
4. [ ] 1.3 Backup externo e restauração
5. [ ] 1.4 CI com `ruff`, cobertura e Windows
6. [ ] ADR 0004 (lucro) e migração 0002, conforme a resposta do vendedor
7. [ ] Fase 3, na ordem da tabela

## Decisões registradas em 24/12/2026

- **Nome (F9):** Sistema Vendas. Quem já tem dados em `~/SistemaMarta` continua usando essa pasta. O pacote passou de `src/marta` para `src/sistema_vendas`; os caminhos citados acima são os anteriores.
- **Lucro (F3):** o vendedor quer ver as duas medidas, o lucro das peças vendidas (custo da mercadoria) e o dinheiro que sobrou (caixa).
- **Fiado (F3):** conta no mês do recebimento.
- **A definir no ADR 0004:** como repartir o custo das peças quando o fiado é pago em parcelas.
- **Ainda sem resposta:** se o vendedor já lançou dados reais.

## Ajuste no item 1.2

`PRAGMA busy_timeout = 5000` não foi adicionado: o `sqlite3.connect` do Python já espera 5 segundos por padrão. Para o uso simultâneo, o que resolve é a trava de instância única.
