from datetime import date

import pytest

from sistema_vendas.exemplo import popular
from sistema_vendas.relatorios import pdf_devedores, pdf_estoque, pdf_gastos, pdf_resumo_mensal, pdf_vendas


@pytest.fixture
def con_exemplo(con):
    popular(con, hoje=date(2026, 12, 28))
    return con


def _e_pdf(caminho):
    conteudo = caminho.read_bytes()
    return conteudo.startswith(b"%PDF") and len(conteudo) > 1500


def test_todos_os_relatorios_geram_pdf(con_exemplo, tmp_path):
    """HU08: cada relatório é exportado como PDF."""
    arquivos = [
        pdf_resumo_mensal(con_exemplo, 2026, 12, tmp_path / "resumo.pdf"),
        pdf_vendas(con_exemplo, "2026-12-01", "2026-12-31", tmp_path / "vendas.pdf"),
        pdf_estoque(con_exemplo, tmp_path / "estoque.pdf"),
        pdf_devedores(con_exemplo, tmp_path / "devedores.pdf"),
        pdf_gastos(con_exemplo, "2026-12-01", "2026-12-31", tmp_path / "gastos.pdf"),
    ]
    assert all(_e_pdf(a) for a in arquivos)


def test_relatorios_vazios_nao_quebram(con, tmp_path):
    assert _e_pdf(pdf_resumo_mensal(con, 2026, 1, tmp_path / "r.pdf"))
    assert _e_pdf(pdf_devedores(con, tmp_path / "d.pdf"))
    assert _e_pdf(pdf_estoque(con, tmp_path / "e.pdf"))
