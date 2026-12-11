"""Camada de serviços: onde moram as regras de negócio.

A interface só conversa com os serviços; os serviços só conversam com o banco.
"""

from marta.services.clientes import Cliente, ClienteService
from marta.services.gastos import CategoriaGasto, Gasto, GastoService
from marta.services.produtos import MovimentoEstoque, Produto, ProdutoService
from marta.services.relatorios import RelatorioService, ResumoMensal
from marta.services.vendas import Devedor, ItemPedido, Pagamento, Venda, VendaService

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
