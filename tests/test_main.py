from sistema_vendas import __version__
from sistema_vendas.__main__ import main, verificar


def test_autoverificacao_passa():
    """A mesma checagem que valida o .exe: banco, regras, PDF, backup e Tkinter."""
    ok, linhas = verificar()
    assert ok, "\n".join(linhas)
    assert any("schema.sql" in linha for linha in linhas)


def test_verificar_escreve_relatorio(tmp_path):
    arquivo = tmp_path / "saida.txt"
    assert main(["--verificar", str(arquivo)]) == 0
    texto = arquivo.read_text(encoding="utf-8")
    assert "TUDO CERTO" in texto and __version__ in texto


def test_versao(capsys):
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == __version__
