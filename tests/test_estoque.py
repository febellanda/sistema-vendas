import pytest

from sistema_vendas.erros import EstoqueInsuficienteError, ValidacaoError


def test_entrada_atualiza_estoque_e_historico(produtos):
    """HU02: entrada de 10 unidades leva o estoque de 0 a 10 e fica no histórico."""
    pid = produtos.cadastrar("Vestido", 9000, 4000)
    assert produtos.obter(pid).estoque_atual == 0
    produtos.registrar_entrada(pid, 10, lancar_gasto=False)
    assert produtos.obter(pid).estoque_atual == 10
    historico = produtos.movimentacoes(pid)
    assert [(m.tipo, m.quantidade) for m in historico] == [("entrada", 10)]


def test_entrada_lanca_gasto_de_mercadoria(produtos, gastos):
    pid = produtos.cadastrar("Saia", 7000, 3000)
    produtos.registrar_entrada(pid, 4, custo_unitario_centavos=2500, data="2026-12-05")
    lancados = gastos.listar()
    assert len(lancados) == 1
    assert lancados[0].categoria == "Mercadoria"
    assert lancados[0].valor_centavos == 10000
    assert produtos.obter(pid).preco_custo_centavos == 2500


def test_entrada_sem_gasto(produtos, gastos):
    pid = produtos.cadastrar("Saia", 7000, 3000)
    produtos.registrar_entrada(pid, 4, lancar_gasto=False)
    assert gastos.listar() == []


@pytest.mark.parametrize("quantidade", [0, -3])
def test_entrada_quantidade_invalida(produtos, quantidade):
    pid = produtos.cadastrar("Saia", 7000)
    with pytest.raises(ValidacaoError):
        produtos.registrar_entrada(pid, quantidade)


def test_ajuste_registra_motivo(produtos, blusa):
    """RF10: ajuste por contagem, com motivo obrigatório."""
    with pytest.raises(ValidacaoError):
        produtos.ajustar(blusa, 8, "")
    produtos.ajustar(blusa, 8, "Peça com defeito")
    assert produtos.obter(blusa).estoque_atual == 8
    ultimo = produtos.movimentacoes(blusa)[0]
    assert (ultimo.tipo, ultimo.quantidade, ultimo.origem) == ("ajuste", -2, "Peça com defeito")


def test_estoque_nunca_negativo(produtos, blusa, con):
    """RN02: nenhuma movimentação deixa o estoque abaixo de zero."""
    with pytest.raises(EstoqueInsuficienteError):
        produtos.movimentar(blusa, -11, "ajuste", "teste", "2026-12-01")
    assert produtos.obter(blusa).estoque_atual == 10


def test_abaixo_do_minimo(produtos, blusa, calca):
    """RF11: lista só produtos com mínimo definido e estoque <= mínimo."""
    assert produtos.abaixo_do_minimo() == []
    produtos.ajustar(blusa, 2, "contagem")
    assert [p.id for p in produtos.abaixo_do_minimo()] == [blusa]


def test_descricao_produto(produtos, blusa):
    assert produtos.obter(blusa).descricao == "Blusa (M, Preta)"
