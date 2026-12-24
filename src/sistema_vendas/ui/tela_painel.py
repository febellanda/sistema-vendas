"""Aba Painel: receita, gastos e lucro do mês numa tela só (RF22, HU07)."""

from __future__ import annotations

from tkinter import ttk

from sistema_vendas.formatos import formatar_reais as rs
from sistema_vendas.ui.componentes import (
    COR_ALERTA,
    COR_POSITIVO,
    ESPACO,
    Cartao,
    Coluna,
    SeletorMes,
    Tabela,
    protegido,
)
from sistema_vendas.ui.contexto import Tela


class TelaPainel(Tela):
    titulo = "Painel"

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai, ctx)
        topo = ttk.Frame(self)
        topo.pack(fill="x", pady=(0, 2 * ESPACO))
        ttk.Label(topo, text="Resultado do mês", style="Titulo.TLabel").pack(side="left")
        self._mes = SeletorMes(topo, ao_mudar=self.atualizar)
        self._mes.pack(side="right")

        cartoes = ttk.Frame(self)
        cartoes.pack(fill="x")
        self._receita = Cartao(cartoes, "Receita (vendas do mês)")
        self._gastos = Cartao(cartoes, "Gastos do mês")
        self._lucro = Cartao(cartoes, "Lucro do mês")
        for i, cartao in enumerate((self._receita, self._gastos, self._lucro)):
            cartao.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else ESPACO, 0))
            cartoes.columnconfigure(i, weight=1)

        secundarios = ttk.Frame(self)
        secundarios.pack(fill="x", pady=ESPACO)
        self._qtd = Cartao(secundarios, "Vendas confirmadas")
        self._recebido = Cartao(secundarios, "Recebido de fiado no mês")
        self._a_receber = Cartao(secundarios, "Total a receber (fiado)")
        for i, cartao in enumerate((self._qtd, self._recebido, self._a_receber)):
            cartao.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else ESPACO, 0))
            secundarios.columnconfigure(i, weight=1)

        listas = ttk.Frame(self)
        listas.pack(fill="both", expand=True, pady=(ESPACO, 0))
        listas.columnconfigure((0, 1), weight=1, uniform="metade")
        listas.rowconfigure(1, weight=1)

        ttk.Label(listas, text="Gastos por categoria", style="Suave.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(listas, text="Produtos mais vendidos", style="Suave.TLabel").grid(
            row=0, column=1, sticky="w", padx=(ESPACO, 0))
        self._por_categoria = Tabela(listas, [
            Coluna("categoria", "Categoria", 180, expandir=True),
            Coluna("valor", "Valor", 110, direita=True),
        ], altura=6)
        self._por_categoria.grid(row=1, column=0, sticky="nsew")
        self._mais_vendidos = Tabela(listas, [
            Coluna("produto", "Produto", 220, expandir=True),
            Coluna("qtd", "Qtd.", 50, direita=True),
            Coluna("total", "Total", 100, direita=True),
        ], altura=6)
        self._mais_vendidos.grid(row=1, column=1, sticky="nsew", padx=(ESPACO, 0))

        self._alertas = ttk.Label(self, style="Suave.TLabel", justify="left")
        self._alertas.pack(anchor="w", pady=(ESPACO, 0))
        self.atualizar()

    @protegido
    def atualizar(self) -> None:
        resumo = self.ctx.relatorios.resumo_mensal(self._mes.ano, self._mes.mes)
        self._receita.definir(rs(resumo.receita_centavos))
        self._gastos.definir(rs(resumo.gastos_centavos))
        self._lucro.definir(rs(resumo.lucro_centavos), COR_POSITIVO if resumo.lucro_centavos >= 0 else COR_ALERTA)
        self._qtd.definir(str(resumo.quantidade_vendas))
        self._recebido.definir(rs(resumo.recebido_fiado_centavos))
        self._a_receber.definir(rs(resumo.a_receber_total_centavos),
                                COR_ALERTA if resumo.a_receber_total_centavos else None)
        self._por_categoria.carregar([(i, [n, rs(v)]) for i, (n, v) in enumerate(resumo.gastos_por_categoria)])
        self._mais_vendidos.carregar([
            (i, [n, q, rs(t)]) for i, (n, q, t) in enumerate(resumo.produtos_mais_vendidos)
        ])
        repor = self.ctx.produtos.abaixo_do_minimo()
        devedores = self.ctx.vendas.devedores()
        avisos = []
        if repor:
            avisos.append(f"Repor estoque: {', '.join(p.descricao for p in repor[:4])}"
                          + (" e outros" if len(repor) > 4 else ""))
        if devedores:
            avisos.append(f"{len(devedores)} cliente(s) com fiado em aberto, somando "
                          f"{rs(sum(d.saldo_centavos for d in devedores))}")
        self._alertas.configure(text="\n".join(avisos))
