"""Acesso ao banco SQLite: conexão, migrações, transações e backup."""

from __future__ import annotations

import itertools
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from importlib import resources
from pathlib import Path

from sistema_vendas.erros import ErroSistema

_contador_savepoint = itertools.count()


def conectar(caminho: str | Path = ":memory:") -> sqlite3.Connection:
    """Abre o banco e o atualiza para o esquema desta versão do programa.

    `isolation_level=None` desliga as transações implícitas do módulo sqlite3;
    as transações são abertas explicitamente com `transacao()`.
    """
    con = sqlite3.connect(str(caminho), isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        migrar(con, None if str(caminho) == ":memory:" else Path(caminho).parent / "backups")
    except BaseException:
        con.close()
        raise
    return con


def carregar_migracoes() -> list[tuple[int, str]]:
    """Lê os scripts `migracoes/NNNN_nome.sql`, em ordem. A numeração começa em 1, sem pular."""
    pasta = resources.files("sistema_vendas").joinpath("migracoes")
    arquivos = sorted((a for a in pasta.iterdir() if a.name.endswith(".sql")), key=lambda a: a.name)
    migracoes = [(int(a.name.split("_")[0]), a.read_text(encoding="utf-8")) for a in arquivos]
    if [numero for numero, _ in migracoes] != list(range(1, len(migracoes) + 1)):
        raise RuntimeError(f"Numeração das migrações com falha: {[a.name for a in arquivos]}")
    return migracoes


def _comandos(script: str) -> Iterator[str]:
    """Separa o script em comandos. `executescript` não serve: ele encerra a transação aberta."""
    comando = ""
    for linha in script.splitlines(keepends=True):
        comando += linha
        if sqlite3.complete_statement(comando):
            yield comando
            comando = ""


def _versao(con: sqlite3.Connection) -> int:
    return con.execute("PRAGMA user_version").fetchone()[0]


def migrar(con: sqlite3.Connection, pasta_backups: Path | None = None) -> None:
    """Aplica as migrações que faltam no banco. Ou aplica todas, ou nenhuma.

    A versão atual fica em `PRAGMA user_version`. Antes de mudar um banco que já
    existe, grava uma cópia em `pasta_backups`.
    """
    migracoes = carregar_migracoes()
    ultima = migracoes[-1][0]
    versao = _versao(con)
    if versao > ultima:
        raise ErroSistema(
            "Os dados foram gravados por uma versão mais nova do programa. "
            "Baixe a versão mais recente do Sistema Vendas."
        )
    if versao == ultima:
        return
    if versao > 0 and pasta_backups is not None:
        # Nome fora do padrão "vendas-*.db": a limpeza de cópias antigas não apaga esta.
        _copiar(con, pasta_backups / f"antes-da-migracao-v{versao}-{_carimbo()}.db")
    with transacao(con):
        versao = _versao(con)  # relida com o banco travado: outra janela pode ter migrado
        for numero, script in migracoes:
            if numero > versao:
                for comando in _comandos(script):
                    con.execute(comando)
                con.execute(f"PRAGMA user_version = {numero}")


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


def _carimbo() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def _copiar(con: sqlite3.Connection, destino_caminho: Path) -> None:
    """Usa a API de backup do SQLite, segura mesmo com o banco em uso."""
    destino_caminho.parent.mkdir(parents=True, exist_ok=True)
    destino = sqlite3.connect(str(destino_caminho))
    try:
        con.backup(destino)
    finally:
        destino.close()


def fazer_backup(con: sqlite3.Connection, pasta: str | Path, manter: int = 30) -> Path:
    """Copia o banco aberto para `pasta` e apaga as cópias além das `manter` mais recentes."""
    pasta = Path(pasta)
    destino_caminho = pasta / f"vendas-{_carimbo()}.db"
    _copiar(con, destino_caminho)

    copias = sorted(pasta.glob("vendas-*.db"))
    for antiga in copias[:-manter] if manter > 0 else []:
        antiga.unlink(missing_ok=True)
    return destino_caminho
