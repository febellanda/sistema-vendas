"""Aba Clientes (RF01 a RF04)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from sistema_vendas.formatos import formatar_reais as rs
from sistema_vendas.formatos import iso_para_data_br as br
from sistema_vendas.ui.componentes import (
    ESPACO,
    Campo,
    Coluna,
    Formulario,
    Tabela,
    barra_botoes,
    centralizar,
    exigir_selecao,
    protegido,
)
from sistema_vendas.ui.contexto import Tela


def campos_cliente(cliente=None) -> list[Campo]:
    return [
        Campo("nome", "Nome", obrigatorio=True, valor=cliente.nome if cliente else None),
        Campo("telefone", "Telefone", valor=cliente.telefone if cliente else None),
        Campo("endereco", "Endereço", valor=cliente.endereco if cliente else None),
        Campo("tamanhos", "Tamanhos", valor=cliente.tamanhos if cliente else None, dica="ex.: Blusa M, Calça 40"),
    ]


class TelaClientes(Tela):
    titulo = "Clientes"

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai, ctx)
        topo = ttk.Frame(self)
        topo.pack(fill="x", pady=(0, ESPACO))
        ttk.Label(topo, text="Buscar:").pack(side="left")
        self._busca = tk.StringVar()
        self._busca.trace_add("write", lambda *_: self.atualizar())
        ttk.Entry(topo, textvariable=self._busca, width=30).pack(side="left", padx=ESPACO)
        self._inativos = tk.BooleanVar()
        ttk.Checkbutton(topo, text="Mostrar inativos", variable=self._inativos,
                        command=self.atualizar).pack(side="left")

        barra_botoes(self, [
            ("Nova cliente", self.novo, "Primario.TButton"),
            ("Editar", self.editar),
            ("Ver ficha", self.ficha),
            ("Inativar / reativar", self.alternar_ativo),
        ]).pack(fill="x", pady=(0, ESPACO))

        self._tabela = Tabela(self, [
            Coluna("nome", "Nome", 220, expandir=True),
            Coluna("telefone", "Telefone", 140),
            Coluna("tamanhos", "Tamanhos", 180),
            Coluna("endereco", "Endereço", 240, expandir=True),
            Coluna("saldo", "Deve", 110, direita=True),
        ], altura=18)
        self._tabela.pack(fill="both", expand=True)
        self._tabela.ao_clicar_duas_vezes(self.ficha)
        self.atualizar()

    def atualizar(self) -> None:
        linhas = []
        for c in self.ctx.clientes.buscar(self._busca.get(), self._inativos.get()):
            saldo = self.ctx.vendas.saldo_cliente(c.id)
            linhas.append((c.id, [c.nome + ("" if c.ativo else " (inativa)"), c.telefone, c.tamanhos,
                                  c.endereco, rs(saldo) if saldo else ""],
                           "inativo" if not c.ativo else ("alerta" if saldo else "")))
        self._tabela.carregar(linhas)

    def novo(self) -> None:
        def salvar(v):
            return self.ctx.clientes.cadastrar(v["nome"], v["telefone"], v["endereco"], v["tamanhos"])

        janela = Formulario(self, "Nova cliente", campos_cliente(), salvar)
        self.wait_window(janela)
        if janela.resultado:
            self.ctx.dados_mudaram()

    @protegido
    def editar(self) -> None:
        cliente = self.ctx.clientes.obter(exigir_selecao(self._tabela, "uma cliente"))

        def salvar(v):
            self.ctx.clientes.atualizar(cliente.id, v["nome"], v["telefone"], v["endereco"], v["tamanhos"])
            return True

        janela = Formulario(self, "Editar cliente", campos_cliente(cliente), salvar)
        self.wait_window(janela)
        if janela.resultado:
            self.ctx.dados_mudaram()

    @protegido
    def alternar_ativo(self) -> None:
        cliente = self.ctx.clientes.obter(exigir_selecao(self._tabela, "uma cliente"))
        if cliente.ativo:
            self.ctx.clientes.inativar(cliente.id)
        else:
            self.ctx.clientes.reativar(cliente.id)
        self.ctx.dados_mudaram()

    @protegido
    def ficha(self) -> None:
        FichaCliente(self, self.ctx, exigir_selecao(self._tabela, "uma cliente"))


class FichaCliente(tk.Toplevel):
    """RF04: dados, histórico de compras e saldo devedor da cliente."""

    def __init__(self, pai, ctx, cliente_id: int) -> None:
        super().__init__(pai)
        cliente = ctx.clientes.obter(cliente_id)
        self.title(f"Ficha de {cliente.nome}")
        self.transient(pai.winfo_toplevel())
        corpo = ttk.Frame(self, padding=16)
        corpo.pack(fill="both", expand=True)

        ttk.Label(corpo, text=cliente.nome, style="Titulo.TLabel").pack(anchor="w")
        for rotulo, valor in (("Telefone", cliente.telefone), ("Endereço", cliente.endereco),
                              ("Tamanhos", cliente.tamanhos)):
            ttk.Label(corpo, text=f"{rotulo}: {valor or '—'}").pack(anchor="w")

        vendas = ctx.vendas.listar(cliente_id=cliente_id)
        confirmadas = [v for v in vendas if v.status == "confirmada"]
        saldo = ctx.vendas.saldo_cliente(cliente_id)
        resumo = (f"{len(confirmadas)} compras · total comprado {rs(sum(v.total_centavos for v in confirmadas))}"
                  f" · deve {rs(saldo)}")
        ttk.Label(corpo, text=resumo, style="Total.TLabel").pack(anchor="w", pady=(ESPACO, ESPACO))

        tabela = Tabela(corpo, [
            Coluna("n", "Nº", 60, direita=True),
            Coluna("data", "Data", 100),
            Coluna("tipo", "Tipo", 80),
            Coluna("situacao", "Situação", 100),
            Coluna("total", "Total", 110, direita=True),
            Coluna("saldo", "Saldo", 110, direita=True),
        ], altura=10)
        tabela.pack(fill="both", expand=True)
        tabela.carregar([
            (v.id, [v.id, br(v.data), "Fiado" if v.tipo == "fiado" else "À vista", v.situacao,
                    rs(v.total_centavos), rs(v.saldo_centavos) if v.saldo_centavos else ""],
             "alerta" if v.saldo_centavos else ("inativo" if v.status == "cancelada" else ""))
            for v in vendas
        ])
        ttk.Button(corpo, text="Fechar", command=self.destroy).pack(anchor="e", pady=(ESPACO, 0))
        centralizar(self, pai)
