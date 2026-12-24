"""Montagem genérica de PDFs A4: título, período, data de emissão e paginação (RNF09).

Os geradores descrevem o conteúdo como uma lista de blocos (Destaques, Secao,
Tabela, Texto); este módulo cuida só da aparência.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MARGEM = 18 * mm
LARGURA_UTIL = A4[0] - 2 * MARGEM
COR_TEXTO = colors.HexColor("#222222")
COR_SUAVE = colors.HexColor("#666666")
COR_LINHA = colors.HexColor("#CCCCCC")
COR_FUNDO = colors.HexColor("#F2EEE8")


@dataclass
class Destaques:
    """Números principais em caixas lado a lado (ex.: receita, gastos, lucro)."""

    itens: list[tuple[str, str]]


@dataclass
class Secao:
    titulo: str


@dataclass
class Texto:
    texto: str


@dataclass
class Tabela:
    colunas: list[str]
    linhas: list[list[str]]
    direita: set[int] = field(default_factory=set)       # índices de colunas numéricas
    larguras: list[float] | None = None                   # proporções, somando 1
    total: list[str] | None = None                        # linha de total em negrito
    vazio: str = "Nenhum registro no período."


Bloco = Destaques | Secao | Texto | Tabela


def _estilos() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle("titulo", parent=base["Title"], fontSize=18, leading=22,
                                 alignment=0, textColor=COR_TEXTO, spaceAfter=2),
        "periodo": ParagraphStyle("periodo", parent=base["Normal"], fontSize=10.5, textColor=COR_SUAVE),
        "secao": ParagraphStyle("secao", parent=base["Heading2"], fontSize=12.5, textColor=COR_TEXTO,
                                spaceBefore=12, spaceAfter=6),
        "texto": ParagraphStyle("texto", parent=base["Normal"], fontSize=10, leading=13, textColor=COR_TEXTO),
        "celula": ParagraphStyle("celula", parent=base["Normal"], fontSize=9.5, leading=12, textColor=COR_TEXTO),
        "celula_dir": ParagraphStyle("celula_dir", parent=base["Normal"], fontSize=9.5, leading=12,
                                     textColor=COR_TEXTO, alignment=TA_RIGHT),
        "rotulo": ParagraphStyle("rotulo", parent=base["Normal"], fontSize=9, textColor=COR_SUAVE),
        "numero": ParagraphStyle("numero", parent=base["Normal"], fontSize=15, leading=19,
                                 fontName="Helvetica-Bold", textColor=COR_TEXTO),
    }


def _escapar(texto: str) -> str:
    return str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class _CanvasNumerado(canvas.Canvas):
    """Canvas que conhece o total de páginas para escrever "Página X de Y"."""

    def __init__(self, *args, rodape: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._paginas: list[dict] = []
        self._rodape = rodape

    def showPage(self):  # noqa: N802 (nome definido pelo reportlab)
        self._paginas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._paginas)
        for estado in self._paginas:
            self.__dict__.update(estado)
            self._desenhar_rodape(total)
            super().showPage()
        super().save()

    def _desenhar_rodape(self, total: int) -> None:
        self.saveState()
        self.setStrokeColor(COR_LINHA)
        self.line(MARGEM, 13 * mm, A4[0] - MARGEM, 13 * mm)
        self.setFont("Helvetica", 8.5)
        self.setFillColor(COR_SUAVE)
        self.drawString(MARGEM, 9 * mm, self._rodape)
        self.drawRightString(A4[0] - MARGEM, 9 * mm, f"Página {self._pageNumber} de {total}")
        self.restoreState()


def _tabela(bloco: Tabela, estilos: dict[str, ParagraphStyle]) -> Table | Paragraph:
    if not bloco.linhas:
        return Paragraph(_escapar(bloco.vazio), estilos["texto"])

    def celula(valor: str, coluna: int, negrito: bool = False) -> Paragraph:
        estilo = estilos["celula_dir"] if coluna in bloco.direita else estilos["celula"]
        texto = _escapar(valor)
        return Paragraph(f"<b>{texto}</b>" if negrito else texto, estilo)

    dados = [[celula(c, i, negrito=True) for i, c in enumerate(bloco.colunas)]]
    dados += [[celula(v, i) for i, v in enumerate(linha)] for linha in bloco.linhas]
    if bloco.total:
        dados.append([celula(v, i, negrito=True) for i, v in enumerate(bloco.total)])

    n = len(bloco.colunas)
    proporcoes = bloco.larguras or [1 / n] * n
    tabela = Table(dados, colWidths=[p * LARGURA_UTIL for p in proporcoes], repeatRows=1)
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), COR_FUNDO),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, COR_TEXTO),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, COR_LINHA),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if bloco.total:
        estilo += [("LINEABOVE", (0, -1), (-1, -1), 0.8, COR_TEXTO), ("BACKGROUND", (0, -1), (-1, -1), COR_FUNDO)]
    tabela.setStyle(TableStyle(estilo))
    return tabela


def _destaques(bloco: Destaques, estilos: dict[str, ParagraphStyle]) -> Table:
    celulas = [[Paragraph(_escapar(rotulo), estilos["rotulo"]), Paragraph(_escapar(valor), estilos["numero"])]
               for rotulo, valor in bloco.itens]
    n = len(celulas)
    tabela = Table([celulas], colWidths=[LARGURA_UTIL / n] * n)
    tabela.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, COR_LINHA),
        ("LINEAFTER", (0, 0), (-2, -1), 0.6, COR_LINHA),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return tabela


def gerar_pdf(
    caminho: str | Path,
    titulo: str,
    periodo: str,
    blocos: list[Bloco],
    emitido_em: datetime | None = None,
) -> Path:
    """Gera o PDF em `caminho` e devolve o caminho."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    estilos = _estilos()
    emitido = (emitido_em or datetime.now()).strftime("%d/%m/%Y %H:%M")

    historia = [Paragraph(_escapar(titulo), estilos["titulo"]),
                Paragraph(_escapar(periodo), estilos["periodo"]),
                Spacer(1, 8 * mm)]
    for bloco in blocos:
        if isinstance(bloco, Secao):
            historia.append(Paragraph(_escapar(bloco.titulo), estilos["secao"]))
        elif isinstance(bloco, Texto):
            historia.append(Paragraph(_escapar(bloco.texto), estilos["texto"]))
        elif isinstance(bloco, Tabela):
            historia.append(_tabela(bloco, estilos))
        elif isinstance(bloco, Destaques):
            historia += [_destaques(bloco, estilos), Spacer(1, 2 * mm)]
        else:
            raise TypeError(f"Bloco desconhecido: {bloco!r}")

    documento = SimpleDocTemplate(
        str(caminho), pagesize=A4, title=titulo, author="Sistema Vendas",
        leftMargin=MARGEM, rightMargin=MARGEM, topMargin=MARGEM, bottomMargin=20 * mm,
    )
    rodape = f"Sistema Vendas  ·  {titulo}  ·  Emitido em {emitido}"
    documento.build(historia, canvasmaker=lambda *a, **k: _CanvasNumerado(*a, rodape=rodape, **k))
    return caminho
