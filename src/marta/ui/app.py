"""Janela principal do Sistema Marta."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from marta import __version__
from marta.banco import fazer_backup
from marta.ui.componentes import ESPACO, avisar, configurar_estilo, protegido
from marta.ui.contexto import Contexto
from marta.ui.tela_cadastro_produto import TelaCadastroProduto
from marta.ui.tela_clientes import TelaClientes
from marta.ui.tela_fiado import TelaFiado
from marta.ui.tela_gastos import TelaGastos
from marta.ui.tela_painel import TelaPainel
from marta.ui.tela_produtos import TelaProdutos
from marta.ui.tela_relatorios import TelaRelatorios
from marta.ui.tela_vendas import TelaVendas

TELAS = (TelaPainel, TelaVendas, TelaClientes, TelaProdutos, TelaCadastroProduto, TelaFiado, TelaGastos,
         TelaRelatorios)


class Aplicacao(tk.Tk):
    def __init__(self, ctx: Contexto) -> None:
        super().__init__()
        self.ctx = ctx
        self.title(f"Sistema Marta {__version__}")
        self.geometry("1080x720")
        self.minsize(900, 600)
        configurar_estilo(self)

        cabecalho = ttk.Frame(self, padding=(2 * ESPACO, ESPACO, 2 * ESPACO, 0))
        cabecalho.pack(fill="x")
        ttk.Label(cabecalho, text="Sistema Marta", style="Titulo.TLabel").pack(side="left")
        ttk.Button(cabecalho, text="Fazer backup agora", command=self.backup).pack(side="right")

        abas = ttk.Notebook(self)
        abas.pack(fill="both", expand=True, padx=ESPACO, pady=ESPACO)
        self.telas = []
        for classe in TELAS:
            tela = classe(abas, ctx)
            abas.add(tela, text=classe.titulo)
            self.telas.append(tela)
        abas.bind("<<NotebookTabChanged>>", lambda _e: ctx.dados_mudaram())

    @protegido
    def backup(self) -> None:
        caminho = fazer_backup(self.ctx.con, self.ctx.config.pasta_backups)
        avisar(self, f"Cópia de segurança criada em:\n{caminho}\n\n"
                     "Guarde uma cópia em um pendrive ou na nuvem para ficar seguro.")
