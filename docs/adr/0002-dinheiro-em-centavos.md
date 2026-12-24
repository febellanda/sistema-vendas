# ADR 0002: valores monetários como inteiros em centavos

- **Status:** aceita
- **Data:** 2026-12-10

## Contexto

O sistema soma vendas, descontos, pagamentos parciais e gastos para calcular lucro. Em ponto flutuante, `0.1 + 0.2` dá `0.30000000000000004`, e erros assim se acumulam em somas e comparações (saldo "zerado" que não é zero).

## Decisão

Todo valor monetário é guardado e calculado como **inteiro em centavos** (`INTEGER` no SQLite, `int` no Python). A conversão de/para reais acontece apenas nas bordas, em `sistema_vendas/formatos.py`:

- entrada: `reais_para_centavos("R$ 1.234,56")` usa `Decimal` com arredondamento `ROUND_HALF_UP`;
- saída: `formatar_reais(123456)` devolve `"R$ 1.234,56"`.

## Consequências

- Somas e comparações são exatas; o teste `test_float_nao_perde_centavos` documenta o caso.
- Todo nome de coluna e campo monetário termina em `_centavos`, para o tipo ser óbvio na leitura.
- A interface e os PDFs nunca fazem aritmética em reais.
