# Sistema Marta

Programa de computador para um pequeno revendedor de roupas controlar **clientes, estoque, vendas (inclusive fiado), gastos e lucro do mês**, no lugar das planilhas feitas à mão. Gera relatórios em **PDF** prontos para imprimir e arquivar.

Funciona **100% no computador do vendedor**: sem internet, sem servidor e sem mensalidade. Os dados ficam num único arquivo SQLite.

## O que ele faz

| Aba | Para que serve |
| --- | --- |
| Painel | Receita, gastos e lucro do mês; fiado a receber; produtos para repor |
| Vendas | Pedido com vários produtos, desconto, à vista ou fiado; cancelamento devolve o estoque |
| Clientes | Nome, telefone, endereço e tamanhos de roupa; ficha com histórico e saldo devedor |
| Produtos e estoque | Cadastro, entrada de compra, ajuste com motivo, histórico de movimentações |
| Fiado | Quem está devendo, pagamentos parciais ou totais |
| Gastos | Mercadoria, embalagem, material de escritório, combustível e categorias próprias |
| Relatórios | Resumo mensal, vendas, gastos, estoque e devedores em PDF A4 |

## Como rodar

Precisa de **Python 3.10 ou mais novo** com Tkinter (já vem no Python para Windows e macOS; no Linux: `sudo apt install python3-tk`).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -e .
python -m marta            # ou simplesmente: sistema-marta
```

Para experimentar com dados fictícios sem mexer nos dados reais:

```bash
MARTA_PASTA_DADOS=./demo python -m marta.exemplo ./demo/marta.db   # cria o banco de exemplo
MARTA_PASTA_DADOS=./demo python -m marta                           # abre o programa nele
```

### Onde ficam os dados

Em `~/SistemaMarta` (no Windows: `C:\Users\<nome>\SistemaMarta`), ou na pasta indicada pela variável `MARTA_PASTA_DADOS`:

```
SistemaMarta/
├── marta.db         o banco de dados (todas as informações)
├── backups/         cópia automática a cada abertura (guarda as 30 mais recentes)
└── relatorios/      os PDFs gerados
```

**Backup:** o programa copia o banco toda vez que abre, mas essas cópias estão no mesmo computador. Copie a pasta `SistemaMarta` de vez em quando para um pendrive ou para a nuvem.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest                      # regras de negócio, PDFs e interface (a interface precisa de tela;
                            # em servidor sem tela: xvfb-run pytest)
```

### Organização

```
src/marta/
├── schema.sql        tabelas, restrições e a view de totais das vendas
├── banco.py          conexão, transações atômicas, backup
├── formatos.py       reais ↔ centavos, datas dd/mm/aaaa ↔ ISO
├── erros.py          exceções de domínio, com mensagens para o vendedor
├── services/         regras de negócio (clientes, produtos/estoque, vendas/fiado, gastos, relatórios)
├── relatorios/       geração dos PDFs (reportlab)
└── ui/               telas Tkinter, sem regra de negócio
tests/                pytest, um arquivo por área
docs/                 arquitetura, decisões (ADR) e rastreabilidade
```

A regra de dependência é de cima para baixo: `ui → services → banco`. A interface nunca escreve SQL e os serviços nunca importam Tkinter, o que permite testar as regras sem abrir janela e, no futuro, trocar a interface (celular, web) reaproveitando `services`.

Mais detalhes em [`docs/arquitetura.md`](docs/arquitetura.md), nas decisões em [`docs/adr/`](docs/adr) e no mapa requisito → código → teste em [`docs/rastreabilidade.md`](docs/rastreabilidade.md).

## Roadmap

- [x] Versão 0.1: MVP desktop local com todos os requisitos Must e Should
- [ ] Importar planilhas antigas (CSV)
- [ ] Empacotar como executável (`.exe`) com PyInstaller, para instalar sem Python
- [ ] Melhoria futura: acesso pelo celular e sincronização entre aparelhos (ver ADR 0001)
