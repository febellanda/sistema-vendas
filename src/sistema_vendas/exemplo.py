"""Popula um banco com dados fictícios para demonstração e testes manuais.

Uso:  python -m sistema_vendas.exemplo caminho/para/exemplo.db
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

from sistema_vendas.banco import conectar
from sistema_vendas.services import ClienteService, GastoService, ItemPedido, ProdutoService, VendaService


def popular(con, hoje: date | None = None) -> None:
    hoje = hoje or date.today()
    dia = lambda n: (hoje - timedelta(days=n)).isoformat()  # noqa: E731

    clientes = ClienteService(con)
    produtos = ProdutoService(con)
    vendas = VendaService(con)
    gastos = GastoService(con)

    ana = clientes.cadastrar("Ana Paula Ribeiro", "(44) 99811-2034", "Rua das Flores, 120 - Zona 7", "Blusa M, Calça 40")
    bia = clientes.cadastrar("Beatriz Lima", "(44) 99702-5511", "Av. Brasil, 4500, ap. 32", "Blusa P, Calça 36")
    carla = clientes.cadastrar("Carla Mendes", "(44) 98845-7720", "Rua Néo Alves Martins, 88", "Vestido G")
    dani = clientes.cadastrar("Daniela Souza", "(44) 99933-1208", "", "Blusa GG, Calça 46")
    clientes.cadastrar("Elaine Costa", "(44) 99120-4467", "Rua Pioneiro, 15", "Blusa M")

    catalogo = [
        ("Blusa básica", 4990, 2200, "Blusas", "M", "Preta", 3, 12),
        ("Blusa básica", 4990, 2200, "Blusas", "P", "Branca", 3, 8),
        ("Calça jeans skinny", 13990, 6500, "Calças", "40", "Azul", 2, 6),
        ("Calça jeans skinny", 13990, 6500, "Calças", "36", "Azul", 2, 2),
        ("Vestido midi floral", 15900, 7200, "Vestidos", "G", "Estampado", 1, 4),
        ("Conjunto moletom", 18990, 9000, "Conjuntos", "M", "Cinza", 1, 5),
        ("Cropped canelado", 3990, 1600, "Blusas", "U", "Bege", 4, 10),
    ]
    ids = []
    for nome, venda, custo, cat, tam, cor, minimo, qtd in catalogo:
        pid = produtos.cadastrar(nome, venda, custo, cat, tam, cor, minimo)
        produtos.registrar_entrada(pid, qtd, data=dia(20))
        ids.append(pid)

    vendas.registrar(ana, [ItemPedido(ids[0], 2), ItemPedido(ids[2], 1)], data=dia(15))
    v_fiado = vendas.registrar(bia, [ItemPedido(ids[4], 1), ItemPedido(ids[6], 2)], tipo="fiado", data=dia(12))
    vendas.registrar_pagamento(v_fiado, 10000, data=dia(5))
    vendas.registrar(carla, [ItemPedido(ids[5], 1)], tipo="fiado", data=dia(8))
    vendas.registrar(dani, [ItemPedido(ids[1], 3)], data=dia(6), desconto_centavos=1000)
    vendas.registrar(ana, [ItemPedido(ids[6], 1), ItemPedido(ids[3], 1)], data=dia(2))
    cancelada = vendas.registrar(dani, [ItemPedido(ids[0], 1)], data=dia(1))
    vendas.cancelar(cancelada)

    gastos.registrar(gastos.id_categoria("Embalagem"), 4590, "Sacolas personalizadas", dia(18))
    gastos.registrar(gastos.id_categoria("Combustível"), 12000, "Gasolina - entregas", dia(10))
    gastos.registrar(gastos.id_categoria("Material de escritório"), 2350, "Bloco e canetas", dia(9))
    gastos.registrar(gastos.id_categoria("Combustível"), 8000, "Gasolina - fornecedor", dia(3))


def main() -> None:
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "exemplo.db")
    if destino.exists():
        sys.exit(f"{destino} já existe; escolha outro nome para não sobrescrever dados.")
    con = conectar(destino)
    popular(con)
    con.close()
    print(f"Banco de exemplo criado em {destino}")


if __name__ == "__main__":
    main()
