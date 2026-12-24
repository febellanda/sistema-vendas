"""Aba Relatórios: gera os PDFs e abre para imprimir (RF23, RF24, HU08)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from tkinter import ttk

from sistema_vendas.formatos import hoje_iso, nome_mes
from sistema_vendas.relatorios import pdf_devedores, pdf_estoque, pdf_gastos, pdf_resumo_mensal, pdf_vendas
from sistema_vendas.ui.componentes import ESPACO, CampoData, SeletorMes, avisar, protegido
from sistema_vendas.ui.contexto import Tela


def abrir_arquivo(caminho: Path) -> None:
    """Abre o PDF no leitor padrão do computador (para imprimir ou conferir)."""
    if sys.platform.startswith("win"):
        os.startfile(caminho)  # type: ignore[attr-defined]  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(caminho)])  # noqa: S603, S607
    else:
        subprocess.Popen(["xdg-open", str(caminho)])  # noqa: S603, S607


class TelaRelatorios(Tela):
    titulo = "Relatórios"

    def __init__(self, pai, ctx, abrir=abrir_arquivo) -> None:
        super().__init__(pai, ctx)
        self._abrir = abrir
        ttk.Label(self, text="Relatórios em PDF", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(self, text=f"Os arquivos ficam guardados em: {ctx.config.pasta_relatorios}",
                  style="Suave.TLabel").pack(anchor="w", pady=(0, 2 * ESPACO))

        mensal = ttk.LabelFrame(self, text="Resumo do mês (receita, gastos, lucro)", padding=ESPACO + 4)
        mensal.pack(fill="x", pady=(0, ESPACO))
        self._mes = SeletorMes(mensal)
        self._mes.pack(side="left")
        ttk.Button(mensal, text="Gerar PDF", style="Primario.TButton",
                   command=self.resumo_mensal).pack(side="left", padx=ESPACO)

        periodo = ttk.LabelFrame(self, text="Vendas e gastos por período", padding=ESPACO + 4)
        periodo.pack(fill="x", pady=(0, ESPACO))
        hoje = hoje_iso()
        ttk.Label(periodo, text="De:").pack(side="left")
        self._de = CampoData(periodo, hoje[:8] + "01")
        self._de.pack(side="left", padx=(4, ESPACO))
        ttk.Label(periodo, text="Até:").pack(side="left")
        self._ate = CampoData(periodo, hoje)
        self._ate.pack(side="left", padx=(4, ESPACO))
        ttk.Button(periodo, text="PDF de vendas", command=self.vendas).pack(side="left", padx=(ESPACO, 4))
        ttk.Button(periodo, text="PDF de gastos", command=self.gastos).pack(side="left")

        situacao = ttk.LabelFrame(self, text="Situação de hoje", padding=ESPACO + 4)
        situacao.pack(fill="x")
        ttk.Button(situacao, text="PDF de estoque", command=self.estoque).pack(side="left")
        ttk.Button(situacao, text="PDF de devedores", command=self.devedores).pack(side="left", padx=ESPACO)

    def atualizar(self) -> None:
        """Esta aba não mostra dados que mudam; nada a recarregar."""

    def _caminho(self, nome: str) -> Path:
        self.ctx.config.pasta_relatorios.mkdir(parents=True, exist_ok=True)
        return self.ctx.config.pasta_relatorios / nome

    def _concluir(self, caminho: Path) -> None:
        avisar(self, f"Relatório salvo em:\n{caminho}")
        self._abrir(caminho)

    @protegido
    def resumo_mensal(self) -> None:
        ano, mes = self._mes.ano, self._mes.mes
        caminho = self._caminho(f"resumo-{ano}-{mes:02d}-{nome_mes(mes).lower()}.pdf")
        self._concluir(pdf_resumo_mensal(self.ctx.con, ano, mes, caminho))

    @protegido
    def vendas(self) -> None:
        inicio, fim = self._de.iso(), self._ate.iso()
        self._concluir(pdf_vendas(self.ctx.con, inicio, fim, self._caminho(f"vendas-{inicio}-a-{fim}.pdf")))

    @protegido
    def gastos(self) -> None:
        inicio, fim = self._de.iso(), self._ate.iso()
        self._concluir(pdf_gastos(self.ctx.con, inicio, fim, self._caminho(f"gastos-{inicio}-a-{fim}.pdf")))

    @protegido
    def estoque(self) -> None:
        self._concluir(pdf_estoque(self.ctx.con, self._caminho(f"estoque-{hoje_iso()}.pdf")))

    @protegido
    def devedores(self) -> None:
        self._concluir(pdf_devedores(self.ctx.con, self._caminho(f"devedores-{hoje_iso()}.pdf")))

