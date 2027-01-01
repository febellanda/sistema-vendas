"""Impede duas janelas do programa usando o mesmo banco ao mesmo tempo.

A trava é do sistema operacional, e não a mera existência do arquivo: se o
programa fechar à força ou faltar energia, ela é solta sozinha.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO

from sistema_vendas.erros import ErroSistema


class JaAbertoError(ErroSistema):
    """Outra janela do programa já está usando esta pasta de dados."""


if sys.platform == "win32":
    import msvcrt

    def _travar(arquivo: IO[bytes]) -> None:
        arquivo.seek(0)
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)

    def _soltar(arquivo: IO[bytes]) -> None:
        arquivo.seek(0)
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _travar(arquivo: IO[bytes]) -> None:
        fcntl.flock(arquivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _soltar(arquivo: IO[bytes]) -> None:
        fcntl.flock(arquivo.fileno(), fcntl.LOCK_UN)


@contextmanager
def instancia_unica(caminho: Path) -> Iterator[None]:
    with open(caminho, "a+b") as arquivo:
        try:
            _travar(arquivo)
        except OSError:
            raise JaAbertoError("O Sistema Vendas já está aberto. Use a janela que já está na tela.") from None
        try:
            yield
        finally:
            _soltar(arquivo)
