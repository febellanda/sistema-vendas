import pytest

from sistema_vendas.erros import NaoEncontradoError, RegraNegocioError, ValidacaoError
from sistema_vendas.services import ItemPedido


def test_cadastrar_e_buscar_por_nome_ou_telefone(clientes):
    """HU01: cliente cadastrada aparece na busca por nome ou telefone."""
    cid = clientes.cadastrar("  Ana Souza ", "44 99999-0001", tamanhos="Blusa M")
    assert clientes.obter(cid).nome == "Ana Souza"
    assert [c.id for c in clientes.buscar("ana")] == [cid]
    assert [c.id for c in clientes.buscar("0001")] == [cid]
    assert clientes.buscar("Maria") == []


def test_nome_obrigatorio(clientes):
    """HU01: nome em branco é bloqueado."""
    with pytest.raises(ValidacaoError):
        clientes.cadastrar("   ")


def test_inativar_esconde_da_busca_mas_preserva(clientes):
    """RN11: cliente é inativado, nunca excluído."""
    cid = clientes.cadastrar("Bia")
    clientes.inativar(cid)
    assert clientes.buscar() == []
    assert clientes.buscar(incluir_inativos=True)[0].ativo is False
    clientes.reativar(cid)
    assert clientes.obter(cid).ativo is True


def test_cliente_inexistente(clientes):
    with pytest.raises(NaoEncontradoError):
        clientes.obter(999)


def test_cliente_inativo_nao_compra(clientes, vendas, blusa):
    cid = clientes.cadastrar("Carla")
    clientes.inativar(cid)
    with pytest.raises(RegraNegocioError):
        vendas.registrar(cid, [ItemPedido(blusa, 1)])
