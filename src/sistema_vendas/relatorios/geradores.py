"""Um gerador por relatório: busca os dados nos serviços e descreve o PDF."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from sistema_vendas.formatos import formatar_reais as rs
from sistema_vendas.formatos import iso_para_data_br as br
from sistema_vendas.formatos import hoje_iso, limites_do_mes, nome_mes
from sistema_vendas.relatorios.pdf import Destaques, Secao, Tabela, Texto, gerar_pdf
from sistema_vendas.services import GastoService, ProdutoService, RelatorioService, VendaService

TIPO_VENDA = {"avista": "À vista", "fiado": "Fiado"}


def _periodo(inicio: str, fim: str) -> str:
    return f"Período: {br(inicio)} a {br(fim)}"


def pdf_resumo_mensal(con: sqlite3.Connection, ano: int, mes: int, caminho: str | Path) -> Path:
    resumo = RelatorioService(con).resumo_mensal(ano, mes)
    inicio, fim = limites_do_mes(ano, mes)
    blocos = [
        Destaques([
            ("Receita do mês", rs(resumo.receita_centavos)),
            ("Gastos do mês", rs(resumo.gastos_centavos)),
            ("Lucro do mês", rs(resumo.lucro_centavos)),
        ]),
        Destaques([
            ("Vendas confirmadas", str(resumo.quantidade_vendas)),
            ("Recebido de fiado no mês", rs(resumo.recebido_fiado_centavos)),
            ("Total a receber hoje", rs(resumo.a_receber_total_centavos)),
        ]),
        Texto("Lucro = receita das vendas confirmadas no mês (incluindo as fiado) menos todos os gastos do mês."),
        Secao("Gastos por categoria"),
        Tabela(
            ["Categoria", "Valor"],
            [[nome, rs(valor)] for nome, valor in resumo.gastos_por_categoria],
            direita={1}, larguras=[0.7, 0.3],
            total=["Total", rs(resumo.gastos_centavos)] if resumo.gastos_por_categoria else None,
        ),
        Secao("Produtos mais vendidos"),
        Tabela(
            ["Produto", "Quantidade", "Total vendido"],
            [[nome, str(qtd), rs(total)] for nome, qtd, total in resumo.produtos_mais_vendidos],
            direita={1, 2}, larguras=[0.6, 0.15, 0.25],
        ),
    ]
    return gerar_pdf(caminho, f"Resumo de {nome_mes(mes)} de {ano}", _periodo(inicio, fim), blocos)


def pdf_vendas(con: sqlite3.Connection, inicio: str, fim: str, caminho: str | Path) -> Path:
    vendas = VendaService(con).listar(inicio, fim)
    confirmadas = [v for v in vendas if v.status == "confirmada"]
    linhas = [
        [str(v.id), br(v.data), v.cliente_nome, TIPO_VENDA[v.tipo], v.situacao,
         rs(v.total_centavos), rs(v.saldo_centavos)]
        for v in sorted(vendas, key=lambda v: (v.data, v.id))
    ]
    blocos = [
        Destaques([
            ("Vendas confirmadas", str(len(confirmadas))),
            ("Total vendido", rs(sum(v.total_centavos for v in confirmadas))),
            ("Em aberto (fiado)", rs(sum(v.saldo_centavos for v in confirmadas))),
        ]),
        Secao("Vendas do período"),
        Tabela(
            ["Nº", "Data", "Cliente", "Tipo", "Situação", "Total", "Saldo"],
            linhas, direita={0, 5, 6}, larguras=[0.07, 0.13, 0.28, 0.1, 0.13, 0.15, 0.14],
        ),
        Texto("Vendas canceladas aparecem na lista, mas não entram nos totais."),
    ]
    return gerar_pdf(caminho, "Relatório de vendas", _periodo(inicio, fim), blocos)


def pdf_estoque(con: sqlite3.Connection, caminho: str | Path) -> Path:
    produtos = ProdutoService(con).listar()
    linhas = [
        [p.descricao, p.categoria, str(p.estoque_atual), str(p.estoque_minimo),
         rs(p.preco_custo_centavos), rs(p.preco_venda_centavos), rs(p.preco_custo_centavos * p.estoque_atual)]
        for p in produtos
    ]
    total_pecas = sum(p.estoque_atual for p in produtos)
    total_custo = sum(p.preco_custo_centavos * p.estoque_atual for p in produtos)
    repor = [p for p in produtos if p.estoque_minimo > 0 and p.abaixo_do_minimo]
    blocos = [
        Destaques([
            ("Produtos ativos", str(len(produtos))),
            ("Peças em estoque", str(total_pecas)),
            ("Valor de custo do estoque", rs(total_custo)),
        ]),
        Secao("Estoque atual"),
        Tabela(
            ["Produto", "Categoria", "Qtd.", "Mín.", "Custo", "Venda", "Valor em estoque"],
            linhas, direita={2, 3, 4, 5, 6}, larguras=[0.27, 0.15, 0.07, 0.07, 0.13, 0.13, 0.18],
            total=["Total", "", str(total_pecas), "", "", "", rs(total_custo)] if produtos else None,
            vazio="Nenhum produto cadastrado.",
        ),
        Secao("Produtos para repor"),
        Tabela(
            ["Produto", "Em estoque", "Mínimo"],
            [[p.descricao, str(p.estoque_atual), str(p.estoque_minimo)] for p in repor],
            direita={1, 2}, larguras=[0.6, 0.2, 0.2], vazio="Nenhum produto abaixo do estoque mínimo.",
        ),
    ]
    return gerar_pdf(caminho, "Relatório de estoque", f"Posição em {br(hoje_iso())}", blocos)


def pdf_devedores(con: sqlite3.Connection, caminho: str | Path) -> Path:
    servico = VendaService(con)
    devedores = servico.devedores()
    total = sum(d.saldo_centavos for d in devedores)
    blocos: list = [
        Destaques([("Clientes devendo", str(len(devedores))), ("Total a receber", rs(total))]),
        Secao("Clientes com saldo devedor"),
        Tabela(
            ["Cliente", "Telefone", "Em aberto", "Desde", "Saldo"],
            [[d.nome, d.telefone, str(d.vendas_em_aberto), br(d.venda_mais_antiga), rs(d.saldo_centavos)]
             for d in devedores],
            direita={2, 4}, larguras=[0.32, 0.2, 0.16, 0.14, 0.18],
            total=["Total", "", "", "", rs(total)] if devedores else None,
            vazio="Nenhum cliente com saldo devedor.",
        ),
    ]
    if devedores:
        blocos.append(Secao("Vendas em aberto"))
        abertas = sorted(servico.listar(somente_em_aberto=True), key=lambda v: (v.cliente_nome.lower(), v.data))
        blocos.append(Tabela(
            ["Nº", "Data", "Cliente", "Total", "Pago", "Saldo"],
            [[str(v.id), br(v.data), v.cliente_nome, rs(v.total_centavos), rs(v.pago_centavos), rs(v.saldo_centavos)]
             for v in abertas],
            direita={0, 3, 4, 5}, larguras=[0.08, 0.14, 0.3, 0.16, 0.16, 0.16],
        ))
    return gerar_pdf(caminho, "Relatório de devedores", f"Posição em {br(hoje_iso())}", blocos)


def pdf_gastos(con: sqlite3.Connection, inicio: str, fim: str, caminho: str | Path) -> Path:
    servico = GastoService(con)
    gastos = servico.listar(inicio, fim)
    por_categoria = servico.total_por_categoria(inicio, fim)
    total = sum(g.valor_centavos for g in gastos)
    blocos = [
        Destaques([("Lançamentos", str(len(gastos))), ("Total de gastos", rs(total))]),
        Secao("Gastos por categoria"),
        Tabela(["Categoria", "Valor"], [[n, rs(v)] for n, v in por_categoria], direita={1}, larguras=[0.7, 0.3],
               total=["Total", rs(total)] if gastos else None),
        Secao("Lançamentos"),
        Tabela(
            ["Data", "Categoria", "Descrição", "Valor"],
            [[br(g.data), g.categoria, g.descricao, rs(g.valor_centavos)] for g in reversed(gastos)],
            direita={3}, larguras=[0.14, 0.22, 0.44, 0.2],
        ),
    ]
    return gerar_pdf(caminho, "Relatório de gastos", _periodo(inicio, fim), blocos)
