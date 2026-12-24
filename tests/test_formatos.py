import pytest

from sistema_vendas.erros import ValidacaoError
from sistema_vendas.formatos import (
    data_br_para_iso,
    formatar_reais,
    iso_para_data_br,
    limites_do_mes,
    reais_para_centavos,
)


@pytest.mark.parametrize(
    "texto, centavos",
    [
        ("R$ 1.234,56", 123456),
        ("1234,56", 123456),
        ("12,5", 1250),
        ("12.50", 1250),
        ("1.500", 150000),
        ("R$ 12.500", 1250000),
        ("0.500", 50),
        ("100", 10000),
        ("1.000.000", 100000000),
        ("0,01", 1),
        (25, 2500),
    ],
)
def test_reais_para_centavos(texto, centavos):
    assert reais_para_centavos(texto) == centavos


def test_float_nao_perde_centavos():
    # 0.1 + 0.2 em float é 0.30000000000000004; em centavos inteiros fica exato
    assert reais_para_centavos(0.1) + reais_para_centavos(0.2) == reais_para_centavos("0,30")


@pytest.mark.parametrize("texto", ["", "abc", "12,3,4"])
def test_reais_invalidos(texto):
    with pytest.raises(ValidacaoError):
        reais_para_centavos(texto)


def test_formatar_reais():
    assert formatar_reais(123456) == "R$ 1.234,56"
    assert formatar_reais(5) == "R$ 0,05"
    assert formatar_reais(-1800) == "-R$ 18,00"


def test_datas():
    assert data_br_para_iso("10/12/2026") == "2026-12-10"
    assert data_br_para_iso("10/12/26") == "2026-12-10"
    assert iso_para_data_br("2026-12-10") == "10/12/2026"
    with pytest.raises(ValidacaoError):
        data_br_para_iso("31/02/2026")


def test_limites_do_mes():
    assert limites_do_mes(2026, 2) == ("2026-02-01", "2026-02-28")
    assert limites_do_mes(2028, 2) == ("2028-02-01", "2028-02-29")
    assert limites_do_mes(2026, 12) == ("2026-12-01", "2026-12-31")
