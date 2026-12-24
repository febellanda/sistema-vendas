"""Objeto compartilhado pelas telas: serviços, configuração e aviso de mudanças."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from tkinter import ttk

from sistema_vendas.config import Configuracao
from sistema_vendas.services import ClienteService, GastoService, ProdutoService, RelatorioService, VendaService


@dataclass
class Contexto:
    con: sqlite3.Connection
    config: Configuracao
    clientes: ClienteService = field(init=False)
    produtos: ProdutoService = field(init=False)
    vendas: VendaService = field(init=False)
    gastos: GastoService = field(init=False)
    relatorios: RelatorioService = field(init=False)
    _ouvintes: list[Callable[[], None]] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        self.clientes = ClienteService(self.con)
        self.produtos = ProdutoService(self.con)
        self.vendas = VendaService(self.con)
        self.gastos = GastoService(self.con)
        self.relatorios = RelatorioService(self.con)

    def ao_mudar(self, ouvinte: Callable[[], None]) -> None:
        self._ouvintes.append(ouvinte)

    def dados_mudaram(self) -> None:
        """Chamado após qualquer gravação, para as telas se atualizarem."""
        for ouvinte in self._ouvintes:
            ouvinte()


class Tela(ttk.Frame):
    """Base de cada aba. Subclasses implementam `atualizar()`."""

    titulo = ""

    def __init__(self, pai, ctx: Contexto) -> None:
        super().__init__(pai, padding=12)
        self.ctx = ctx
        ctx.ao_mudar(self.atualizar)

    def atualizar(self) -> None:  # pragma: no cover - sobrescrito
        raise NotImplementedError
