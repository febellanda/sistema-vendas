# ADR 0001: programa desktop local com Python e SQLite

- **Status:** aceita
- **Data:** 2026-12-10

## Contexto

O vendedor trabalha sozinho, hoje anota tudo em planilhas à mão e **não quer pagar para manter o sistema**. O levantamento inicial previa uma aplicação web usada no celular e no computador.

O custo de manutenção não vem de ser web ou aplicativo, e sim de **os mesmos dados precisarem estar em mais de um aparelho**, o que exige um servidor ou serviço de nuvem.

## Opções consideradas

| Opção | Celular | Computador | Custo | Ponto fraco |
| --- | --- | --- | --- | --- |
| App Android offline (SQLite local) | Sim | Não | Zero (APK direto) | Perder o celular sem backup perde tudo |
| **Programa desktop local (Python + SQLite)** | Não | Sim | Zero | Não usa na rua |
| Web app em hospedagem gratuita | Sim | Sim | Zero, com limites | Depende do plano grátis continuar existindo |

## Decisão

Programa **desktop local**, em Python com Tkinter e SQLite, porque:

1. custo zero e sem dependência de internet ou de terceiros;
2. o PDF para imprimir e arquivar em pastas é o principal relatório pedido, e isso é natural no computador;
3. Python e SQLite já fazem parte da formação do desenvolvedor, o que reduz o risco do projeto;
4. as regras ficam em `services/`, sem Tkinter, então a interface pode ser trocada depois.

## Consequências

- Sem uso no celular nesta versão. Registrado em "Fora do escopo" nos requisitos.
- O backup passa a ser responsabilidade do próprio computador: o programa copia o banco a cada abertura (RNF05), mas o vendedor precisa levar uma cópia para fora do computador.
- Quando o celular virar requisito, as opções são: (a) API sobre `services/` com banco compartilhado; (b) sincronização do arquivo `.db` por pasta na nuvem, aceitável apenas com **um aparelho escrevendo por vez**.
