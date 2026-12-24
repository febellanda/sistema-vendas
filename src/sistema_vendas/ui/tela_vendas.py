"""Aba Vendas: novo pedido, consulta, cancelamento e pagamentos (RF13 a RF18)."""

from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from sistema_vendas.erros import ErroSistema, ValidacaoError
from sistema_vendas.formatos import formatar_reais as rs
from sistema_vendas.formatos import iso_para_data_br as br
from sistema_vendas.formatos import reais_para_centavos
from sistema_vendas.services import ItemPedido
from sistema_vendas.ui.componentes import (
    ESPACO,
    Campo,
    CampoData,
    ComboBusca,
    Coluna,
    Formulario,
    Tabela,
    barra_botoes,
    centralizar,
    confirmar,
    exigir_selecao,
    protegido,
)
from sistema_vendas.ui.contexto import Tela

TIPO = {"avista": "À vista", "fiado": "Fiado"}


def receber_pagamento(pai, ctx, venda_id: int) -> bool:
    """Abre o formulário de pagamento de uma venda fiado. Devolve True se registrou."""
    venda = ctx.vendas.obter(venda_id)

    def salvar(v):
        return ctx.vendas.registrar_pagamento(venda_id, v["valor"], v["data"])

    janela = Formulario(pai, f"Receber pagamento · venda nº {venda.id} · {venda.cliente_nome}", [
        Campo("valor", "Valor recebido (R$)", "dinheiro", obrigatorio=True, valor=venda.saldo_centavos,
              dica=f"saldo: {rs(venda.saldo_centavos)}"),
        Campo("data", "Data", "data"),
    ], salvar, "Registrar pagamento")
    pai.wait_window(janela)
    if janela.resultado:
        ctx.dados_mudaram()
        return True
    return False


class TelaVendas(Tela):
    titulo = "Vendas"

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai, ctx)
        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(0, ESPACO))
        hoje = date.today()
        ttk.Label(filtros, text="De:").pack(side="left")
        self._de = CampoData(filtros, date(hoje.year, hoje.month, 1).isoformat())
        self._de.pack(side="left", padx=(4, ESPACO))
        ttk.Label(filtros, text="Até:").pack(side="left")
        self._ate = CampoData(filtros)
        self._ate.pack(side="left", padx=(4, ESPACO))
        ttk.Button(filtros, text="Filtrar", command=self.atualizar).pack(side="left")
        self._resumo = ttk.Label(filtros, style="Total.TLabel")
        self._resumo.pack(side="right")

        barra_botoes(self, [
            ("Nova venda", self.nova, "Primario.TButton"),
            ("Ver detalhes", self.detalhes),
            ("Receber pagamento", self.receber),
            ("Cancelar venda", self.cancelar),
        ]).pack(fill="x", pady=(0, ESPACO))

        self._tabela = Tabela(self, [
            Coluna("n", "Nº", 60, direita=True),
            Coluna("data", "Data", 100),
            Coluna("cliente", "Cliente", 220, expandir=True),
            Coluna("tipo", "Tipo", 80),
            Coluna("situacao", "Situação", 100),
            Coluna("total", "Total", 110, direita=True),
            Coluna("saldo", "Saldo devedor", 120, direita=True),
        ], altura=18)
        self._tabela.pack(fill="both", expand=True)
        self._tabela.ao_clicar_duas_vezes(self.detalhes)
        self.atualizar()

    @protegido
    def atualizar(self) -> None:
        vendas = self.ctx.vendas.listar(self._de.iso(), self._ate.iso())
        self._tabela.carregar([
            (v.id, [v.id, br(v.data), v.cliente_nome, TIPO[v.tipo], v.situacao, rs(v.total_centavos),
                    rs(v.saldo_centavos) if v.saldo_centavos else ""],
             "inativo" if v.status == "cancelada" else ("alerta" if v.saldo_centavos else ""))
            for v in vendas
        ])
        confirmadas = [v for v in vendas if v.status == "confirmada"]
        self._resumo.configure(
            text=f"{len(confirmadas)} vendas · {rs(sum(v.total_centavos for v in confirmadas))}")

    def nova(self) -> None:
        janela = NovaVenda(self, self.ctx)
        self.wait_window(janela)
        if janela.venda_id:
            self.ctx.dados_mudaram()

    @protegido
    def detalhes(self) -> None:
        DetalheVenda(self, self.ctx, exigir_selecao(self._tabela, "uma venda"))

    @protegido
    def receber(self) -> None:
        receber_pagamento(self, self.ctx, exigir_selecao(self._tabela, "uma venda"))

    @protegido
    def cancelar(self) -> None:
        venda = self.ctx.vendas.obter(exigir_selecao(self._tabela, "uma venda"))
        if confirmar(self, f"Cancelar a venda nº {venda.id} de {venda.cliente_nome} ({rs(venda.total_centavos)})?\n"
                           "Os produtos voltam para o estoque."):
            self.ctx.vendas.cancelar(venda.id)
            self.ctx.dados_mudaram()


class NovaVenda(tk.Toplevel):
    """HU03: montar um pedido com vários produtos em uma tela só."""

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai)
        self.ctx = ctx
        self.venda_id: int | None = None
        self._itens: list[tuple[int, int]] = []  # (produto_id, quantidade)
        self.title("Nova venda")
        self.transient(pai.winfo_toplevel())
        self.minsize(720, 520)

        corpo = ttk.Frame(self, padding=16)
        corpo.pack(fill="both", expand=True)

        cabecalho = ttk.Frame(corpo)
        cabecalho.pack(fill="x")
        ttk.Label(cabecalho, text="Cliente *").grid(row=0, column=0, sticky="w")
        self._cliente = ComboBusca(cabecalho, [(c.id, f"{c.nome} · {c.telefone}" if c.telefone else c.nome)
                                               for c in ctx.clientes.buscar()], largura=42)
        self._cliente.grid(row=1, column=0, sticky="w", padx=(0, 2 * ESPACO))
        ttk.Label(cabecalho, text="Data").grid(row=0, column=1, sticky="w")
        self._data = CampoData(cabecalho)
        self._data.grid(row=1, column=1, sticky="w", padx=(0, 2 * ESPACO))
        ttk.Label(cabecalho, text="Pagamento").grid(row=0, column=2, sticky="w")
        self._tipo = tk.StringVar(value="avista")
        tipos = ttk.Frame(cabecalho)
        tipos.grid(row=1, column=2, sticky="w")
        ttk.Radiobutton(tipos, text="À vista", value="avista", variable=self._tipo).pack(side="left")
        ttk.Radiobutton(tipos, text="Fiado", value="fiado", variable=self._tipo).pack(side="left", padx=ESPACO)

        adicionar = ttk.LabelFrame(corpo, text="Adicionar produto", padding=ESPACO)
        adicionar.pack(fill="x", pady=(2 * ESPACO, ESPACO))
        self._produtos = {p.id: p for p in ctx.produtos.listar()}
        self._produto = ComboBusca(adicionar, [
            (p.id, f"{p.descricao} · {rs(p.preco_venda_centavos)} · estoque {p.estoque_atual}")
            for p in self._produtos.values()
        ], largura=54)
        self._produto.pack(side="left")
        ttk.Label(adicionar, text="Qtd.").pack(side="left", padx=(ESPACO, 4))
        self._quantidade = ttk.Spinbox(adicionar, from_=1, to=999, width=5)
        self._quantidade.set(1)
        self._quantidade.pack(side="left")
        ttk.Button(adicionar, text="Adicionar", command=self._adicionar).pack(side="left", padx=ESPACO)
        self._produto.bind("<Return>", lambda _e: self._adicionar())

        self._tabela = Tabela(corpo, [
            Coluna("produto", "Produto", 300, expandir=True),
            Coluna("qtd", "Qtd.", 60, direita=True),
            Coluna("preco", "Preço", 100, direita=True),
            Coluna("subtotal", "Subtotal", 110, direita=True),
        ], altura=8)
        self._tabela.pack(fill="both", expand=True)
        ttk.Button(corpo, text="Remover item selecionado", command=self._remover).pack(anchor="w", pady=ESPACO)

        rodape = ttk.Frame(corpo)
        rodape.pack(fill="x")
        ttk.Label(rodape, text="Desconto (R$)").grid(row=0, column=0, sticky="w")
        self._desconto = tk.StringVar()
        self._desconto.trace_add("write", lambda *_: self._recalcular())
        ttk.Entry(rodape, textvariable=self._desconto, width=12).grid(row=0, column=1, sticky="w", padx=ESPACO)
        ttk.Label(rodape, text="Observação").grid(row=1, column=0, sticky="w", pady=(ESPACO, 0))
        self._observacao = ttk.Entry(rodape, width=50)
        self._observacao.grid(row=1, column=1, columnspan=2, sticky="w", padx=ESPACO, pady=(ESPACO, 0))
        self._total = ttk.Label(rodape, text="Total: R$ 0,00", style="TotalGrande.TLabel")
        self._total.grid(row=0, column=3, rowspan=2, sticky="e")
        rodape.columnconfigure(2, weight=1)

        botoes = ttk.Frame(corpo)
        botoes.pack(fill="x", pady=(2 * ESPACO, 0))
        ttk.Button(botoes, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botoes, text="Confirmar venda", style="Primario.TButton",
                   command=self._confirmar).pack(side="right", padx=ESPACO)

        self.bind("<Escape>", lambda _e: self.destroy())
        self._cliente.focus_set()
        self.grab_set()
        centralizar(self, pai)

    def _adicionar(self) -> None:
        try:
            produto_id = self._produto.id_selecionado()
            if produto_id is None:
                raise ValidacaoError("Escolha um produto da lista.")
            try:
                quantidade = int(self._quantidade.get())
            except ValueError:
                raise ValidacaoError("Quantidade inválida.") from None
            if quantidade <= 0:
                raise ValidacaoError("A quantidade deve ser maior que zero.")
            ja_no_pedido = sum(q for pid, q in self._itens if pid == produto_id)
            disponivel = self._produtos[produto_id].estoque_atual
            if ja_no_pedido + quantidade > disponivel:
                raise ValidacaoError(f"Só há {disponivel} em estoque de '{self._produtos[produto_id].descricao}'.")
        except ErroSistema as erro:
            messagebox.showwarning("Atenção", str(erro), parent=self)
            return
        self._itens.append((produto_id, quantidade))
        self._produto.set("")
        self._quantidade.set(1)
        self._recalcular()
        self._produto.focus_set()

    def _remover(self) -> None:
        indice = self._tabela.selecionado()
        if indice is not None:
            del self._itens[indice]
            self._recalcular()

    def _subtotal(self) -> int:
        return sum(self._produtos[pid].preco_venda_centavos * q for pid, q in self._itens)

    def _desconto_centavos(self) -> int:
        texto = self._desconto.get().strip()
        return reais_para_centavos(texto) if texto else 0

    def _recalcular(self) -> None:
        self._tabela.carregar([
            (i, [self._produtos[pid].descricao, q, rs(self._produtos[pid].preco_venda_centavos),
                 rs(self._produtos[pid].preco_venda_centavos * q)])
            for i, (pid, q) in enumerate(self._itens)
        ])
        try:
            total = self._subtotal() - self._desconto_centavos()
            self._total.configure(text=f"Total: {rs(total)}")
        except ErroSistema:
            self._total.configure(text="Total: desconto inválido")

    def _confirmar(self) -> None:
        try:
            cliente_id = self._cliente.id_selecionado()
            if cliente_id is None:
                raise ValidacaoError("Escolha a cliente da lista (ou cadastre na aba Clientes).")
            self.venda_id = self.ctx.vendas.registrar(
                cliente_id,
                [ItemPedido(pid, q) for pid, q in self._itens],
                tipo=self._tipo.get(),
                data=self._data.iso(),
                desconto_centavos=self._desconto_centavos(),
                observacao=self._observacao.get(),
            )
        except ErroSistema as erro:
            messagebox.showwarning("Atenção", str(erro), parent=self)
            return
        self.destroy()


class DetalheVenda(tk.Toplevel):
    def __init__(self, pai, ctx, venda_id: int) -> None:
        super().__init__(pai)
        self.ctx = ctx
        self.venda_id = venda_id
        self.title(f"Venda nº {venda_id}")
        self.transient(pai.winfo_toplevel())
        self._corpo = ttk.Frame(self, padding=16)
        self._corpo.pack(fill="both", expand=True)
        self._montar()
        centralizar(self, pai)

    def _montar(self) -> None:
        for filho in self._corpo.winfo_children():
            filho.destroy()
        v = self.ctx.vendas.obter(self.venda_id)
        corpo = self._corpo
        ttk.Label(corpo, text=f"Venda nº {v.id} · {v.cliente_nome}", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(corpo, text=f"{br(v.data)} · {TIPO[v.tipo]} · {v.situacao}"
                              + (f" · {v.observacao}" if v.observacao else ""),
                  style="Suave.TLabel").pack(anchor="w", pady=(0, ESPACO))

        itens = Tabela(corpo, [
            Coluna("produto", "Produto", 300, expandir=True),
            Coluna("qtd", "Qtd.", 60, direita=True),
            Coluna("preco", "Preço", 100, direita=True),
            Coluna("subtotal", "Subtotal", 110, direita=True),
        ], altura=6)
        itens.pack(fill="both", expand=True)
        itens.carregar([(i, [it.produto, it.quantidade, rs(it.preco_unitario_centavos), rs(it.total_centavos)])
                        for i, it in enumerate(v.itens)])

        totais = f"Subtotal {rs(v.subtotal_centavos)}"
        if v.desconto_centavos:
            totais += f" · desconto {rs(v.desconto_centavos)}"
        totais += f" · total {rs(v.total_centavos)}"
        ttk.Label(corpo, text=totais, style="Total.TLabel").pack(anchor="e", pady=ESPACO)

        if v.tipo == "fiado":
            ttk.Label(corpo, text=f"Pagamentos · pago {rs(v.pago_centavos)} · saldo {rs(v.saldo_centavos)}",
                      style="Total.TLabel").pack(anchor="w", pady=(ESPACO, 4))
            self._pagamentos = Tabela(corpo, [
                Coluna("data", "Data", 120),
                Coluna("valor", "Valor", 120, direita=True),
            ], altura=4)
            self._pagamentos.pack(fill="x")
            self._pagamentos.carregar([(p.id, [br(p.data), rs(p.valor_centavos)]) for p in v.pagamentos])

        botoes = ttk.Frame(corpo)
        botoes.pack(fill="x", pady=(2 * ESPACO, 0))
        ttk.Button(botoes, text="Fechar", command=self.destroy).pack(side="right")
        if v.tipo == "fiado" and v.status == "confirmada":
            ttk.Button(botoes, text="Estornar pagamento", command=self._estornar).pack(side="left")
            if v.saldo_centavos:
                ttk.Button(botoes, text="Receber pagamento", style="Primario.TButton",
                           command=self._receber).pack(side="left", padx=ESPACO)

    def _receber(self) -> None:
        if receber_pagamento(self, self.ctx, self.venda_id):
            self._montar()

    @protegido
    def _estornar(self) -> None:
        pagamento_id = exigir_selecao(self._pagamentos, "um pagamento")
        if confirmar(self, "Estornar o pagamento selecionado? O valor volta para o saldo devedor."):
            self.ctx.vendas.estornar_pagamento(pagamento_id)
            self.ctx.dados_mudaram()
            self._montar()

