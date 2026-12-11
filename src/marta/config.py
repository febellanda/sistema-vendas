"""Onde o programa guarda os dados no computador do vendedor."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Configuracao:
    pasta_dados: Path

    @property
    def arquivo_banco(self) -> Path:
        return self.pasta_dados / "marta.db"

    @property
    def pasta_backups(self) -> Path:
        return self.pasta_dados / "backups"

    @property
    def pasta_relatorios(self) -> Path:
        return self.pasta_dados / "relatorios"

    def criar_pastas(self) -> None:
        for pasta in (self.pasta_dados, self.pasta_backups, self.pasta_relatorios):
            pasta.mkdir(parents=True, exist_ok=True)


def carregar() -> Configuracao:
    """Pasta padrão: ~/SistemaMarta. Pode ser trocada pela variável MARTA_PASTA_DADOS."""
    pasta = os.environ.get("MARTA_PASTA_DADOS")
    return Configuracao(Path(pasta) if pasta else Path.home() / "SistemaMarta")
