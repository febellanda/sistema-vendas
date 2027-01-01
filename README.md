# Sistema Vendas

Programa de computador para um pequeno revendedor de roupas controlar **clientes, estoque, vendas (inclusive fiado), gastos e lucro do mês**, no lugar das planilhas feitas à mão. Gera relatórios em **PDF** prontos para imprimir e arquivar.

Funciona **100% no computador do vendedor**: sem internet, sem servidor e sem mensalidade. Os dados ficam num único arquivo SQLite.

## O que ele faz

| Aba | Para que serve |
| --- | --- |
| Painel | Receita, gastos e lucro do mês; fiado a receber; produtos para repor |
| Vendas | Pedido com vários produtos, desconto, à vista ou fiado; cancelamento devolve o estoque |
| Clientes | Nome, telefone, endereço e tamanhos de roupa; ficha com histórico e saldo devedor |
| Cadastrar produto | Formulário direto na aba para cadastrar produtos em sequência |
| Produtos e estoque | Cadastro, entrada de compra, ajuste com motivo, histórico de movimentações |
| Fiado | Quem está devendo, pagamentos parciais ou totais |
| Gastos | Mercadoria, embalagem, material de escritório, combustível e categorias próprias |
| Relatórios | Resumo mensal, vendas, gastos, estoque e devedores em PDF A4 |

## Instalar no Windows (para quem só quer usar)

1. Abra a página de [Releases](../../releases/latest) e baixe o **`SistemaVendas.exe`**.
2. Dê dois cliques. Não precisa instalar Python nem mais nada.
3. Na primeira vez o Windows pode mostrar **"O Windows protegeu o computador"** (SmartScreen). Isso acontece com qualquer programa novo que não tem assinatura digital paga. Clique em **Mais informações → Executar assim mesmo**.

Os dados ficam em `C:\Users\<seu nome>\SistemaVendas` (quem usava a versão anterior continua na pasta `SistemaMarta`). Para desinstalar, apague o `.exe` (e, se quiser apagar os dados, essa pasta).

## Como rodar a partir do código

Precisa de **Python 3.10 ou mais novo** com Tkinter (já vem no Python para Windows e macOS; no Linux: `sudo apt install python3-tk`).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -e .
python -m sistema_vendas            # ou simplesmente: sistema-vendas
```

Para experimentar com dados fictícios sem mexer nos dados reais:

```bash
SISTEMA_VENDAS_PASTA_DADOS=./demo python -m sistema_vendas.exemplo ./demo/vendas.db   # cria o banco de exemplo
SISTEMA_VENDAS_PASTA_DADOS=./demo python -m sistema_vendas                           # abre o programa nele
```

### Onde ficam os dados

Em `~/SistemaVendas` (no Windows: `C:\Users\<nome>\SistemaVendas`), ou na pasta indicada pela variável `SISTEMA_VENDAS_PASTA_DADOS`:

```
SistemaVendas/
├── vendas.db         o banco de dados (todas as informações)
├── backups/         cópia automática a cada abertura (guarda as 30 mais recentes)
├── logs/            detalhe dos erros (envie o sistema.log ao pedir ajuda)
└── relatorios/      os PDFs gerados
```

**Backup:** o programa copia o banco toda vez que abre, mas essas cópias estão no mesmo computador. Copie a pasta `SistemaVendas` de vez em quando para um pendrive ou para a nuvem.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest                      # regras de negócio, PDFs e interface (a interface precisa de tela;
                            # em servidor sem tela: xvfb-run pytest)
```

### Gerar o .exe

O `.exe` só pode ser gerado num Windows, e isso é feito automaticamente pelo GitHub (`.github/workflows/build-exe.yml`):

1. Abra a aba **Actions** do repositório e escolha **Gerar executável (Windows)**.
2. Clique em **Run workflow**, digite a versão (ex.: `v0.1.0`) e confirme.
3. Em poucos minutos o `SistemaVendas.exe` aparece na página de **Releases**, pronto para baixar.

Sem preencher a versão, o workflow só gera o arquivo, que fica em "Artifacts" da execução. Também dispara sozinho ao enviar uma tag (`git tag v0.1.0 && git push origin v0.1.0`).

O workflow roda os testes, gera o executável com PyInstaller (`packaging/sistema_vendas.spec`) e depois **executa o próprio `.exe` com `--verificar`**, um autoteste que confere banco, regras, PDF e Tkinter *dentro do executável*. Se algo embutido faltar, o build falha antes de publicar.

Para gerar localmente no Windows: `pip install -r requirements-dev.txt pyinstaller` e depois `set PYTHONPATH=src` seguido de `python -m PyInstaller packaging/sistema_vendas.spec --noconfirm` (o resultado fica em `dist/`).

### Organização

```
src/sistema_vendas/
├── migracoes/         scripts SQL numerados: tabelas, restrições e view de totais
├── banco.py          conexão, transações atômicas, backup
├── formatos.py       reais ↔ centavos, datas dd/mm/aaaa ↔ ISO
├── erros.py          exceções de domínio, com mensagens para o vendedor
├── services/         regras de negócio (clientes, produtos/estoque, vendas/fiado, gastos, relatórios)
├── relatorios/       geração dos PDFs (reportlab)
└── ui/               telas Tkinter, sem regra de negócio
tests/                pytest, um arquivo por área
packaging/            receita do PyInstaller para o .exe
.github/workflows/    testes a cada envio e geração do .exe
docs/                 arquitetura, decisões (ADR) e rastreabilidade
```

A regra de dependência é de cima para baixo: `ui → services → banco`. A interface nunca escreve SQL e os serviços nunca importam Tkinter, o que permite testar as regras sem abrir janela e, no futuro, trocar a interface (celular, web) reaproveitando `services`.

Mais detalhes em [`docs/arquitetura.md`](docs/arquitetura.md), nas decisões em [`docs/adr/`](docs/adr) e no mapa requisito → código → teste em [`docs/rastreabilidade.md`](docs/rastreabilidade.md).

## Roadmap

- [x] Versão 0.1: MVP desktop local com todos os requisitos Must e Should
- [ ] Importar planilhas antigas (CSV)
- [x] Empacotar como executável (`.exe`) com PyInstaller, para usar sem instalar Python
- [ ] Melhoria futura: acesso pelo celular e sincronização entre aparelhos (ver ADR 0001)
