import pytest

from sistema_vendas.banco import conectar
from sistema_vendas.services import ClienteService, GastoService, ProdutoService, RelatorioService, VendaService


@pytest.fixture
def con():
    conexao = conectar(":memory:")
    yield conexao
    conexao.close()


@pytest.fixture
def clientes(con):
    return ClienteService(con)


@pytest.fixture
def produtos(con):
    return ProdutoService(con)


@pytest.fixture
def vendas(con):
    return VendaService(con)


@pytest.fixture
def gastos(con):
    return GastoService(con)


@pytest.fixture
def relatorios(con):
    return RelatorioService(con)


@pytest.fixture
def ana(clientes):
    return clientes.cadastrar("Ana Souza", "44 99999-0001", "Rua A, 10", "Blusa M, Calça 40")


@pytest.fixture
def blusa(produtos):
    """Blusa com 10 unidades em estoque, custo R$ 20,00 e venda R$ 50,00."""
    pid = produtos.cadastrar("Blusa", 5000, 2000, "Blusas", "M", "Preta", estoque_minimo=2)
    produtos.registrar_entrada(pid, 10, data="2026-11-01", lancar_gasto=False)
    return pid


@pytest.fixture
def calca(produtos):
    """Calça com 3 unidades em estoque, venda R$ 120,00."""
    pid = produtos.cadastrar("Calça jeans", 12000, 6000, "Calças", "40", "Azul")
    produtos.registrar_entrada(pid, 3, data="2026-11-01", lancar_gasto=False)
    return pid
