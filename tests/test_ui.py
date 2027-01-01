"""Testes de fumaça da interface. São pulados se o computador não tiver tela (use xvfb-run)."""

import tkinter as tk
from datetime import date
from tkinter import messagebox

import pytest

from sistema_vendas.config import Configuracao
from sistema_vendas.exemplo import popular

HOJE = date(2026, 12, 24)  # data fixa: os testes não podem depender do dia em que rodam


@pytest.fixture
def app(con, tmp_path, monkeypatch, request):
    try:
        probe = tk.Tk()
        probe.destroy()
    except tk.TclError:
        pytest.skip("sem tela disponível para o Tkinter")

    from sistema_vendas.ui.app import Aplicacao
    from sistema_vendas.ui.contexto import Contexto

    avisos = []
    monkeypatch.setattr(messagebox, "showwarning", lambda t, m, **k: avisos.append(m))
    monkeypatch.setattr(messagebox, "showinfo", lambda *a, **k: None)
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)

    config = Configuracao(tmp_path / "dados")
    config.criar_pastas()
    popular(con, hoje=getattr(request, "param", HOJE))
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
    from sistema_vendas.ui.tela_vendas import NovaVenda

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
    from sistema_vendas.ui.tela_vendas import NovaVenda

    janela = NovaVenda(app, app.ctx)
    janela._confirmar()
    assert janela.venda_id is None
    assert any("cliente" in aviso.lower() for aviso in app.avisos)
    janela.destroy()


def test_nao_deixa_adicionar_mais_que_o_estoque(app):
    from sistema_vendas.ui.tela_vendas import NovaVenda

    ctx = app.ctx
    produto = ctx.produtos.listar("Vestido")[0]
    janela = NovaVenda(app, ctx)
    janela._produto.selecionar_id(produto.id)
    janela._quantidade.set(produto.estoque_atual + 1)
    janela._adicionar()
    assert janela._itens == []
    assert any("Só há" in aviso for aviso in app.avisos)
    janela.destroy()


@pytest.mark.parametrize(
    "app, mes, lucro",
    [
        (date(2026, 12, 16), date(2026, 12, 1), "R$ 764,40"),  # compras de exemplo em novembro
        (HOJE, date(2026, 12, 1), "-R$ 1.139,50"),  # compras em dezembro: lucro negativo
        (date(2027, 1, 3), date(2027, 1, 1), "R$ 179,80"),  # virada de ano
    ],
    indirect=["app"],
)
def test_painel_mostra_lucro(app, mes, lucro):
    painel = _tela(app, "Painel")
    painel._mes._mes.current(mes.month - 1)
    painel._mes._ano.set(mes.year)
    painel.atualizar()
    assert painel._lucro._valor.cget("text") == lucro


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


def test_erro_inesperado_na_tela_avisa_e_grava_no_log(app, monkeypatch, caplog):
    erros = []
    monkeypatch.setattr(messagebox, "showerror", lambda t, m, **k: erros.append(m))

    def falhar():
        raise PermissionError("sem acesso")

    app.after(0, falhar)
    app.update()

    assert "Algo deu errado" in erros[0]
    assert "sem acesso" in caplog.text
