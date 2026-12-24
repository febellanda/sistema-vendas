"""Componentes reutilizáveis da interface Tkinter."""

from __future__ import annotations

import functools
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from tkinter import messagebox, ttk
from typing import Any

from sistema_vendas.erros import ErroSistema, ValidacaoError
from sistema_vendas.formatos import (
    NOMES_MESES,
    data_br_para_iso,
    formatar_reais_campo,
    iso_para_data_br,
    reais_para_centavos,
)

ESPACO = 8
COR_FUNDO = "#FAF7F2"
COR_CARTAO = "#FFFFFF"
COR_BORDA = "#DDD5C8"
COR_TEXTO = "#2B2622"
COR_SUAVE = "#6F665C"
COR_DESTAQUE = "#8A5A2B"
COR_ALERTA = "#B3261E"
COR_POSITIVO = "#2E7D32"
COR_LINHA_ALERTA = "#FBE9E7"


def _escolher_familia(raiz: tk.Tk) -> str:
    """Primeira fonte disponível do computador, da mais agradável para a mais comum."""
    instaladas = set(tkfont.families(raiz))
    for familia in ("Segoe UI", "Helvetica Neue", "Noto Sans", "DejaVu Sans", "Arial"):
        if familia in instaladas:
            return familia
    return "TkDefaultFont"


def configurar_estilo(raiz: tk.Tk) -> None:
    familia = _escolher_familia(raiz)
    # A fonte padrão é trocada nas fontes nomeadas do Tk (e não com option_add),
    # senão ela sobrescreve as fontes definidas nos estilos abaixo.
    for nome in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(nome).configure(family=familia, size=10)
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")
    raiz.configure(background=COR_FUNDO)
    estilo.configure(".", background=COR_FUNDO, foreground=COR_TEXTO)
    estilo.configure("TNotebook", background=COR_FUNDO, borderwidth=0)
    estilo.configure("TNotebook.Tab", padding=(16, 7), font=(familia, 10, "bold"))
    estilo.map("TNotebook.Tab", background=[("selected", COR_CARTAO)], foreground=[("selected", COR_DESTAQUE)])
    estilo.configure("Treeview", rowheight=26, background=COR_CARTAO, fieldbackground=COR_CARTAO)
    estilo.configure("Treeview.Heading", font=(familia, 10, "bold"), background="#EFE8DD", relief="flat")
    estilo.map("Treeview", background=[("selected", "#E3CBA8")], foreground=[("selected", COR_TEXTO)])
    estilo.configure("TButton", padding=(10, 5))
    estilo.configure("Primario.TButton", font=(familia, 10, "bold"), foreground="#FFFFFF", background=COR_DESTAQUE)
    estilo.map("Primario.TButton", background=[("active", "#6F4720"), ("disabled", "#C9B59E")])
    estilo.configure("Cartao.TFrame", background=COR_CARTAO, relief="solid", borderwidth=1, bordercolor=COR_BORDA)
    estilo.configure("Cartao.TLabel", background=COR_CARTAO)
    estilo.configure("Rotulo.TLabel", background=COR_CARTAO, foreground=COR_SUAVE, font=(familia, 9))
    estilo.configure("Numero.TLabel", background=COR_CARTAO, font=(familia, 18, "bold"))
    estilo.configure("Titulo.TLabel", font=(familia, 14, "bold"))
    estilo.configure("Suave.TLabel", foreground=COR_SUAVE)
    estilo.configure("Total.TLabel", font=(familia, 12, "bold"))
    estilo.configure("TotalGrande.TLabel", font=(familia, 16, "bold"), foreground=COR_DESTAQUE)
    estilo.configure("TLabelframe", background=COR_FUNDO)
    estilo.configure("TLabelframe.Label", font=(familia, 10, "bold"), foreground=COR_DESTAQUE)


def protegido(metodo: Callable) -> Callable:
    """Mostra erros esperados (ErroSistema) numa janela em vez de travar a tela.

    Devolve True quando a ação deu certo e False quando houve erro.
    """

    @functools.wraps(metodo)
    def envolvido(self, *args, **kwargs):
        try:
            resultado = metodo(self, *args, **kwargs)
        except ErroSistema as erro:
            messagebox.showwarning("Atenção", str(erro), parent=_janela(self))
            return False
        return True if resultado is None else resultado

    return envolvido


def _janela(widget: Any) -> tk.Misc | None:
    return widget.winfo_toplevel() if isinstance(widget, tk.Misc) else None


def confirmar(pai: tk.Misc, pergunta: str, titulo: str = "Confirmar") -> bool:
    return messagebox.askyesno(titulo, pergunta, parent=pai.winfo_toplevel())


def avisar(pai: tk.Misc, mensagem: str, titulo: str = "Pronto") -> None:
    messagebox.showinfo(titulo, mensagem, parent=pai.winfo_toplevel())


# ---- tabela -------------------------------------------------------------


@dataclass(frozen=True)
class Coluna:
    chave: str
    titulo: str
    largura: int = 120
    direita: bool = False
    expandir: bool = False


class Tabela(ttk.Frame):
    """Treeview com barra de rolagem, carregada com (id, valores)."""

    def __init__(self, pai: tk.Misc, colunas: Sequence[Coluna], altura: int = 12) -> None:
        super().__init__(pai)
        self._tree = ttk.Treeview(self, columns=[c.chave for c in colunas], show="headings",
                                  height=altura, selectmode="browse")
        for coluna in colunas:
            self._tree.heading(coluna.chave, text=coluna.titulo, anchor="e" if coluna.direita else "w")
            self._tree.column(coluna.chave, width=coluna.largura, minwidth=50,
                              anchor="e" if coluna.direita else "w", stretch=coluna.expandir)
        rolagem = ttk.Scrollbar(self, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=rolagem.set)
        self._tree.tag_configure("alerta", background=COR_LINHA_ALERTA)
        self._tree.tag_configure("inativo", foreground="#9A9187")
        self._tree.grid(row=0, column=0, sticky="nsew")
        rolagem.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def carregar(self, linhas: Sequence[tuple[Any, Sequence[Any]] | tuple[Any, Sequence[Any], str]]) -> None:
        selecionado = self.selecionado()
        self._tree.delete(*self._tree.get_children())
        for linha in linhas:
            iid, valores = linha[0], linha[1]
            tags = (linha[2],) if len(linha) > 2 and linha[2] else ()
            self._tree.insert("", "end", iid=str(iid), values=list(valores), tags=tags)
        if selecionado is not None and self._tree.exists(str(selecionado)):
            self._tree.selection_set(str(selecionado))

    def selecionado(self) -> int | None:
        selecao = self._tree.selection()
        return int(selecao[0]) if selecao else None

    def ao_selecionar(self, acao: Callable[[], None]) -> None:
        self._tree.bind("<<TreeviewSelect>>", lambda _e: acao())

    def ao_clicar_duas_vezes(self, acao: Callable[[], None]) -> None:
        self._tree.bind("<Double-1>", lambda _e: acao() if self.selecionado() is not None else None)

    def ids(self) -> list[int]:
        return [int(i) for i in self._tree.get_children()]


def exigir_selecao(tabela: Tabela, o_que: str) -> int:
    identificador = tabela.selecionado()
    if identificador is None:
        raise ValidacaoError(f"Selecione {o_que} na lista primeiro.")
    return identificador


# ---- campos ---------------------------------------------------------------


class ComboBusca(ttk.Combobox):
    """Combobox que filtra as opções enquanto o vendedor digita."""

    def __init__(self, pai: tk.Misc, opcoes: Sequence[tuple[int, str]] = (), largura: int = 40) -> None:
        super().__init__(pai, width=largura)
        self._opcoes: list[tuple[int, str]] = []
        self.definir_opcoes(opcoes)
        self.bind("<KeyRelease>", self._filtrar)

    def definir_opcoes(self, opcoes: Sequence[tuple[int, str]]) -> None:
        self._opcoes = list(opcoes)
        self["values"] = [rotulo for _, rotulo in self._opcoes]

    def _filtrar(self, evento: tk.Event) -> None:
        if evento.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        termo = self.get().strip().lower()
        self["values"] = [r for _, r in self._opcoes if termo in r.lower()] if termo else \
            [r for _, r in self._opcoes]

    def id_selecionado(self) -> int | None:
        texto = self.get().strip()
        for identificador, rotulo in self._opcoes:
            if rotulo == texto:
                return identificador
        candidatos = [i for i, r in self._opcoes if texto and texto.lower() in r.lower()]
        return candidatos[0] if len(candidatos) == 1 else None

    def selecionar_id(self, identificador: int) -> None:
        for i, rotulo in self._opcoes:
            if i == identificador:
                self.set(rotulo)
                return


class SeletorMes(ttk.Frame):
    """Escolha de mês e ano."""

    def __init__(self, pai: tk.Misc, ao_mudar: Callable[[], None] | None = None) -> None:
        super().__init__(pai)
        hoje = date.today()
        self._mes = ttk.Combobox(self, values=list(NOMES_MESES), state="readonly", width=11)
        self._mes.current(hoje.month - 1)
        self._ano = ttk.Spinbox(self, from_=2020, to=2100, width=6)
        self._ano.set(hoje.year)
        self._mes.pack(side="left")
        self._ano.pack(side="left", padx=(ESPACO // 2, 0))
        if ao_mudar:
            self._mes.bind("<<ComboboxSelected>>", lambda _e: ao_mudar())
            self._ano.configure(command=ao_mudar)
            self._ano.bind("<Return>", lambda _e: ao_mudar())

    @property
    def mes(self) -> int:
        return self._mes.current() + 1

    @property
    def ano(self) -> int:
        try:
            return int(self._ano.get())
        except ValueError:
            raise ValidacaoError("Ano inválido.") from None


class CampoData(ttk.Entry):
    """Campo de data em dd/mm/aaaa, preenchido com hoje."""

    def __init__(self, pai: tk.Misc, iso: str | None = None, largura: int = 12) -> None:
        super().__init__(pai, width=largura)
        self.insert(0, iso_para_data_br(iso) if iso else date.today().strftime("%d/%m/%Y"))

    def iso(self) -> str:
        return data_br_para_iso(self.get())

    def definir(self, iso: str) -> None:
        self.delete(0, "end")
        self.insert(0, iso_para_data_br(iso))


# ---- formulário genérico --------------------------------------------------


@dataclass
class Campo:
    chave: str
    rotulo: str
    tipo: str = "texto"  # texto | dinheiro | inteiro | data | escolha | marcar
    valor: Any = None
    obrigatorio: bool = False
    opcoes: Sequence[tuple[int, str]] = field(default_factory=tuple)
    dica: str = ""


class GradeCampos(ttk.Frame):
    """Campos de cadastro em grade, usados em janelas (Formulario) e dentro de abas."""

    def __init__(self, pai: tk.Misc, campos: Sequence[Campo]) -> None:
        super().__init__(pai)
        self._campos = list(campos)
        self._widgets: dict[str, Any] = {}
        for linha, campo in enumerate(self._campos):
            rotulo = campo.rotulo + (" *" if campo.obrigatorio else "")
            if campo.tipo != "marcar":
                ttk.Label(self, text=rotulo).grid(row=linha, column=0, sticky="w", pady=ESPACO // 2,
                                                  padx=(0, ESPACO))
            widget = self._criar_widget(campo)
            widget.grid(row=linha, column=1, sticky="we", pady=ESPACO // 2)
            if campo.dica:
                ttk.Label(self, text=campo.dica, style="Suave.TLabel").grid(row=linha, column=2, sticky="w",
                                                                            padx=(ESPACO, 0))
            self._widgets[campo.chave] = widget
        self.columnconfigure(1, weight=1)

    def focar_primeiro(self) -> None:
        primeiro = next(iter(self._widgets.values()), None)
        if primeiro is not None:
            primeiro.focus_set()

    def ao_apertar_enter(self, acao: Callable[[], Any]) -> None:
        for widget in self._widgets.values():
            widget.bind("<Return>", lambda _e: acao())

    def preencher(self, valores: dict[str, str]) -> None:
        """Escreve texto em campos de entrada (texto, dinheiro e inteiro)."""
        for chave, texto in valores.items():
            self._widgets[chave].delete(0, "end")
            self._widgets[chave].insert(0, texto)

    def ler_texto(self, chave: str) -> str:
        return self._widgets[chave].get()

    def limpar(self) -> None:
        """Esvazia os campos de entrada (texto, dinheiro e inteiro)."""
        self.preencher({c.chave: "" for c in self._campos if c.tipo in ("texto", "dinheiro", "inteiro")})

    def _criar_widget(self, campo: Campo) -> Any:
        if campo.tipo == "data":
            return CampoData(self, campo.valor)
        if campo.tipo == "escolha":
            combo = ComboBusca(self, campo.opcoes, largura=32)
            if campo.valor is not None:
                combo.selecionar_id(campo.valor)
            return combo
        if campo.tipo == "marcar":
            variavel = tk.BooleanVar(value=bool(campo.valor))
            caixa = ttk.Checkbutton(self, text=campo.rotulo, variable=variavel)
            caixa.variavel = variavel  # type: ignore[attr-defined]
            return caixa
        entrada = ttk.Entry(self, width=34)
        if campo.valor not in (None, ""):
            texto = formatar_reais_campo(campo.valor) if campo.tipo == "dinheiro" else str(campo.valor)
            entrada.insert(0, texto)
        return entrada

    def ler(self) -> dict[str, Any]:
        valores: dict[str, Any] = {}
        for campo in self._campos:
            widget = self._widgets[campo.chave]
            if campo.tipo == "marcar":
                valores[campo.chave] = widget.variavel.get()
                continue
            if campo.tipo == "escolha":
                valor = widget.id_selecionado()
                if valor is None and (campo.obrigatorio or widget.get().strip()):
                    raise ValidacaoError(f"Escolha uma opção válida em '{campo.rotulo}'.")
                valores[campo.chave] = valor
                continue
            if campo.tipo == "data":
                valores[campo.chave] = widget.iso()
                continue
            texto = widget.get().strip()
            if not texto:
                if campo.obrigatorio:
                    raise ValidacaoError(f"Preencha o campo '{campo.rotulo}'.")
                valores[campo.chave] = 0 if campo.tipo in ("dinheiro", "inteiro") else ""
                continue
            if campo.tipo == "dinheiro":
                valores[campo.chave] = reais_para_centavos(texto)
            elif campo.tipo == "inteiro":
                try:
                    valores[campo.chave] = int(texto)
                except ValueError:
                    raise ValidacaoError(f"'{campo.rotulo}' deve ser um número inteiro.") from None
            else:
                valores[campo.chave] = texto
        return valores


class Formulario(tk.Toplevel):
    """Janela modal de cadastro. `ao_salvar` recebe os valores já convertidos.

    Se `ao_salvar` lançar ErroSistema, a mensagem aparece e a janela continua aberta.
    """

    def __init__(self, pai: tk.Misc, titulo: str, campos: Sequence[Campo],
                 ao_salvar: Callable[[dict[str, Any]], Any], texto_botao: str = "Salvar") -> None:
        super().__init__(pai)
        self.title(titulo)
        self.configure(background=COR_FUNDO)
        self.resizable(False, False)
        self.transient(pai.winfo_toplevel())
        self._ao_salvar = ao_salvar
        self.resultado: Any = None

        self._grade = GradeCampos(self, campos)
        self._grade.configure(padding=2 * ESPACO)
        self._grade.pack(fill="both", expand=True)

        botoes = ttk.Frame(self, padding=(2 * ESPACO, 0, 2 * ESPACO, 2 * ESPACO))
        botoes.pack(fill="x")
        ttk.Button(botoes, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botoes, text=texto_botao, style="Primario.TButton", command=self._salvar).pack(
            side="right", padx=(0, ESPACO))
        self.bind("<Return>", lambda _e: self._salvar())
        self.bind("<Escape>", lambda _e: self.destroy())

        self._grade.focar_primeiro()
        self.grab_set()
        _centralizar(self, pai)

    def _salvar(self) -> None:
        try:
            self.resultado = self._ao_salvar(self._grade.ler())
        except ErroSistema as erro:
            messagebox.showwarning("Atenção", str(erro), parent=self)
            return
        self.destroy()


def _centralizar(janela: tk.Toplevel, pai: tk.Misc) -> None:
    janela.update_idletasks()
    raiz = pai.winfo_toplevel()
    x = raiz.winfo_rootx() + (raiz.winfo_width() - janela.winfo_width()) // 2
    y = raiz.winfo_rooty() + (raiz.winfo_height() - janela.winfo_height()) // 3
    janela.geometry(f"+{max(x, 0)}+{max(y, 0)}")


def centralizar(janela: tk.Toplevel, pai: tk.Misc) -> None:
    _centralizar(janela, pai)


def barra_botoes(pai: tk.Misc, botoes: Sequence[tuple[str, Callable[[], Any]] | tuple[str, Callable[[], Any], str]]) -> ttk.Frame:
    quadro = ttk.Frame(pai)
    for definicao in botoes:
        texto, acao = definicao[0], definicao[1]
        estilo = definicao[2] if len(definicao) > 2 else "TButton"
        ttk.Button(quadro, text=texto, command=acao, style=estilo).pack(side="left", padx=(0, ESPACO))
    return quadro


class Cartao(ttk.Frame):
    """Caixa com um rótulo pequeno e um número grande (painel)."""

    def __init__(self, pai: tk.Misc, rotulo: str) -> None:
        super().__init__(pai, style="Cartao.TFrame", padding=(2 * ESPACO, ESPACO + 4))
        ttk.Label(self, text=rotulo, style="Rotulo.TLabel").pack(anchor="w")
        self._valor = ttk.Label(self, text="—", style="Numero.TLabel")
        self._valor.pack(anchor="w")

    def definir(self, texto: str, cor: str | None = None) -> None:
        self._valor.configure(text=texto, foreground=cor or COR_TEXTO)
