"""Aba Fiado: quem está devendo e recebimento de pagamentos (RF18, RF19)."""

from __future__ import annotations

from tkinter import ttk

from sistema_vendas.formatos import formatar_reais as rs
from sistema_vendas.formatos import iso_para_data_br as br
from sistema_vendas.ui.componentes import ESPACO, Coluna, Tabela, barra_botoes, exigir_selecao, protegido
from sistema_vendas.ui.contexto import Tela
from sistema_vendas.ui.tela_vendas import DetalheVenda, receber_pagamento


class TelaFiado(Tela):
    titulo = "Fiado"

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai, ctx)
        topo = ttk.Frame(self)
        topo.pack(fill="x", pady=(0, ESPACO))
        ttk.Label(topo, text="Clientes devendo", style="Titulo.TLabel").pack(side="left")
        self._total = ttk.Label(topo, style="Total.TLabel")
        self._total.pack(side="right")

        self._devedores = Tabela(self, [
            Coluna("nome", "Cliente", 240, expandir=True),
            Coluna("telefone", "Telefone", 150),
            Coluna("abertas", "Vendas em aberto", 130, direita=True),
            Coluna("desde", "Devendo desde", 130),
            Coluna("saldo", "Saldo", 130, direita=True),
        ], altura=8)
        self._devedores.pack(fill="both", expand=True)
        self._devedores.ao_selecionar(self._carregar_vendas)

        ttk.Label(self, text="Vendas em aberto da cliente selecionada",
                  style="Suave.TLabel").pack(anchor="w", pady=(2 * ESPACO, 4))
        self._vendas = Tabela(self, [
            Coluna("n", "Nº", 60, direita=True),
            Coluna("data", "Data", 100),
            Coluna("total", "Total", 120, direita=True),
            Coluna("pago", "Pago", 120, direita=True),
            Coluna("saldo", "Saldo", 120, direita=True),
        ], altura=6)
        self._vendas.pack(fill="both", expand=True)
        self._vendas.ao_clicar_duas_vezes(self.detalhes)

        barra_botoes(self, [
            ("Receber pagamento", self.receber, "Primario.TButton"),
            ("Ver venda", self.detalhes),
        ]).pack(fill="x", pady=(ESPACO, 0))
        self.atualizar()

    def atualizar(self) -> None:
        devedores = self.ctx.vendas.devedores()
        self._devedores.carregar([
            (d.cliente_id, [d.nome, d.telefone, d.vendas_em_aberto, br(d.venda_mais_antiga), rs(d.saldo_centavos)])
            for d in devedores
        ])
        self._total.configure(text=f"Total a receber: {rs(sum(d.saldo_centavos for d in devedores))}")
        self._carregar_vendas()

    def _carregar_vendas(self) -> None:
        cliente_id = self._devedores.selecionado()
        vendas = self.ctx.vendas.listar(cliente_id=cliente_id, somente_em_aberto=True) if cliente_id else []
        self._vendas.carregar([
            (v.id, [v.id, br(v.data), rs(v.total_centavos), rs(v.pago_centavos), rs(v.saldo_centavos)])
            for v in sorted(vendas, key=lambda v: v.data)
        ])

    @protegido
    def receber(self) -> None:
        receber_pagamento(self, self.ctx, exigir_selecao(self._vendas, "uma venda em aberto (lista de baixo)"))

    @protegido
    def detalhes(self) -> None:
        DetalheVenda(self, self.ctx, exigir_selecao(self._vendas, "uma venda em aberto (lista de baixo)"))
