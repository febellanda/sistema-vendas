# Arquitetura

## Visão em camadas

```
 ┌──────────────────────────────────────────────┐
 │ ui/         telas Tkinter (só apresentação)  │
 ├──────────────────────────────────────────────┤
 │ services/   regras de negócio (RN01–RN12)    │   relatorios/  PDFs (reportlab)
 ├──────────────────────────────────────────────┤
 │ banco.py    SQLite, migrações, backup        │
 └──────────────────────────────────────────────┘
```

- **ui** conversa com **services** e com **relatorios**, nunca com o SQL.
- **services** recebem uma `sqlite3.Connection` no construtor (injeção de dependência), o que permite testá-los com um banco em memória.
- **relatorios** leem pelos serviços e descrevem o PDF como blocos (`Destaques`, `Secao`, `Tabela`, `Texto`); o módulo `pdf.py` cuida só da aparência.

## Decisões que sustentam a integridade dos dados

| Decisão | Como foi feita | Requisito |
| --- | --- | --- |
| Dinheiro nunca é `float` | Colunas `*_centavos INTEGER`; conversão só nas bordas (`formatos.py`) | RNF06 |
| Venda e estoque são atômicos | `transacao()` com `BEGIN IMMEDIATE`, `COMMIT`/`ROLLBACK` e `SAVEPOINT` quando aninhada | RNF07, RN01 |
| Estoque nunca negativo | `CHECK (estoque_atual >= 0)` no banco **e** `UPDATE ... WHERE estoque_atual + ? >= 0` no serviço | RN02 |
| Preço congelado na venda | `itens_venda.preco_unitario_centavos` copia o preço no momento da venda | RN03 |
| Saldo devedor não é gravado | View `v_vendas` calcula `total − pagamentos`; não existe coluna que possa ficar desatualizada | RN06 |
| Nada some do histórico | Clientes e produtos são inativados (`ativo = 0`); vendas são canceladas (`status`) | RN04, RN11 |
| Todo movimento de estoque deixa rastro | `movimentos_estoque` com tipo, quantidade, origem e venda | RN12 |

## Erros e uso simultâneo

- `ErroSistema` é erro esperado: vira aviso com texto claro.
- Qualquer outro erro vai para `logs/sistema.log` e o vendedor vê "Algo deu errado".
- Só uma janela por pasta de dados (`instancia.py`). A versão 0.1.0 não usa essa trava, então feche-a antes de abrir a nova.

## Modelo de dados

`clientes` 1—N `vendas` 1—N `itens_venda` N—1 `produtos` 1—N `movimentos_estoque`;
`vendas` 1—N `pagamentos`; `categorias_gasto` 1—N `gastos`.
O esquema completo, com restrições, está nos scripts de [`src/sistema_vendas/migracoes/`](../src/sistema_vendas/migracoes/).

## Como mudar o banco

1. Crie o próximo script em `migracoes/` (ex.: `0002_custo_no_item.sql`). Nunca edite um script já publicado.
2. O programa aplica ao abrir os scripts com número maior que o `PRAGMA user_version` do banco, todos em uma única transação, e antes grava `backups/antes-da-migracao-v*.db`.
3. Escreva um teste em `tests/test_migracoes.py` com dados dentro do banco.

Atenção: recriar uma tabela referenciada por chave estrangeira exige desligar `foreign_keys` fora da transação, o que o executor atual não faz.

## Fluxo de uma venda

1. A tela monta a lista de `ItemPedido(produto_id, quantidade)` e chama `VendaService.registrar`.
2. O serviço valida cliente ativo, produtos ativos e desconto, e soma quantidades repetidas do mesmo produto.
3. Dentro de **uma transação**: grava a venda, grava cada item com o preço atual e baixa o estoque, registrando o movimento.
4. Se faltar estoque de qualquer item, a transação inteira é desfeita e a mensagem diz qual item falta (RN01).

## Evolução prevista

Como as regras estão isoladas em `services/`, trocar a interface não exige reescrevê-las. Para a melhoria futura (celular), o caminho é expor os mesmos serviços por uma API e trocar o SQLite local por um banco compartilhado; essa troca está discutida na [ADR 0001](adr/0001-desktop-local.md).
