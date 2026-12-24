"""Conversão entre o que o vendedor digita e o que o banco guarda.

- Dinheiro: o banco guarda centavos (int). A tela mostra "R$ 1.234,56".
- Datas: o banco guarda ISO "2026-12-10". A tela mostra "10/12/2026".
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from sistema_vendas.erros import ValidacaoError

# "1.500" ou "1.234.567": pontos separando grupos de três dígitos são de milhar.
_SO_MILHAR = re.compile(r"-?[1-9]\d{0,2}(\.\d{3})+")


def reais_para_centavos(texto: str | int | float | Decimal) -> int:
    """Converte um valor digitado em reais para centavos.

    Aceita "R$ 1.234,56", "1234,56", "12,5", "12.50" e "100".
    Regra: se houver vírgula, ela é o separador decimal e os pontos são de milhar.
    Sem vírgula, "1.500" é mil e quinhentos; "12.50" continua sendo doze e cinquenta.
    """
    if isinstance(texto, bool):
        raise ValidacaoError("Valor inválido.")
    if isinstance(texto, int):
        return texto * 100
    if isinstance(texto, (float, Decimal)):
        valor = Decimal(str(texto))
    else:
        limpo = texto.strip().replace("R$", "").replace(" ", "")
        if not limpo:
            raise ValidacaoError("Informe um valor.")
        if "," in limpo:
            limpo = limpo.replace(".", "").replace(",", ".")
        elif _SO_MILHAR.fullmatch(limpo) or limpo.count(".") > 1:
            limpo = limpo.replace(".", "")
        try:
            valor = Decimal(limpo)
        except InvalidOperation:
            raise ValidacaoError(f"Valor em reais inválido: '{texto}'.") from None
    centavos = (valor * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(centavos)


def formatar_reais(centavos: int) -> str:
    """Formata centavos como "R$ 1.234,56" (padrão brasileiro)."""
    sinal = "-" if centavos < 0 else ""
    inteiro, resto = divmod(abs(centavos), 100)
    milhar = f"{inteiro:,}".replace(",", ".")
    return f"{sinal}R$ {milhar},{resto:02d}"


def formatar_reais_campo(centavos: int) -> str:
    """Formata centavos para preencher um campo editável: "1234,56"."""
    inteiro, resto = divmod(abs(centavos), 100)
    return f"{'-' if centavos < 0 else ''}{inteiro},{resto:02d}"


def data_br_para_iso(texto: str) -> str:
    """Converte "10/12/2026" (ou "10/12/26") para "2026-12-10"."""
    limpo = texto.strip()
    for formato in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(limpo, formato).date().isoformat()
        except ValueError:
            continue
    raise ValidacaoError(f"Data inválida: '{texto}'. Use dd/mm/aaaa.")


def iso_para_data_br(iso: str) -> str:
    """Converte "2026-12-10" para "10/12/2026"."""
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def hoje_iso() -> str:
    return date.today().isoformat()


def validar_data_iso(iso: str | None) -> str:
    """Devolve a data ISO validada, ou hoje quando não informada."""
    if iso is None or iso == "":
        return hoje_iso()
    try:
        return date.fromisoformat(iso).isoformat()
    except ValueError:
        raise ValidacaoError(f"Data inválida: '{iso}'.") from None


def limites_do_mes(ano: int, mes: int) -> tuple[str, str]:
    """Primeiro e último dia do mês, em ISO."""
    if not 1 <= mes <= 12:
        raise ValidacaoError("Mês deve estar entre 1 e 12.")
    inicio = date(ano, mes, 1)
    proximo = date(ano + (mes == 12), mes % 12 + 1, 1)
    fim = date.fromordinal(proximo.toordinal() - 1)
    return inicio.isoformat(), fim.isoformat()


NOMES_MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)


def nome_mes(mes: int) -> str:
    return NOMES_MESES[mes - 1]
