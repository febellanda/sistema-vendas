"""Aba Gastos (RF20, RF21)."""

from __future__ import annotations

import tkinter as tk
from tkinter import simpledialog, ttk

from sistema_vendas.erros import ValidacaoError
from sistema_vendas.formatos import formatar_reais as rs
from sistema_vendas.formatos import iso_para_data_br as br
from sistema_vendas.formatos import limites_do_mes
from sistema_vendas.ui.componentes import (
    ESPACO,
    Campo,
    Coluna,
    Formulario,
    SeletorMes,
    Tabela,
    barra_botoes,
    centralizar,
    confirmar,
    exigir_selecao,
    protegido,
)
from sistema_vendas.ui.contexto import Tela

TODAS = "Todas as categorias"


class TelaGastos(Tela):
    titulo = "Gastos"

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai, ctx)
        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(0, ESPACO))
        ttk.Label(filtros, text="Mês:").pack(side="left")
        self._mes = SeletorMes(filtros, ao_mudar=self.atualizar)
        self._mes.pack(side="left", padx=(4, 2 * ESPACO))
        ttk.Label(filtros, text="Categoria:").pack(side="left")
        self._categoria = ttk.Combobox(filtros, state="readonly", width=24)
        self._categoria.pack(side="left", padx=4)
        self._categoria.bind("<<ComboboxSelected>>", lambda _e: self.atualizar())
        self._total = ttk.Label(filtros, style="Total.TLabel")
        self._total.pack(side="right")

        barra_botoes(self, [
            ("Novo gasto", self.novo, "Primario.TButton"),
            ("Excluir gasto", self.excluir),
            ("Categorias", self.categorias),
        ]).pack(fill="x", pady=(0, ESPACO))

        self._tabela = Tabela(self, [
            Coluna("data", "Data", 100),
            Coluna("categoria", "Categoria", 180),
            Coluna("descricao", "Descrição", 320, expandir=True),
            Coluna("valor", "Valor", 120, direita=True),
        ], altura=18)
        self._tabela.pack(fill="both", expand=True)
        self.atualizar()

    def _opcoes_categoria(self) -> list[tuple[int, str]]:
        return [(c.id, c.nome) for c in self.ctx.gastos.categorias()]

    @protegido
    def atualizar(self) -> None:
        opcoes = self._opcoes_categoria()
        atual = self._categoria.get() or TODAS
        self._categoria["values"] = [TODAS] + [n for _, n in opcoes]
        self._categoria.set(atual if atual in self._categoria["values"] else TODAS)
        categoria_id = next((i for i, n in opcoes if n == self._categoria.get()), None)

        inicio, fim = limites_do_mes(self._mes.ano, self._mes.mes)
        gastos = self.ctx.gastos.listar(inicio, fim, categoria_id)
        self._tabela.carregar([(g.id, [br(g.data), g.categoria, g.descricao, rs(g.valor_centavos)]) for g in gastos])
        self._total.configure(text=f"Total: {rs(sum(g.valor_centavos for g in gastos))}")

    def novo(self) -> None:
        def salvar(v):
            return self.ctx.gastos.registrar(v["categoria"], v["valor"], v["descricao"], v["data"])

        janela = Formulario(self, "Novo gasto", [
            Campo("categoria", "Categoria", "escolha", obrigatorio=True, opcoes=self._opcoes_categoria()),
            Campo("valor", "Valor (R$)", "dinheiro", obrigatorio=True),
            Campo("descricao", "Descrição", dica="ex.: gasolina para entregas"),
            Campo("data", "Data", "data"),
        ], salvar)
        self.wait_window(janela)
        if janela.resultado:
            self.ctx.dados_mudaram()

    @protegido
    def excluir(self) -> None:
        gasto_id = exigir_selecao(self._tabela, "um gasto")
        if confirmar(self, "Excluir o gasto selecionado?"):
            self.ctx.gastos.excluir(gasto_id)
            self.ctx.dados_mudaram()

    def categorias(self) -> None:
        GerenciarCategorias(self, self.ctx)


class GerenciarCategorias(tk.Toplevel):
    def __init__(self, pai, ctx) -> None:
        super().__init__(pai)
        self.ctx = ctx
        self.title("Categorias de gasto")
        self.transient(pai.winfo_toplevel())
        corpo = ttk.Frame(self, padding=16)
        corpo.pack(fill="both", expand=True)
        self._tabela = Tabela(corpo, [Coluna("nome", "Categoria", 260, expandir=True)], altura=10)
        self._tabela.pack(fill="both", expand=True)
        barra_botoes(corpo, [
            ("Nova", self.nova, "Primario.TButton"),
            ("Renomear", self.renomear),
            ("Excluir", self.excluir),
            ("Fechar", self.destroy),
        ]).pack(fill="x", pady=(ESPACO, 0))
        self._carregar()
        centralizar(self, pai)

    def _carregar(self) -> None:
        self._tabela.carregar([(c.id, [c.nome]) for c in self.ctx.gastos.categorias()])

    def _pedir_nome(self, titulo: str, atual: str = "") -> str:
        nome = simpledialog.askstring(titulo, "Nome da categoria:", initialvalue=atual, parent=self)
        if nome is None:
            raise _Cancelado
        return nome

    @protegido
    def nova(self) -> None:
        try:
            self.ctx.gastos.criar_categoria(self._pedir_nome("Nova categoria"))
        except _Cancelado:
            return
        self._carregar()
        self.ctx.dados_mudaram()

    @protegido
    def renomear(self) -> None:
        categoria_id = exigir_selecao(self._tabela, "uma categoria")
        atual = next(c.nome for c in self.ctx.gastos.categorias() if c.id == categoria_id)
        try:
            self.ctx.gastos.renomear_categoria(categoria_id, self._pedir_nome("Renomear categoria", atual))
        except _Cancelado:
            return
        self._carregar()
        self.ctx.dados_mudaram()

    @protegido
    def excluir(self) -> None:
        categoria_id = exigir_selecao(self._tabela, "uma categoria")
        if confirmar(self, "Excluir a categoria selecionada?"):
            self.ctx.gastos.excluir_categoria(categoria_id)
            self._carregar()
            self.ctx.dados_mudaram()


class _Cancelado(ValidacaoError):
    """Uso interno: o vendedor fechou a caixa de diálogo sem responder."""
