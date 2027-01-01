"""Janela principal do Sistema Vendas."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from sistema_vendas import __version__
from sistema_vendas.banco import fazer_backup
from sistema_vendas.registro import log
from sistema_vendas.ui.componentes import ESPACO, avisar, configurar_estilo, protegido
from sistema_vendas.ui.contexto import Contexto
from sistema_vendas.ui.tela_cadastro_produto import TelaCadastroProduto
from sistema_vendas.ui.tela_clientes import TelaClientes
from sistema_vendas.ui.tela_fiado import TelaFiado
from sistema_vendas.ui.tela_gastos import TelaGastos
from sistema_vendas.ui.tela_painel import TelaPainel
from sistema_vendas.ui.tela_produtos import TelaProdutos
from sistema_vendas.ui.tela_relatorios import TelaRelatorios
from sistema_vendas.ui.tela_vendas import TelaVendas

TELAS = (TelaPainel, TelaVendas, TelaClientes, TelaProdutos, TelaCadastroProduto, TelaFiado, TelaGastos,
         TelaRelatorios)


class Aplicacao(tk.Tk):
    def __init__(self, ctx: Contexto) -> None:
        super().__init__()
        self.ctx = ctx
        self.title(f"Sistema Vendas {__version__}")
        self.geometry("1080x720")
        self.minsize(900, 600)
        configurar_estilo(self)

        cabecalho = ttk.Frame(self, padding=(2 * ESPACO, ESPACO, 2 * ESPACO, 0))
        cabecalho.pack(fill="x")
        ttk.Label(cabecalho, text="Sistema Vendas", style="Titulo.TLabel").pack(side="left")
        ttk.Button(cabecalho, text="Fazer backup agora", command=self.backup).pack(side="right")

        abas = ttk.Notebook(self)
        abas.pack(fill="both", expand=True, padx=ESPACO, pady=ESPACO)
        self.telas = []
        for classe in TELAS:
            tela = classe(abas, ctx)
            abas.add(tela, text=classe.titulo)
            self.telas.append(tela)
        abas.bind("<<NotebookTabChanged>>", lambda _e: ctx.dados_mudaram())

    def report_callback_exception(self, tipo, erro, rastro) -> None:
        """O Tkinter chama isto quando um botão ou evento levanta um erro não previsto."""
        log.error("Erro na interface", exc_info=(tipo, erro, rastro))
        messagebox.showerror(
            "Sistema Vendas",
            f"Algo deu errado e a ação pode não ter sido concluída.\n"
            f"O detalhe foi salvo em:\n{self.ctx.config.pasta_logs}",
            parent=self,
        )

    @protegido
    def backup(self) -> None:
        caminho = fazer_backup(self.ctx.con, self.ctx.config.pasta_backups)
        avisar(self, f"Cópia de segurança criada em:\n{caminho}\n\n"
                     "Guarde uma cópia em um pendrive ou na nuvem para ficar seguro.")
