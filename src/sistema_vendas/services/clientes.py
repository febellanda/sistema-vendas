"""Cadastro de clientes (RF01 a RF04, RN11)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from sistema_vendas.banco import transacao
from sistema_vendas.erros import NaoEncontradoError, ValidacaoError


@dataclass(frozen=True)
class Cliente:
    id: int
    nome: str
    telefone: str
    endereco: str
    tamanhos: str
    ativo: bool

    @classmethod
    def da_linha(cls, linha: sqlite3.Row) -> Cliente:
        return cls(
            id=linha["id"],
            nome=linha["nome"],
            telefone=linha["telefone"],
            endereco=linha["endereco"],
            tamanhos=linha["tamanhos"],
            ativo=bool(linha["ativo"]),
        )


def _nome_valido(nome: str) -> str:
    nome = (nome or "").strip()
    if not nome:
        raise ValidacaoError("O nome do cliente é obrigatório.")
    return nome


class ClienteService:
    def __init__(self, con: sqlite3.Connection) -> None:
        self._con = con

    def cadastrar(self, nome: str, telefone: str = "", endereco: str = "", tamanhos: str = "") -> int:
        with transacao(self._con):
            cursor = self._con.execute(
                "INSERT INTO clientes (nome, telefone, endereco, tamanhos) VALUES (?, ?, ?, ?)",
                (_nome_valido(nome), telefone.strip(), endereco.strip(), tamanhos.strip()),
            )
        return cursor.lastrowid

    def atualizar(self, cliente_id: int, nome: str, telefone: str = "", endereco: str = "", tamanhos: str = "") -> None:
        self.obter(cliente_id)
        with transacao(self._con):
            self._con.execute(
                "UPDATE clientes SET nome = ?, telefone = ?, endereco = ?, tamanhos = ? WHERE id = ?",
                (_nome_valido(nome), telefone.strip(), endereco.strip(), tamanhos.strip(), cliente_id),
            )

    def inativar(self, cliente_id: int) -> None:
        """RN11: cliente nunca é excluído, para não perder o histórico de vendas."""
        self._definir_ativo(cliente_id, False)

    def reativar(self, cliente_id: int) -> None:
        self._definir_ativo(cliente_id, True)

    def obter(self, cliente_id: int) -> Cliente:
        linha = self._con.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,)).fetchone()
        if linha is None:
            raise NaoEncontradoError(f"Cliente {cliente_id} não encontrado.")
        return Cliente.da_linha(linha)

    def buscar(self, termo: str = "", incluir_inativos: bool = False) -> list[Cliente]:
        """Busca por parte do nome ou do telefone (RF03), em ordem alfabética."""
        termo = termo.strip()
        sql = "SELECT * FROM clientes WHERE 1 = 1"
        parametros: list[object] = []
        if termo:
            sql += " AND (nome LIKE ? OR telefone LIKE ?)"
            parametros += [f"%{termo}%", f"%{termo}%"]
        if not incluir_inativos:
            sql += " AND ativo = 1"
        sql += " ORDER BY nome COLLATE NOCASE"
        return [Cliente.da_linha(linha) for linha in self._con.execute(sql, parametros)]

    def _definir_ativo(self, cliente_id: int, ativo: bool) -> None:
        self.obter(cliente_id)
        with transacao(self._con):
            self._con.execute("UPDATE clientes SET ativo = ? WHERE id = ?", (int(ativo), cliente_id))
