"""Gastos e suas categorias (RF20, RF21, RN09)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from sistema_vendas.banco import transacao
from sistema_vendas.erros import NaoEncontradoError, RegraNegocioError, ValidacaoError
from sistema_vendas.formatos import validar_data_iso

CATEGORIA_MERCADORIA = "Mercadoria"


@dataclass(frozen=True)
class CategoriaGasto:
    id: int
    nome: str


@dataclass(frozen=True)
class Gasto:
    id: int
    categoria_id: int
    categoria: str
    data: str
    descricao: str
    valor_centavos: int


class GastoService:
    def __init__(self, con: sqlite3.Connection) -> None:
        self._con = con

    # ---- categorias ----------------------------------------------------

    def categorias(self) -> list[CategoriaGasto]:
        linhas = self._con.execute("SELECT id, nome FROM categorias_gasto ORDER BY nome COLLATE NOCASE")
        return [CategoriaGasto(l["id"], l["nome"]) for l in linhas]

    def criar_categoria(self, nome: str) -> int:
        nome = (nome or "").strip()
        if not nome:
            raise ValidacaoError("O nome da categoria é obrigatório.")
        try:
            with transacao(self._con):
                cursor = self._con.execute("INSERT INTO categorias_gasto (nome) VALUES (?)", (nome,))
        except sqlite3.IntegrityError:
            raise RegraNegocioError(f"Já existe a categoria '{nome}'.") from None
        return cursor.lastrowid

    def renomear_categoria(self, categoria_id: int, nome: str) -> None:
        nome = (nome or "").strip()
        if not nome:
            raise ValidacaoError("O nome da categoria é obrigatório.")
        self._categoria(categoria_id)
        try:
            with transacao(self._con):
                self._con.execute("UPDATE categorias_gasto SET nome = ? WHERE id = ?", (nome, categoria_id))
        except sqlite3.IntegrityError:
            raise RegraNegocioError(f"Já existe a categoria '{nome}'.") from None

    def excluir_categoria(self, categoria_id: int) -> None:
        self._categoria(categoria_id)
        em_uso = self._con.execute(
            "SELECT COUNT(*) FROM gastos WHERE categoria_id = ?", (categoria_id,)
        ).fetchone()[0]
        if em_uso:
            raise RegraNegocioError("A categoria tem gastos lançados e não pode ser excluída.")
        with transacao(self._con):
            self._con.execute("DELETE FROM categorias_gasto WHERE id = ?", (categoria_id,))

    def id_categoria(self, nome: str) -> int:
        """Id da categoria pelo nome; cria a categoria se ainda não existir."""
        linha = self._con.execute(
            "SELECT id FROM categorias_gasto WHERE nome = ? COLLATE NOCASE", (nome,)
        ).fetchone()
        return linha["id"] if linha else self.criar_categoria(nome)

    # ---- gastos --------------------------------------------------------

    def registrar(self, categoria_id: int, valor_centavos: int, descricao: str = "", data: str | None = None) -> int:
        if valor_centavos <= 0:
            raise ValidacaoError("O valor do gasto deve ser maior que zero.")
        self._categoria(categoria_id)
        with transacao(self._con):
            cursor = self._con.execute(
                "INSERT INTO gastos (categoria_id, data, descricao, valor_centavos) VALUES (?, ?, ?, ?)",
                (categoria_id, validar_data_iso(data), descricao.strip(), valor_centavos),
            )
        return cursor.lastrowid

    def excluir(self, gasto_id: int) -> None:
        with transacao(self._con):
            cursor = self._con.execute("DELETE FROM gastos WHERE id = ?", (gasto_id,))
        if cursor.rowcount == 0:
            raise NaoEncontradoError(f"Gasto {gasto_id} não encontrado.")

    def listar(self, inicio: str | None = None, fim: str | None = None, categoria_id: int | None = None) -> list[Gasto]:
        sql = """
            SELECT g.id, g.categoria_id, c.nome AS categoria, g.data, g.descricao, g.valor_centavos
            FROM gastos g JOIN categorias_gasto c ON c.id = g.categoria_id
            WHERE 1 = 1
        """
        parametros: list[object] = []
        if inicio:
            sql += " AND g.data >= ?"
            parametros.append(inicio)
        if fim:
            sql += " AND g.data <= ?"
            parametros.append(fim)
        if categoria_id is not None:
            sql += " AND g.categoria_id = ?"
            parametros.append(categoria_id)
        sql += " ORDER BY g.data DESC, g.id DESC"
        return [Gasto(**dict(linha)) for linha in self._con.execute(sql, parametros)]

    def total(self, inicio: str, fim: str) -> int:
        """RN09: soma de todos os gastos do período, de todas as categorias."""
        return self._con.execute(
            "SELECT COALESCE(SUM(valor_centavos), 0) FROM gastos WHERE data BETWEEN ? AND ?",
            (inicio, fim),
        ).fetchone()[0]

    def total_por_categoria(self, inicio: str, fim: str) -> list[tuple[str, int]]:
        linhas = self._con.execute(
            """
            SELECT c.nome, SUM(g.valor_centavos) AS total
            FROM gastos g JOIN categorias_gasto c ON c.id = g.categoria_id
            WHERE g.data BETWEEN ? AND ?
            GROUP BY c.id ORDER BY total DESC
            """,
            (inicio, fim),
        )
        return [(l["nome"], l["total"]) for l in linhas]

    def _categoria(self, categoria_id: int) -> CategoriaGasto:
        linha = self._con.execute("SELECT id, nome FROM categorias_gasto WHERE id = ?", (categoria_id,)).fetchone()
        if linha is None:
            raise NaoEncontradoError(f"Categoria {categoria_id} não encontrada.")
        return CategoriaGasto(linha["id"], linha["nome"])
