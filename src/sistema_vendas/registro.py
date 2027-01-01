"""Arquivo de log: onde fica o detalhe dos erros, já que o .exe não tem console."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

log = logging.getLogger("sistema_vendas")


def iniciar(pasta: Path) -> logging.Handler:
    """Passa a gravar em `pasta/sistema.log`, guardando até 3 arquivos antigos de 500 KB."""
    pasta.mkdir(parents=True, exist_ok=True)
    destino = RotatingFileHandler(pasta / "sistema.log", maxBytes=500_000, backupCount=3, encoding="utf-8")
    destino.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(destino)
    log.setLevel(logging.INFO)
    return destino


def encerrar(destino: logging.Handler) -> None:
    log.removeHandler(destino)
    destino.close()
