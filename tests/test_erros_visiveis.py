import subprocess
import sys

import pytest

from sistema_vendas import __main__ as programa
from sistema_vendas.instancia import JaAbertoError, instancia_unica

# Outro processo que pega a trava, avisa e espera.
OUTRO = """
import sys, time
from pathlib import Path
from sistema_vendas.instancia import instancia_unica
with instancia_unica(Path(sys.argv[1])):
    print("travado", flush=True)
    time.sleep(60)
"""


@pytest.fixture
def avisos(monkeypatch, tmp_path):
    monkeypatch.setenv("SISTEMA_VENDAS_PASTA_DADOS", str(tmp_path))
    lista = []
    monkeypatch.setattr(programa, "_avisar", lambda tipo, mensagem: lista.append(mensagem))
    return lista


def test_segundo_processo_nao_abre_e_a_trava_some_se_o_primeiro_morrer(tmp_path, avisos, monkeypatch):
    monkeypatch.setenv("PYTHONPATH", str(programa.Path(programa.__file__).parents[1]))
    trava = tmp_path / "programa.lock"
    outro = subprocess.Popen([sys.executable, "-c", OUTRO, str(trava)], stdout=subprocess.PIPE, text=True)
    try:
        assert outro.stdout.readline().strip() == "travado"
        assert programa.main([]) == 1
        assert "já está aberto" in avisos[0]
        with pytest.raises(JaAbertoError), instancia_unica(trava):
            pass
    finally:
        outro.kill()  # fechamento à força: o arquivo fica, a trava não
        outro.wait()
        outro.stdout.close()

    with instancia_unica(trava):
        pass


def test_falha_ao_abrir_avisa_e_grava_no_log(tmp_path, avisos):
    (tmp_path / "vendas.db").write_bytes(b"isto nao e um banco" * 100)

    assert programa.main([]) == 1

    assert "Algo deu errado" in avisos[0]
    texto = (tmp_path / "logs" / "sistema.log").read_text(encoding="utf-8")
    assert "DatabaseError" in texto
