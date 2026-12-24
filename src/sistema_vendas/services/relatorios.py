"""Consolidação dos números para o painel e os relatórios (RF22, RF23, RN08 a RN10)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from sistema_vendas.formatos import limites_do_mes
from sistema_vendas.services.gastos import GastoService
from sistema_vendas.services.vendas import VendaService


@dataclass(frozen=True)
class ResumoMensal:
    ano: int
    mes: int
    receita_centavos: int
    gastos_centavos: int
    quantidade_vendas: int
    recebido_fiado_centavos: int
    a_receber_total_centavos: int
    gastos_por_categoria: list[tuple[str, int]]
    produtos_mais_vendidos: list[tuple[str, int, int]]  # (produto, quantidade, total em centavos)

    @property
    def lucro_centavos(self) -> int:
        """RN10: lucro do mês = receita do mês − gastos do mês."""
        return self.receita_centavos - self.gastos_centavos


@dataclass(frozen=True)
class LucroDoMes:
    ano: int
    mes: int
    receita_centavos: int
    gastos_centavos: int

    @property
    def lucro_centavos(self) -> int:
        return self.receita_centavos - self.gastos_centavos


class RelatorioService:
    def __init__(self, con: sqlite3.Connection) -> None:
        self._con = con
        self._vendas = VendaService(con)
        self._gastos = GastoService(con)

    def resumo_mensal(self, ano: int, mes: int) -> ResumoMensal:
        inicio, fim = limites_do_mes(ano, mes)
        quantidade = self._con.execute(
            "SELECT COUNT(*) FROM vendas WHERE status = 'confirmada' AND data BETWEEN ? AND ?",
            (inicio, fim),
        ).fetchone()[0]
        recebido = self._con.execute(
            """
            SELECT COALESCE(SUM(p.valor_centavos), 0)
            FROM pagamentos p JOIN vendas v ON v.id = p.venda_id
            WHERE v.status = 'confirmada' AND p.data BETWEEN ? AND ?
            """,
            (inicio, fim),
        ).fetchone()[0]
        a_receber = sum(d.saldo_centavos for d in self._vendas.devedores())
        return ResumoMensal(
            ano=ano,
            mes=mes,
            receita_centavos=self._vendas.receita(inicio, fim),
            gastos_centavos=self._gastos.total(inicio, fim),
            quantidade_vendas=quantidade,
            recebido_fiado_centavos=recebido,
            a_receber_total_centavos=a_receber,
            gastos_por_categoria=self._gastos.total_por_categoria(inicio, fim),
            produtos_mais_vendidos=self.produtos_mais_vendidos(inicio, fim),
        )

    def lucro_por_mes(self, ano: int) -> list[LucroDoMes]:
        """Receita, gastos e lucro de cada mês do ano, para comparação."""
        resultado = []
        for mes in range(1, 13):
            inicio, fim = limites_do_mes(ano, mes)
            resultado.append(
                LucroDoMes(ano, mes, self._vendas.receita(inicio, fim), self._gastos.total(inicio, fim))
            )
        return resultado

    def produtos_mais_vendidos(self, inicio: str, fim: str, limite: int = 10) -> list[tuple[str, int, int]]:
        linhas = self._con.execute(
            """
            SELECT p.nome
                   || CASE WHEN p.tamanho <> '' OR p.cor <> ''
                           THEN ' (' || trim(p.tamanho || ', ' || p.cor, ', ') || ')' ELSE '' END AS produto,
                   SUM(i.quantidade) AS quantidade,
                   SUM(i.quantidade * i.preco_unitario_centavos) AS total
            FROM itens_venda i
            JOIN vendas v ON v.id = i.venda_id
            JOIN produtos p ON p.id = i.produto_id
            WHERE v.status = 'confirmada' AND v.data BETWEEN ? AND ?
            GROUP BY i.produto_id
            ORDER BY quantidade DESC, total DESC
            LIMIT ?
            """,
            (inicio, fim, limite),
        )
        return [(l["produto"], l["quantidade"], l["total"]) for l in linhas]
