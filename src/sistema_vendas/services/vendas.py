"""Vendas, fiado e pagamentos (RF08, RF09, RF13 a RF19, RN01 a RN07)."""

from __future__ import annotations

import sqlite3
from collections import OrderedDict
from dataclasses import dataclass, field

from sistema_vendas.banco import transacao
from sistema_vendas.erros import NaoEncontradoError, RegraNegocioError, ValidacaoError
from sistema_vendas.formatos import validar_data_iso
from sistema_vendas.services.produtos import ProdutoService

TIPOS_VENDA = ("avista", "fiado")


@dataclass(frozen=True)
class ItemPedido:
    """Um item pedido pelo vendedor na tela, antes de virar venda."""

    produto_id: int
    quantidade: int


@dataclass(frozen=True)
class ItemVendido:
    produto_id: int
    produto: str
    quantidade: int
    preco_unitario_centavos: int

    @property
    def total_centavos(self) -> int:
        return self.quantidade * self.preco_unitario_centavos


@dataclass(frozen=True)
class Pagamento:
    id: int
    venda_id: int
    data: str
    valor_centavos: int


@dataclass(frozen=True)
class Venda:
    id: int
    cliente_id: int
    cliente_nome: str
    data: str
    tipo: str
    desconto_centavos: int
    status: str
    observacao: str
    subtotal_centavos: int
    total_centavos: int
    pago_centavos: int
    itens: list[ItemVendido] = field(default_factory=list)
    pagamentos: list[Pagamento] = field(default_factory=list)

    @property
    def saldo_centavos(self) -> int:
        """RN06: total − pagamentos, só para venda fiado confirmada; nunca negativo."""
        if self.tipo != "fiado" or self.status != "confirmada":
            return 0
        return max(self.total_centavos - self.pago_centavos, 0)

    @property
    def situacao(self) -> str:
        """RN07: "Em aberto" até o saldo zerar, depois "Quitada"."""
        if self.status == "cancelada":
            return "Cancelada"
        if self.tipo == "avista":
            return "Paga"
        return "Em aberto" if self.saldo_centavos > 0 else "Quitada"

    @classmethod
    def da_linha(cls, linha: sqlite3.Row) -> Venda:
        return cls(**dict(linha))


@dataclass(frozen=True)
class Devedor:
    cliente_id: int
    nome: str
    telefone: str
    saldo_centavos: int
    vendas_em_aberto: int
    venda_mais_antiga: str


class VendaService:
    def __init__(self, con: sqlite3.Connection) -> None:
        self._con = con
        self._produtos = ProdutoService(con)

    # ---- venda ---------------------------------------------------------

    def registrar(
        self,
        cliente_id: int,
        itens: list[ItemPedido],
        tipo: str = "avista",
        data: str | None = None,
        desconto_centavos: int = 0,
        observacao: str = "",
    ) -> int:
        """RF13: cria o pedido e baixa o estoque de todos os itens (RF08).

        RN01: se faltar estoque de qualquer item, nada é gravado.
        RN03: o preço de venda atual de cada produto fica congelado no item.
        """
        if tipo not in TIPOS_VENDA:
            raise ValidacaoError("Tipo de venda deve ser 'avista' ou 'fiado'.")
        if not itens:
            raise ValidacaoError("O pedido precisa ter pelo menos um produto.")
        if desconto_centavos < 0:
            raise ValidacaoError("O desconto não pode ser negativo.")
        data = validar_data_iso(data)

        cliente = self._con.execute("SELECT nome, ativo FROM clientes WHERE id = ?", (cliente_id,)).fetchone()
        if cliente is None:
            raise NaoEncontradoError(f"Cliente {cliente_id} não encontrado.")
        if not cliente["ativo"]:
            raise RegraNegocioError(f"O cliente '{cliente['nome']}' está inativo.")

        quantidades = self._juntar_itens(itens)
        produtos = {pid: self._produtos.obter(pid) for pid in quantidades}
        for produto in produtos.values():
            if not produto.ativo:
                raise RegraNegocioError(f"O produto '{produto.descricao}' está inativo.")

        subtotal = sum(produtos[pid].preco_venda_centavos * qtd for pid, qtd in quantidades.items())
        if desconto_centavos > subtotal:
            raise ValidacaoError("O desconto não pode ser maior que o valor dos produtos.")

        with transacao(self._con):
            venda_id = self._con.execute(
                """
                INSERT INTO vendas (cliente_id, data, tipo, desconto_centavos, observacao)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cliente_id, data, tipo, desconto_centavos, observacao.strip()),
            ).lastrowid
            for produto_id, quantidade in quantidades.items():
                self._con.execute(
                    """
                    INSERT INTO itens_venda (venda_id, produto_id, quantidade, preco_unitario_centavos)
                    VALUES (?, ?, ?, ?)
                    """,
                    (venda_id, produto_id, quantidade, produtos[produto_id].preco_venda_centavos),
                )
                self._produtos.movimentar(
                    produto_id, -quantidade, "venda", f"Venda nº {venda_id}", data, venda_id
                )
        return venda_id

    def cancelar(self, venda_id: int) -> None:
        """RF15: cancela a venda e devolve os itens ao estoque (RN04).

        RN05: venda fiado com pagamentos só é cancelada depois de estorná-los.
        """
        venda = self.obter(venda_id)
        if venda.status == "cancelada":
            raise RegraNegocioError("Esta venda já está cancelada.")
        if venda.pagamentos:
            raise RegraNegocioError(
                "Esta venda tem pagamentos registrados. Estorne os pagamentos antes de cancelar."
            )
        with transacao(self._con):
            self._con.execute("UPDATE vendas SET status = 'cancelada' WHERE id = ?", (venda_id,))
            for item in venda.itens:
                self._produtos.movimentar(
                    item.produto_id, item.quantidade, "devolucao",
                    f"Cancelamento da venda nº {venda_id}", validar_data_iso(None), venda_id,
                )

    # ---- fiado ---------------------------------------------------------

    def registrar_pagamento(self, venda_id: int, valor_centavos: int, data: str | None = None) -> int:
        """RF18: pagamento total ou parcial de uma venda fiado."""
        if valor_centavos <= 0:
            raise ValidacaoError("O valor do pagamento deve ser maior que zero.")
        venda = self.obter(venda_id)
        if venda.status == "cancelada":
            raise RegraNegocioError("Não é possível receber pagamento de uma venda cancelada.")
        if venda.tipo != "fiado":
            raise RegraNegocioError("Pagamentos só são registrados em vendas fiado; a venda à vista já está paga.")
        if valor_centavos > venda.saldo_centavos:
            raise RegraNegocioError("O pagamento é maior que o saldo devedor da venda.")  # RN06
        with transacao(self._con):
            return self._con.execute(
                "INSERT INTO pagamentos (venda_id, data, valor_centavos) VALUES (?, ?, ?)",
                (venda_id, validar_data_iso(data), valor_centavos),
            ).lastrowid

    def estornar_pagamento(self, pagamento_id: int) -> None:
        with transacao(self._con):
            cursor = self._con.execute("DELETE FROM pagamentos WHERE id = ?", (pagamento_id,))
        if cursor.rowcount == 0:
            raise NaoEncontradoError(f"Pagamento {pagamento_id} não encontrado.")

    def devedores(self) -> list[Devedor]:
        """RF19: clientes com saldo devedor, do maior para o menor saldo."""
        linhas = self._con.execute(
            """
            SELECT v.cliente_id, c.nome, c.telefone,
                   SUM(v.total_centavos - v.pago_centavos) AS saldo,
                   COUNT(*) AS vendas_em_aberto,
                   MIN(v.data) AS mais_antiga
            FROM v_vendas v JOIN clientes c ON c.id = v.cliente_id
            WHERE v.tipo = 'fiado' AND v.status = 'confirmada' AND v.total_centavos > v.pago_centavos
            GROUP BY v.cliente_id
            ORDER BY saldo DESC, c.nome COLLATE NOCASE
            """
        )
        return [
            Devedor(l["cliente_id"], l["nome"], l["telefone"], l["saldo"], l["vendas_em_aberto"], l["mais_antiga"])
            for l in linhas
        ]

    def saldo_cliente(self, cliente_id: int) -> int:
        return self._con.execute(
            """
            SELECT COALESCE(SUM(total_centavos - pago_centavos), 0) FROM v_vendas
            WHERE cliente_id = ? AND tipo = 'fiado' AND status = 'confirmada' AND total_centavos > pago_centavos
            """,
            (cliente_id,),
        ).fetchone()[0]

    # ---- consultas -----------------------------------------------------

    def obter(self, venda_id: int) -> Venda:
        linha = self._con.execute("SELECT * FROM v_vendas WHERE id = ?", (venda_id,)).fetchone()
        if linha is None:
            raise NaoEncontradoError(f"Venda {venda_id} não encontrada.")
        itens = [
            ItemVendido(l["produto_id"], l["produto"], l["quantidade"], l["preco_unitario_centavos"])
            for l in self._con.execute(
                """
                SELECT i.produto_id, p.nome
                       || CASE WHEN p.tamanho <> '' OR p.cor <> ''
                               THEN ' (' || trim(p.tamanho || ', ' || p.cor, ', ') || ')' ELSE '' END AS produto,
                       i.quantidade, i.preco_unitario_centavos
                FROM itens_venda i JOIN produtos p ON p.id = i.produto_id
                WHERE i.venda_id = ? ORDER BY i.id
                """,
                (venda_id,),
            )
        ]
        pagamentos = [
            Pagamento(**dict(l))
            for l in self._con.execute(
                "SELECT id, venda_id, data, valor_centavos FROM pagamentos WHERE venda_id = ? ORDER BY data, id",
                (venda_id,),
            )
        ]
        return Venda(**dict(linha), itens=itens, pagamentos=pagamentos)

    def listar(
        self,
        inicio: str | None = None,
        fim: str | None = None,
        cliente_id: int | None = None,
        incluir_canceladas: bool = True,
        somente_em_aberto: bool = False,
    ) -> list[Venda]:
        """RF16: vendas filtradas por período e/ou cliente, mais recentes primeiro."""
        sql = "SELECT * FROM v_vendas WHERE 1 = 1"
        parametros: list[object] = []
        if inicio:
            sql += " AND data >= ?"
            parametros.append(inicio)
        if fim:
            sql += " AND data <= ?"
            parametros.append(fim)
        if cliente_id is not None:
            sql += " AND cliente_id = ?"
            parametros.append(cliente_id)
        if not incluir_canceladas:
            sql += " AND status = 'confirmada'"
        if somente_em_aberto:
            sql += " AND tipo = 'fiado' AND status = 'confirmada' AND total_centavos > pago_centavos"
        sql += " ORDER BY data DESC, id DESC"
        return [Venda.da_linha(l) for l in self._con.execute(sql, parametros)]

    def receita(self, inicio: str, fim: str) -> int:
        """RN08: soma das vendas confirmadas no período (competência), incluindo as fiado."""
        return self._con.execute(
            "SELECT COALESCE(SUM(total_centavos), 0) FROM v_vendas WHERE status = 'confirmada' AND data BETWEEN ? AND ?",
            (inicio, fim),
        ).fetchone()[0]

    @staticmethod
    def _juntar_itens(itens: list[ItemPedido]) -> OrderedDict[int, int]:
        """Soma quantidades do mesmo produto adicionado duas vezes ao pedido."""
        quantidades: OrderedDict[int, int] = OrderedDict()
        for item in itens:
            if not isinstance(item.quantidade, int) or item.quantidade <= 0:
                raise ValidacaoError("A quantidade de cada produto deve ser um inteiro maior que zero.")
            quantidades[item.produto_id] = quantidades.get(item.produto_id, 0) + item.quantidade
        return quantidades
