from pathlib import Path

from sistema_vendas import config


def _casa(monkeypatch, tmp_path):
    monkeypatch.delenv("SISTEMA_VENDAS_PASTA_DADOS", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)


def test_instalacao_nova_usa_o_nome_novo(monkeypatch, tmp_path):
    _casa(monkeypatch, tmp_path)
    assert config.carregar().arquivo_banco == tmp_path / "SistemaVendas" / "vendas.db"


def test_dados_antigos_continuam_sendo_usados(monkeypatch, tmp_path):
    _casa(monkeypatch, tmp_path)
    antiga = tmp_path / "SistemaMarta"
    antiga.mkdir()
    (antiga / "marta.db").touch()
    assert config.carregar().arquivo_banco == antiga / "marta.db"
