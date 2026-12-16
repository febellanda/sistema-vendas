"""Testes de fumaça da interface. São pulados se o computador não tiver tela (use xvfb-run)."""

import tkinter as tk
from tkinter import messagebox

import pytest

from marta.config import Configuracao
from marta.exemplo import popular


@pytest.fixture
def app(con, tmp_path, monkeypatch):
    try:
        probe = tk.Tk()
        probe.destroy()
    except tk.TclError:
        pytest.skip("sem tela disponível para o Tkinter")

    from marta.ui.app import Aplicacao
    from marta.ui.contexto import Contexto

    avisos = []
    monkeypatch.setattr(messagebox, "showwarning", lambda t, m, **k: avisos.append(m))
    monkeypatch.setattr(messagebox, "showinfo", lambda *a, **k: None)
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)

    config = Configuracao(tmp_path / "dados")
    config.criar_pastas()
    popular(con)
    aplicacao = Aplicacao(Contexto(con, config))
    aplicacao.avisos = avisos
    aplicacao.update()
    yield aplicacao
    aplicacao.destroy()


def _tela(app, nome):
    return next(t for t in app.telas if t.titulo == nome)


def test_todas_as_abas_abrem(app):
    assert [t.titulo for t in app.telas] == [
        "Painel", "Vendas", "Clientes", "Produtos e estoque", "Cadastrar produto", "Fiado", "Gastos", "Relatórios",
    ]


def test_nova_venda_pela_tela_baixa_estoque(app):
    """HU03 ponta a ponta: escolher cliente e produto, confirmar, estoque baixa."""
    from marta.ui.tela_vendas import NovaVenda

    ctx = app.ctx
    cliente = ctx.clientes.buscar("Elaine")[0]
    produto = ctx.produtos.listar("Blusa básica")[0]
    antes = produto.estoque_atual

    janela = NovaVenda(app, ctx)
    janela._cliente.selecionar_id(cliente.id)
    janela._produto.selecionar_id(produto.id)
    janela._quantidade.set(2)
    janela._adicionar()
    assert "R$ 99,80" in janela._total.cget("text")
    janela._confirmar()

    assert janela.venda_id is not None
    assert ctx.produtos.obter(produto.id).estoque_atual == antes - 2


def test_nova_venda_sem_cliente_mostra_aviso(app):
    from marta.ui.tela_vendas import NovaVenda

    janela = NovaVenda(app, app.ctx)
    janela._confirmar()
    assert janela.venda_id is None
    assert any("cliente" in aviso.lower() for aviso in app.avisos)
    janela.destroy()


def test_nao_deixa_adicionar_mais_que_o_estoque(app):
    from marta.ui.tela_vendas import NovaVenda

    ctx = app.ctx
    produto = ctx.produtos.listar("Vestido")[0]
    janela = NovaVenda(app, ctx)
    janela._produto.selecionar_id(produto.id)
    janela._quantidade.set(produto.estoque_atual + 1)
    janela._adicionar()
    assert janela._itens == []
    assert any("Só há" in aviso for aviso in app.avisos)
    janela.destroy()


def test_painel_mostra_lucro(app):
    painel = _tela(app, "Painel")
    painel.atualizar()
    assert painel._lucro._valor.cget("text").startswith("R$")


def test_gerar_relatorio_pela_tela(app):
    abertos = []
    relatorios = _tela(app, "Relatórios")
    relatorios._abrir = abertos.append
    relatorios.devedores()
    assert len(abertos) == 1 and abertos[0].exists()


def test_cadastrar_produto_pela_aba(app):
    aba = _tela(app, "Cadastrar produto")
    aba._grade.preencher({"nome": "Saia midi", "preco_venda": "79,90"})
    app.ctx.dados_mudaram()  # trocar de aba não pode apagar o que foi digitado

    assert aba.salvar() is True
    produto = app.ctx.produtos.listar("Saia midi")[0]
    assert produto.preco_venda_centavos == 7990
    assert aba._grade.ler_texto("nome") == ""


def test_cadastrar_sem_preco_avisa_e_mantem_o_digitado(app):
    aba = _tela(app, "Cadastrar produto")
    aba._grade.preencher({"nome": "Saia longa"})

    assert aba.salvar() is False
    assert any("Preço de venda" in aviso for aviso in app.avisos)
    assert aba._grade.ler_texto("nome") == "Saia longa"
    assert app.ctx.produtos.listar("Saia longa") == []
