import pytest

from sistema_vendas.banco import conectar, fazer_backup
from sistema_vendas.erros import RegraNegocioError, ValidacaoError
from sistema_vendas.services import ItemPedido


def test_categorias_padrao(gastos):
    nomes = {c.nome for c in gastos.categorias()}
    assert {"Mercadoria", "Embalagem", "Material de escritório", "Combustível", "Outros"} <= nomes


def test_registrar_gasto_e_total(gastos):
    """HU06: gasto de combustível entra no total do mês."""
    combustivel = gastos.id_categoria("Combustível")
    gastos.registrar(combustivel, 5000, "Gasolina", "2026-12-10")
    gastos.registrar(combustivel, 3000, "Gasolina", "2026-11-30")
    assert gastos.total("2026-12-01", "2026-12-31") == 5000


def test_gasto_invalido(gastos):
    with pytest.raises(ValidacaoError):
        gastos.registrar(gastos.id_categoria("Outros"), 0)


def test_categoria_duplicada_e_em_uso(gastos):
    with pytest.raises(RegraNegocioError):
        gastos.criar_categoria("embalagem")
    cid = gastos.criar_categoria("Aluguel")
    gastos.registrar(cid, 100)
    with pytest.raises(RegraNegocioError):
        gastos.excluir_categoria(cid)


def test_lucro_do_mes(relatorios, vendas, gastos, produtos, ana):
    """HU07: R$ 5.000 em vendas e R$ 3.200 em gastos dão lucro de R$ 1.800."""
    pid = produtos.cadastrar("Kit", 50000)
    produtos.registrar_entrada(pid, 20, lancar_gasto=False)
    vendas.registrar(ana, [ItemPedido(pid, 6)], data="2026-12-03")
    vendas.registrar(ana, [ItemPedido(pid, 4)], tipo="fiado", data="2026-12-15")
    cancelada = vendas.registrar(ana, [ItemPedido(pid, 1)], data="2026-12-16")
    vendas.cancelar(cancelada)
    vendas.registrar(ana, [ItemPedido(pid, 1)], data="2026-11-30")  # outro mês
    gastos.registrar(gastos.id_categoria("Mercadoria"), 300000, data="2026-12-02")
    gastos.registrar(gastos.id_categoria("Embalagem"), 20000, data="2026-12-20")

    resumo = relatorios.resumo_mensal(2026, 12)
    assert resumo.receita_centavos == 500000
    assert resumo.gastos_centavos == 320000
    assert resumo.lucro_centavos == 180000
    assert resumo.quantidade_vendas == 2
    assert resumo.a_receber_total_centavos == 200000
    assert resumo.gastos_por_categoria == [("Mercadoria", 300000), ("Embalagem", 20000)]
    assert resumo.produtos_mais_vendidos == [("Kit", 10, 500000)]

    por_mes = relatorios.lucro_por_mes(2026)
    assert por_mes[10].receita_centavos == 50000
    assert por_mes[11].lucro_centavos == 180000


def test_backup_mantem_as_mais_recentes(tmp_path):
    con = conectar(tmp_path / "vendas.db")
    for _ in range(5):
        fazer_backup(con, tmp_path / "backups", manter=3)
    copias = list((tmp_path / "backups").glob("vendas-*.db"))
    assert len(copias) == 3
    copia = conectar(copias[0])
    assert copia.execute("SELECT COUNT(*) FROM categorias_gasto").fetchone()[0] == 5
