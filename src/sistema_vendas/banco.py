"""Acesso ao banco SQLite: conexão, criação do esquema, transações e backup."""

from __future__ import annotations

import itertools
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from importlib import resources
from pathlib import Path

VERSAO_ESQUEMA = 1

CATEGORIAS_PADRAO = (
    "Mercadoria",
    "Embalagem",
    "Material de escritório",
    "Combustível",
    "Outros",
)

_contador_savepoint = itertools.count()


def conectar(caminho: str | Path = ":memory:") -> sqlite3.Connection:
    """Abre o banco e garante que o esquema existe.

    `isolation_level=None` desliga as transações implícitas do módulo sqlite3;
    as transações são abertas explicitamente com `transacao()`.
    """
    con = sqlite3.connect(str(caminho), isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    inicializar(con)
    return con


def inicializar(con: sqlite3.Connection) -> None:
    esquema = resources.files("sistema_vendas").joinpath("schema.sql").read_text(encoding="utf-8")
    con.executescript(esquema)
    versao = con.execute("PRAGMA user_version").fetchone()[0]
    if versao == 0:
        with transacao(con):
            con.executemany(
                "INSERT OR IGNORE INTO categorias_gasto (nome) VALUES (?)",
                [(nome,) for nome in CATEGORIAS_PADRAO],
            )
        con.execute(f"PRAGMA user_version = {VERSAO_ESQUEMA}")


@contextmanager
def transacao(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Executa um bloco de forma atômica (RNF07): ou grava tudo, ou nada.

    Pode ser aninhada: dentro de uma transação aberta, usa um SAVEPOINT.
    """
    if con.in_transaction:
        nome = f"sp_{next(_contador_savepoint)}"
        con.execute(f"SAVEPOINT {nome}")
        try:
            yield con
        except BaseException:
            con.execute(f"ROLLBACK TO {nome}")
            con.execute(f"RELEASE {nome}")
            raise
        con.execute(f"RELEASE {nome}")
        return

    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    con.execute("COMMIT")


def fazer_backup(con: sqlite3.Connection, pasta: str | Path, manter: int = 30) -> Path:
    """Copia o banco aberto para `pasta` e apaga as cópias além das `manter` mais recentes.

    Usa a API de backup do SQLite, segura mesmo com o banco em uso.
    """
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destino_caminho = pasta / f"vendas-{carimbo}.db"
    destino = sqlite3.connect(str(destino_caminho))
    try:
        con.backup(destino)
    finally:
        destino.close()

    copias = sorted(pasta.glob("vendas-*.db"))
    for antiga in copias[:-manter] if manter > 0 else []:
        antiga.unlink(missing_ok=True)
    return destino_caminho
