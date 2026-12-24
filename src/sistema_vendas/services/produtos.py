"""Produtos e estoque (RF05 a RF12, RN02, RN11, RN12)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from sistema_vendas.banco import transacao
from sistema_vendas.erros import EstoqueInsuficienteError, NaoEncontradoError, ValidacaoError
from sistema_vendas.formatos import validar_data_iso
from sistema_vendas.services.gastos import CATEGORIA_MERCADORIA, GastoService


@dataclass(frozen=True)
class Produto:
    id: int
    nome: str
    categoria: str
    tamanho: str
    cor: str
    preco_custo_centavos: int
    preco_venda_centavos: int
    estoque_atual: int
    estoque_minimo: int
    ativo: bool

    @property
    def descricao(self) -> str:
        """Nome completo para listas: "Blusa básica (M, Preta)"."""
        detalhes = ", ".join(p for p in (self.tamanho, self.cor) if p)
        return f"{self.nome} ({detalhes})" if detalhes else self.nome

    @property
    def abaixo_do_minimo(self) -> bool:
        return self.estoque_atual <= self.estoque_minimo

    @classmethod
    def da_linha(cls, linha: sqlite3.Row) -> Produto:
        dados = dict(linha)
        dados["ativo"] = bool(dados["ativo"])
        return cls(**dados)


@dataclass(frozen=True)
class MovimentoEstoque:
    id: int
    produto_id: int
    data: str
    tipo: str
    quantidade: int
    origem: str
    venda_id: int | None


def _validar_texto(nome: str) -> str:
    nome = (nome or "").strip()
    if not nome:
        raise ValidacaoError("O nome do produto é obrigatório.")
    return nome


def _validar_precos(preco_venda_centavos: int, preco_custo_centavos: int) -> None:
    if preco_venda_centavos < 0 or preco_custo_centavos < 0:
        raise ValidacaoError("Preços não podem ser negativos.")


def _validar_quantidade(quantidade: int, nome: str = "A quantidade") -> None:
    if not isinstance(quantidade, int) or quantidade <= 0:
        raise ValidacaoError(f"{nome} deve ser um número inteiro maior que zero.")


class ProdutoService:
    def __init__(self, con: sqlite3.Connection) -> None:
        self._con = con

    # ---- cadastro ------------------------------------------------------

    def cadastrar(
        self,
        nome: str,
        preco_venda_centavos: int,
        preco_custo_centavos: int = 0,
        categoria: str = "",
        tamanho: str = "",
        cor: str = "",
        estoque_minimo: int = 0,
    ) -> int:
        _validar_precos(preco_venda_centavos, preco_custo_centavos)
        if estoque_minimo < 0:
            raise ValidacaoError("O estoque mínimo não pode ser negativo.")
        with transacao(self._con):
            cursor = self._con.execute(
                """
                INSERT INTO produtos (nome, categoria, tamanho, cor, preco_custo_centavos,
                                      preco_venda_centavos, estoque_minimo)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (_validar_texto(nome), categoria.strip(), tamanho.strip(), cor.strip(),
                 preco_custo_centavos, preco_venda_centavos, estoque_minimo),
            )
        return cursor.lastrowid

    def atualizar(
        self,
        produto_id: int,
        nome: str,
        preco_venda_centavos: int,
        preco_custo_centavos: int = 0,
        categoria: str = "",
        tamanho: str = "",
        cor: str = "",
        estoque_minimo: int = 0,
    ) -> None:
        """Atualiza o cadastro. O estoque só muda por movimentações (RN12).

        Mudar o preço aqui não afeta vendas já feitas (RN03).
        """
        self.obter(produto_id)
        _validar_precos(preco_venda_centavos, preco_custo_centavos)
        if estoque_minimo < 0:
            raise ValidacaoError("O estoque mínimo não pode ser negativo.")
        with transacao(self._con):
            self._con.execute(
                """
                UPDATE produtos SET nome = ?, categoria = ?, tamanho = ?, cor = ?,
                       preco_custo_centavos = ?, preco_venda_centavos = ?, estoque_minimo = ?
                WHERE id = ?
                """,
                (_validar_texto(nome), categoria.strip(), tamanho.strip(), cor.strip(),
                 preco_custo_centavos, preco_venda_centavos, estoque_minimo, produto_id),
            )

    def inativar(self, produto_id: int) -> None:
        """RN11: produto com histórico nunca é excluído, só inativado."""
        self.obter(produto_id)
        with transacao(self._con):
            self._con.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))

    def reativar(self, produto_id: int) -> None:
        self.obter(produto_id)
        with transacao(self._con):
            self._con.execute("UPDATE produtos SET ativo = 1 WHERE id = ?", (produto_id,))

    def obter(self, produto_id: int) -> Produto:
        linha = self._con.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        if linha is None:
            raise NaoEncontradoError(f"Produto {produto_id} não encontrado.")
        return Produto.da_linha(linha)

    def listar(self, termo: str = "", incluir_inativos: bool = False) -> list[Produto]:
        sql = "SELECT * FROM produtos WHERE 1 = 1"
        parametros: list[object] = []
        termo = termo.strip()
        if termo:
            sql += " AND (nome LIKE ? OR categoria LIKE ? OR cor LIKE ? OR tamanho LIKE ?)"
            parametros += [f"%{termo}%"] * 4
        if not incluir_inativos:
            sql += " AND ativo = 1"
        sql += " ORDER BY nome COLLATE NOCASE, tamanho, cor"
        return [Produto.da_linha(l) for l in self._con.execute(sql, parametros)]

    def abaixo_do_minimo(self) -> list[Produto]:
        """RF11: produtos ativos com estoque igual ou abaixo do mínimo definido."""
        linhas = self._con.execute(
            """
            SELECT * FROM produtos
            WHERE ativo = 1 AND estoque_minimo > 0 AND estoque_atual <= estoque_minimo
            ORDER BY estoque_atual, nome COLLATE NOCASE
            """
        )
        return [Produto.da_linha(l) for l in linhas]

    # ---- estoque -------------------------------------------------------

    def registrar_entrada(
        self,
        produto_id: int,
        quantidade: int,
        custo_unitario_centavos: int | None = None,
        data: str | None = None,
        lancar_gasto: bool = True,
    ) -> int:
        """RF07: entrada de mercadoria comprada.

        Com `lancar_gasto=True`, o custo total vira um gasto da categoria
        "Mercadoria" na mesma transação, para entrar no lucro do mês.
        Informar o custo unitário também atualiza o preço de custo do produto.
        """
        _validar_quantidade(quantidade)
        produto = self.obter(produto_id)
        data = validar_data_iso(data)
        custo = produto.preco_custo_centavos if custo_unitario_centavos is None else custo_unitario_centavos
        if custo < 0:
            raise ValidacaoError("O custo não pode ser negativo.")

        with transacao(self._con):
            movimento_id = self.movimentar(produto_id, quantidade, "entrada", "Compra de mercadoria", data)
            if custo_unitario_centavos is not None:
                self._con.execute(
                    "UPDATE produtos SET preco_custo_centavos = ? WHERE id = ?", (custo, produto_id)
                )
            if lancar_gasto and custo * quantidade > 0:
                gastos = GastoService(self._con)
                gastos.registrar(
                    gastos.id_categoria(CATEGORIA_MERCADORIA),
                    custo * quantidade,
                    f"Compra: {quantidade} x {produto.descricao}",
                    data,
                )
        return movimento_id

    def ajustar(self, produto_id: int, nova_quantidade: int, motivo: str, data: str | None = None) -> int | None:
        """RF10: corrige o estoque para a quantidade contada, registrando o motivo."""
        motivo = (motivo or "").strip()
        if not motivo:
            raise ValidacaoError("Informe o motivo do ajuste (perda, defeito, contagem...).")
        if not isinstance(nova_quantidade, int) or nova_quantidade < 0:
            raise ValidacaoError("A nova quantidade deve ser um número inteiro maior ou igual a zero.")
        diferenca = nova_quantidade - self.obter(produto_id).estoque_atual
        if diferenca == 0:
            return None
        with transacao(self._con):
            return self.movimentar(produto_id, diferenca, "ajuste", motivo, validar_data_iso(data))

    def movimentar(
        self,
        produto_id: int,
        quantidade: int,
        tipo: str,
        origem: str,
        data: str,
        venda_id: int | None = None,
    ) -> int:
        """Aplica uma movimentação e grava seu histórico (RN12). Uso interno dos serviços.

        A atualização só acontece se o estoque continuar >= 0 (RN02).
        Deve ser chamada dentro de uma transação.
        """
        cursor = self._con.execute(
            "UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ? AND estoque_atual + ? >= 0",
            (quantidade, produto_id, quantidade),
        )
        if cursor.rowcount == 0:
            produto = self.obter(produto_id)
            raise EstoqueInsuficienteError(
                f"Estoque insuficiente de '{produto.descricao}': "
                f"disponível {produto.estoque_atual}, necessário {-quantidade}."
            )
        cursor = self._con.execute(
            """
            INSERT INTO movimentos_estoque (produto_id, data, tipo, quantidade, origem, venda_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (produto_id, data, tipo, quantidade, origem, venda_id),
        )
        return cursor.lastrowid

    def movimentacoes(self, produto_id: int) -> list[MovimentoEstoque]:
        """RF12: histórico do produto, do mais recente para o mais antigo."""
        self.obter(produto_id)
        linhas = self._con.execute(
            "SELECT * FROM movimentos_estoque WHERE produto_id = ? ORDER BY data DESC, id DESC",
            (produto_id,),
        )
        return [MovimentoEstoque(**dict(l)) for l in linhas]
