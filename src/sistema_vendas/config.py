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
        antigo = self.pasta_dados / "marta.db"  # nome usado antes de "Sistema Vendas"
        return antigo if antigo.exists() else self.pasta_dados / "vendas.db"

    @property
    def pasta_backups(self) -> Path:
        return self.pasta_dados / "backups"

    @property
    def pasta_relatorios(self) -> Path:
        return self.pasta_dados / "relatorios"

    @property
    def pasta_logs(self) -> Path:
        return self.pasta_dados / "logs"

    @property
    def arquivo_trava(self) -> Path:
        return self.pasta_dados / "programa.lock"

    def criar_pastas(self) -> None:
        for pasta in (self.pasta_dados, self.pasta_backups, self.pasta_relatorios):
            pasta.mkdir(parents=True, exist_ok=True)


def carregar() -> Configuracao:
    """Pasta padrão: ~/SistemaVendas. Pode ser trocada por SISTEMA_VENDAS_PASTA_DADOS.

    Quem já tem dados em ~/SistemaMarta (nome antigo) continua usando aquela pasta,
    para o programa não abrir um banco vazio.
    """
    pasta = os.environ.get("SISTEMA_VENDAS_PASTA_DADOS")
    if pasta:
        return Configuracao(Path(pasta))
    nova = Path.home() / "SistemaVendas"
    antiga = Path.home() / "SistemaMarta"
    if not (nova / "vendas.db").exists() and (antiga / "marta.db").exists():
        return Configuracao(antiga)
    return Configuracao(nova)
