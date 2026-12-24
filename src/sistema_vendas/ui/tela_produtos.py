"""Aba Produtos e estoque (RF05 a RF12)."""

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

TIPOS_MOVIMENTO = {"entrada": "Entrada", "venda": "Venda", "devolucao": "Devolução", "ajuste": "Ajuste"}


def campos_produto(p=None) -> list[Campo]:
    return [
        Campo("nome", "Nome", obrigatorio=True, valor=p.nome if p else None),
        Campo("categoria", "Categoria", valor=p.categoria if p else None, dica="ex.: Blusas"),
        Campo("tamanho", "Tamanho", valor=p.tamanho if p else None),
        Campo("cor", "Cor", valor=p.cor if p else None),
        Campo("preco_custo", "Preço de custo (R$)", "dinheiro", valor=p.preco_custo_centavos if p else None),
        Campo("preco_venda", "Preço de venda (R$)", "dinheiro", obrigatorio=True,
              valor=p.preco_venda_centavos if p else None),
        Campo("estoque_minimo", "Estoque mínimo", "inteiro", valor=p.estoque_minimo if p else None,
              dica="avisa quando chegar nesse número"),
    ]


def cadastrar_produto(ctx, v: dict) -> int:
    """Cadastra a partir dos valores lidos dos campos de `campos_produto`."""
    return ctx.produtos.cadastrar(v["nome"], v["preco_venda"], v["preco_custo"], v["categoria"],
                                  v["tamanho"], v["cor"], v["estoque_minimo"])


class TelaProdutos(Tela):
    titulo = "Produtos e estoque"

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
        self._aviso = ttk.Label(topo, style="Suave.TLabel")
        self._aviso.pack(side="right")

        barra_botoes(self, [
            ("Novo produto", self.novo, "Primario.TButton"),
            ("Editar", self.editar),
            ("Entrada de estoque", self.entrada),
            ("Ajustar estoque", self.ajustar),
            ("Histórico", self.historico),
            ("Inativar / reativar", self.alternar_ativo),
        ]).pack(fill="x", pady=(0, ESPACO))

        self._tabela = Tabela(self, [
            Coluna("nome", "Produto", 220, expandir=True),
            Coluna("categoria", "Categoria", 120),
            Coluna("tamanho", "Tam.", 60),
            Coluna("cor", "Cor", 100),
            Coluna("custo", "Custo", 100, direita=True),
            Coluna("venda", "Venda", 100, direita=True),
            Coluna("estoque", "Estoque", 80, direita=True),
            Coluna("minimo", "Mínimo", 70, direita=True),
        ], altura=18)
        self._tabela.pack(fill="both", expand=True)
        self._tabela.ao_clicar_duas_vezes(self.editar)
        self.atualizar()

    def atualizar(self) -> None:
        produtos = self.ctx.produtos.listar(self._busca.get(), self._inativos.get())
        linhas = []
        for p in produtos:
            tag = "inativo" if not p.ativo else ("alerta" if p.estoque_minimo and p.abaixo_do_minimo else "")
            linhas.append((p.id, [p.nome, p.categoria, p.tamanho, p.cor, rs(p.preco_custo_centavos),
                                  rs(p.preco_venda_centavos), p.estoque_atual, p.estoque_minimo or ""], tag))
        self._tabela.carregar(linhas)
        repor = len(self.ctx.produtos.abaixo_do_minimo())
        self._aviso.configure(text=f"{repor} produto(s) para repor (em vermelho)" if repor else "")

    def _abrir(self, titulo, campos, salvar, texto_botao="Salvar") -> None:
        janela = Formulario(self, titulo, campos, salvar, texto_botao)
        self.wait_window(janela)
        if janela.resultado:
            self.ctx.dados_mudaram()

    def novo(self) -> None:
        self._abrir("Novo produto", campos_produto(), lambda v: cadastrar_produto(self.ctx, v))

    @protegido
    def editar(self) -> None:
        p = self.ctx.produtos.obter(exigir_selecao(self._tabela, "um produto"))

        def salvar(v):
            self.ctx.produtos.atualizar(p.id, v["nome"], v["preco_venda"], v["preco_custo"], v["categoria"],
                                        v["tamanho"], v["cor"], v["estoque_minimo"])
            return True

        self._abrir("Editar produto", campos_produto(p), salvar)

    @protegido
    def entrada(self) -> None:
        p = self.ctx.produtos.obter(exigir_selecao(self._tabela, "um produto"))

        def salvar(v):
            return self.ctx.produtos.registrar_entrada(p.id, v["quantidade"], v["custo"] or None, v["data"],
                                                       v["lancar_gasto"])

        self._abrir(f"Entrada de estoque: {p.descricao}", [
            Campo("quantidade", "Quantidade comprada", "inteiro", obrigatorio=True),
            Campo("custo", "Custo por peça (R$)", "dinheiro", valor=p.preco_custo_centavos),
            Campo("data", "Data", "data"),
            Campo("lancar_gasto", "Lançar o valor da compra como gasto (Mercadoria)", "marcar", valor=True),
        ], salvar, "Registrar entrada")

    @protegido
    def ajustar(self) -> None:
        p = self.ctx.produtos.obter(exigir_selecao(self._tabela, "um produto"))

        def salvar(v):
            self.ctx.produtos.ajustar(p.id, v["quantidade"], v["motivo"], v["data"])
            return True

        self._abrir(f"Ajustar estoque: {p.descricao}", [
            Campo("quantidade", "Quantidade correta", "inteiro", obrigatorio=True, valor=p.estoque_atual,
                  dica=f"hoje o sistema tem {p.estoque_atual}"),
            Campo("motivo", "Motivo", obrigatorio=True, dica="perda, defeito, contagem..."),
            Campo("data", "Data", "data"),
        ], salvar, "Ajustar")

    @protegido
    def alternar_ativo(self) -> None:
        p = self.ctx.produtos.obter(exigir_selecao(self._tabela, "um produto"))
        (self.ctx.produtos.inativar if p.ativo else self.ctx.produtos.reativar)(p.id)
        self.ctx.dados_mudaram()

    @protegido
    def historico(self) -> None:
        p = self.ctx.produtos.obter(exigir_selecao(self._tabela, "um produto"))
        janela = tk.Toplevel(self)
        janela.title(f"Histórico: {p.descricao}")
        janela.transient(self.winfo_toplevel())
        corpo = ttk.Frame(janela, padding=16)
        corpo.pack(fill="both", expand=True)
        ttk.Label(corpo, text=f"{p.descricao} · estoque atual {p.estoque_atual}",
                  style="Titulo.TLabel").pack(anchor="w", pady=(0, ESPACO))
        tabela = Tabela(corpo, [
            Coluna("data", "Data", 100),
            Coluna("tipo", "Tipo", 100),
            Coluna("qtd", "Quantidade", 100, direita=True),
            Coluna("origem", "Origem", 280, expandir=True),
        ], altura=14)
        tabela.pack(fill="both", expand=True)
        tabela.carregar([
            (m.id, [br(m.data), TIPOS_MOVIMENTO[m.tipo], f"{m.quantidade:+d}", m.origem])
            for m in self.ctx.produtos.movimentacoes(p.id)
        ])
        ttk.Button(corpo, text="Fechar", command=janela.destroy).pack(anchor="e", pady=(ESPACO, 0))
        centralizar(janela, self)
