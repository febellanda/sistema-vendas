"""Camada de serviços: onde moram as regras de negócio.

A interface só conversa com os serviços; os serviços só conversam com o banco.
"""

from sistema_vendas.services.clientes import Cliente, ClienteService
from sistema_vendas.services.gastos import CategoriaGasto, Gasto, GastoService
from sistema_vendas.services.produtos import MovimentoEstoque, Produto, ProdutoService
from sistema_vendas.services.relatorios import RelatorioService, ResumoMensal
from sistema_vendas.services.vendas import Devedor, ItemPedido, Pagamento, Venda, VendaService

__all__ = [
    "CategoriaGasto",
    "Cliente",
    "ClienteService",
    "Devedor",
    "Gasto",
    "GastoService",
    "ItemPedido",
    "MovimentoEstoque",
    "Pagamento",
    "Produto",
    "ProdutoService",
    "RelatorioService",
    "ResumoMensal",
    "Venda",
    "VendaService",
]
