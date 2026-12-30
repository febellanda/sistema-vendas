import sqlite3

import pytest

from sistema_vendas import banco
from sistema_vendas.erros import ErroSistema
from sistema_vendas.services import ClienteService

NOVA = (2, "-- exemplo\nALTER TABLE clientes ADD COLUMN apelido TEXT NOT NULL DEFAULT '';\n")


def _banco_antigo(caminho):
    """Banco na versão 1 com dados, como o de quem usa a v0.1.0."""
    con = banco.conectar(caminho)
    ClienteService(con).cadastrar("Ana")
    con.close()


def _com_migracao(monkeypatch, *extras):
    atuais = banco.carregar_migracoes()
    monkeypatch.setattr(banco, "carregar_migracoes", lambda: atuais + list(extras))


def _esquema(con):
    return [tuple(x) for x in con.execute("SELECT type, name, sql FROM sqlite_master ORDER BY type, name")]


def test_migrar_mantem_os_dados_e_copia_antes(tmp_path, monkeypatch):
    caminho = tmp_path / "vendas.db"
    _banco_antigo(caminho)
    _com_migracao(monkeypatch, NOVA)

    con = banco.conectar(caminho)
    assert [tuple(x) for x in con.execute("SELECT nome, apelido FROM clientes")] == [("Ana", "")]
    assert con.execute("PRAGMA user_version").fetchone()[0] == 2
    novo = banco.conectar(tmp_path / "novo.db")
    assert _esquema(con) == _esquema(novo)
    con.close()
    novo.close()

    [copia] = (tmp_path / "backups").glob("antes-da-migracao-v1-*.db")
    antiga = sqlite3.connect(copia)
    assert antiga.execute("PRAGMA user_version").fetchone()[0] == 1
    assert antiga.execute("SELECT nome FROM clientes").fetchall() == [("Ana",)]
    antiga.close()


def test_migracao_com_erro_nao_muda_nada(tmp_path, monkeypatch):
    caminho = tmp_path / "vendas.db"
    _banco_antigo(caminho)
    _com_migracao(monkeypatch, NOVA, (3, "ALTER TABLE nao_existe ADD COLUMN x TEXT;\n"))

    with pytest.raises(sqlite3.OperationalError):
        banco.conectar(caminho)

    con = sqlite3.connect(caminho)
    assert con.execute("PRAGMA user_version").fetchone()[0] == 1
    assert "apelido" not in [c[1] for c in con.execute("PRAGMA table_info(clientes)")]
    assert con.execute("SELECT nome FROM clientes").fetchall() == [("Ana",)]
    con.close()


def test_banco_de_versao_mais_nova_e_recusado(tmp_path):
    caminho = tmp_path / "vendas.db"
    con = sqlite3.connect(caminho)
    con.execute("PRAGMA user_version = 99")
    con.close()

    with pytest.raises(ErroSistema, match="versão mais nova"):
        banco.conectar(caminho)


def test_abrir_de_novo_nao_copia_nem_migra(tmp_path):
    caminho = tmp_path / "vendas.db"
    _banco_antigo(caminho)
    banco.conectar(caminho).close()

    assert not (tmp_path / "backups").exists()
