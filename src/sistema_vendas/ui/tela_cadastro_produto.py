"""Aba Cadastrar produto (RF05)."""

from __future__ import annotations

from tkinter import ttk

from sistema_vendas.ui.componentes import ESPACO, GradeCampos, barra_botoes, protegido
from sistema_vendas.ui.contexto import Tela
from sistema_vendas.ui.tela_produtos import campos_produto, cadastrar_produto


class TelaCadastroProduto(Tela):
    titulo = "Cadastrar produto"

    def __init__(self, pai, ctx) -> None:
        super().__init__(pai, ctx)
        ttk.Label(self, text="Novo produto", style="Titulo.TLabel").pack(anchor="w", pady=(0, ESPACO))
        self._grade = GradeCampos(self, campos_produto())
        self._grade.pack(anchor="w")
        self._grade.ao_apertar_enter(self.salvar)
        barra_botoes(self, [
            ("Salvar produto", self.salvar, "Primario.TButton"),
            ("Limpar", self.limpar),
        ]).pack(anchor="w", pady=(ESPACO, 0))
        self._mensagem = ttk.Label(self, style="Suave.TLabel")
        self._mensagem.pack(anchor="w", pady=(ESPACO, 0))

    def atualizar(self) -> None:
        """Não mexe no formulário: trocar de aba não apaga o que foi digitado."""

    @protegido
    def salvar(self) -> None:
        valores = self._grade.ler()
        cadastrar_produto(self.ctx, valores)
        self.limpar()
        self._mensagem.configure(
            text=f"\'{valores['nome']}\' cadastrado. Para lançar o estoque, use a aba Produtos e estoque.")
        self.ctx.dados_mudaram()

    def limpar(self) -> None:
        self._grade.limpar()
        self._mensagem.configure(text="")
        self._grade.focar_primeiro()
