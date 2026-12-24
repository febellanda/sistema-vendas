import pytest

from sistema_vendas.erros import EstoqueInsuficienteError, RegraNegocioError, ValidacaoError
from sistema_vendas.services import ItemPedido


def test_venda_baixa_estoque_e_congela_preco(vendas, produtos, ana, blusa, calca):
    """HU03 / RN03: estoque baixado e preço do momento guardado no item."""
    vid = vendas.registrar(ana, [ItemPedido(blusa, 2), ItemPedido(calca, 1)], data="2026-12-01")
    assert produtos.obter(blusa).estoque_atual == 8
    assert produtos.obter(calca).estoque_atual == 2

    produtos.atualizar(blusa, "Blusa", 9900, 2000, "Blusas", "M", "Preta", 2)
    venda = vendas.obter(vid)
    assert venda.total_centavos == 2 * 5000 + 12000
    assert [i.preco_unitario_centavos for i in venda.itens] == [5000, 12000]


def test_estoque_insuficiente_nao_grava_nada(vendas, produtos, ana, blusa, calca):
    """RN01: falta de um item cancela o pedido inteiro."""
    with pytest.raises(EstoqueInsuficienteError, match="Calça jeans"):
        vendas.registrar(ana, [ItemPedido(blusa, 2), ItemPedido(calca, 5)])
    assert produtos.obter(blusa).estoque_atual == 10
    assert produtos.obter(calca).estoque_atual == 3
    assert vendas.listar() == []


def test_mesmo_produto_duas_vezes_soma_quantidade(vendas, produtos, ana, calca):
    """Duas linhas de 2 calças somam 4, e há só 3: o pedido é recusado."""
    with pytest.raises(EstoqueInsuficienteError):
        vendas.registrar(ana, [ItemPedido(calca, 2), ItemPedido(calca, 2)])
    assert produtos.obter(calca).estoque_atual == 3


def test_validacoes_do_pedido(vendas, ana, blusa):
    with pytest.raises(ValidacaoError):
        vendas.registrar(ana, [])
    with pytest.raises(ValidacaoError):
        vendas.registrar(ana, [ItemPedido(blusa, 0)])
    with pytest.raises(ValidacaoError):
        vendas.registrar(ana, [ItemPedido(blusa, 1)], tipo="cartao")
    with pytest.raises(ValidacaoError):
        vendas.registrar(ana, [ItemPedido(blusa, 1)], desconto_centavos=6000)


def test_desconto(vendas, ana, blusa):
    vid = vendas.registrar(ana, [ItemPedido(blusa, 2)], desconto_centavos=1000)
    assert vendas.obter(vid).total_centavos == 9000


def test_produto_inativo_nao_e_vendido(vendas, produtos, ana, blusa):
    produtos.inativar(blusa)
    with pytest.raises(RegraNegocioError):
        vendas.registrar(ana, [ItemPedido(blusa, 1)])


def test_cancelar_devolve_estoque(vendas, produtos, ana, blusa):
    """RN04: cancelamento devolve itens e tira a venda da receita."""
    vid = vendas.registrar(ana, [ItemPedido(blusa, 3)], data="2026-12-01")
    vendas.cancelar(vid)
    assert produtos.obter(blusa).estoque_atual == 10
    assert vendas.obter(vid).situacao == "Cancelada"
    assert vendas.receita("2026-12-01", "2026-12-31") == 0
    assert produtos.movimentacoes(blusa)[0].tipo == "devolucao"
    with pytest.raises(RegraNegocioError):
        vendas.cancelar(vid)


def test_fiado_pagamento_parcial_e_quitacao(vendas, ana, blusa):
    """HU04 / RN06 / RN07: R$ 300 fiado, paga 100 (abre 200), depois 200 (quitada)."""
    vid = vendas.registrar(ana, [ItemPedido(blusa, 6)], tipo="fiado")
    assert vendas.obter(vid).saldo_centavos == 30000

    vendas.registrar_pagamento(vid, 10000)
    venda = vendas.obter(vid)
    assert (venda.saldo_centavos, venda.situacao) == (20000, "Em aberto")

    vendas.registrar_pagamento(vid, 20000)
    venda = vendas.obter(vid)
    assert (venda.saldo_centavos, venda.situacao) == (0, "Quitada")


def test_pagamento_maior_que_saldo(vendas, ana, blusa):
    """RN06: saldo nunca fica negativo."""
    vid = vendas.registrar(ana, [ItemPedido(blusa, 1)], tipo="fiado")
    with pytest.raises(RegraNegocioError):
        vendas.registrar_pagamento(vid, 5001)


def test_pagamento_em_venda_a_vista(vendas, ana, blusa):
    vid = vendas.registrar(ana, [ItemPedido(blusa, 1)])
    assert vendas.obter(vid).situacao == "Paga"
    with pytest.raises(RegraNegocioError):
        vendas.registrar_pagamento(vid, 100)


def test_cancelar_fiado_com_pagamento_exige_estorno(vendas, ana, blusa):
    """RN05: estornar pagamentos antes de cancelar."""
    vid = vendas.registrar(ana, [ItemPedido(blusa, 2)], tipo="fiado")
    pagamento = vendas.registrar_pagamento(vid, 1000)
    with pytest.raises(RegraNegocioError, match="Estorne"):
        vendas.cancelar(vid)
    vendas.estornar_pagamento(pagamento)
    vendas.cancelar(vid)
    assert vendas.obter(vid).status == "cancelada"


def test_devedores_ordenados_por_saldo(vendas, clientes, ana, blusa):
    """HU05: lista de devedores, maior saldo primeiro, com a venda mais antiga."""
    bia = clientes.cadastrar("Bia")
    vendas.registrar(ana, [ItemPedido(blusa, 1)], tipo="fiado", data="2026-11-10")
    vendas.registrar(ana, [ItemPedido(blusa, 1)], tipo="fiado", data="2026-12-02")
    vendas.registrar(bia, [ItemPedido(blusa, 4)], tipo="fiado", data="2026-12-01")
    quitada = vendas.registrar(bia, [ItemPedido(blusa, 1)], tipo="fiado")
    vendas.registrar_pagamento(quitada, 5000)
    vendas.registrar(bia, [ItemPedido(blusa, 1)])  # à vista não entra

    lista = vendas.devedores()
    assert [(d.nome, d.saldo_centavos, d.vendas_em_aberto) for d in lista] == [
        ("Bia", 20000, 1),
        ("Ana Souza", 10000, 2),
    ]
    assert lista[1].venda_mais_antiga == "2026-11-10"
    assert vendas.saldo_cliente(ana) == 10000


def test_listar_filtra_periodo_e_cliente(vendas, clientes, ana, blusa):
    bia = clientes.cadastrar("Bia")
    v1 = vendas.registrar(ana, [ItemPedido(blusa, 1)], data="2026-11-30")
    v2 = vendas.registrar(ana, [ItemPedido(blusa, 1)], data="2026-12-01")
    v3 = vendas.registrar(bia, [ItemPedido(blusa, 1)], data="2026-12-02")
    assert [v.id for v in vendas.listar("2026-12-01", "2026-12-31")] == [v3, v2]
    assert [v.id for v in vendas.listar(cliente_id=ana)] == [v2, v1]
