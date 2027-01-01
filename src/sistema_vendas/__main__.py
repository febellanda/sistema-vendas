"""Ponto de entrada:  python -m sistema_vendas   (ou o comando `sistema-vendas`).

Opções para quem desenvolve (o vendedor não precisa delas):
  --version            mostra a versão
  --verificar [ARQ]    autoteste sem abrir janela; escreve o resultado em ARQ (se informado)
                       e sai com código 0 (tudo certo) ou 1 (algo falhou)
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
from datetime import date
from pathlib import Path

from sistema_vendas import __version__, config, registro
from sistema_vendas.banco import conectar, fazer_backup
from sistema_vendas.erros import ErroSistema
from sistema_vendas.instancia import JaAbertoError, instancia_unica


def verificar() -> tuple[bool, list[str]]:
    """Confere se tudo o que o programa precisa está presente e funcionando.

    Serve principalmente para validar o executável (.exe): arquivos embutidos
    (migrações), banco, regras, PDF e Tkinter.
    """
    linhas: list[str] = []

    def passo(nome: str, funcao) -> bool:
        try:
            detalhe = funcao()
        except Exception as erro:  # noqa: BLE001 - queremos relatar qualquer falha
            linhas.append(f"FALHOU  {nome}: {type(erro).__name__}: {erro}")
            return False
        linhas.append(f"ok      {nome}" + (f" ({detalhe})" if detalhe else ""))
        return True

    resultados = []
    with tempfile.TemporaryDirectory() as pasta:
        pasta = Path(pasta)
        con = None

        def banco():
            nonlocal con
            con = conectar(pasta / "teste.db")
            return f"{con.execute('SELECT COUNT(*) FROM categorias_gasto').fetchone()[0]} categorias"

        def regras():
            from sistema_vendas.exemplo import popular
            from sistema_vendas.services import RelatorioService

            popular(con)
            hoje = date.today()
            resumo = RelatorioService(con).resumo_mensal(hoje.year, hoje.month)
            return f"{resumo.quantidade_vendas} vendas no mês"

        def pdf():
            from sistema_vendas.relatorios import pdf_resumo_mensal

            hoje = date.today()
            caminho = pdf_resumo_mensal(con, hoje.year, hoje.month, pasta / "resumo.pdf")
            tamanho = caminho.stat().st_size
            if not caminho.read_bytes().startswith(b"%PDF") or tamanho < 1500:
                raise RuntimeError("PDF inválido")
            return f"{tamanho} bytes"

        def backup():
            return fazer_backup(con, pasta / "backups").name

        def interface():
            import tkinter

            import sistema_vendas.ui.app  # noqa: F401  (garante que as telas estão embutidas)

            try:
                raiz = tkinter.Tk()
            except tkinter.TclError as erro:
                if "display" in str(erro).lower():
                    return "sem tela neste computador; janela não testada"
                raise
            raiz.destroy()
            return f"Tk {tkinter.TkVersion}"

        resultados.append(passo("banco e migrações embutidas", banco))
        if resultados[-1]:
            resultados.append(passo("regras de negócio e relatório mensal", regras))
            resultados.append(passo("geração de PDF", pdf))
            resultados.append(passo("backup do banco", backup))
        resultados.append(passo("interface Tkinter", interface))
        if con is not None:
            con.close()
    return all(resultados), linhas


def _executar_verificacao(argumentos: list[str]) -> int:
    ok, linhas = verificar()
    texto = f"Sistema Vendas {__version__}\n" + "\n".join(linhas) + f"\n{'TUDO CERTO' if ok else 'COM FALHAS'}\n"
    if argumentos:
        Path(argumentos[0]).write_text(texto, encoding="utf-8")
    if sys.stdout is not None:  # no .exe sem console, stdout não existe
        print(texto)
    return 0 if ok else 1


def main(argumentos: list[str] | None = None) -> int:
    argumentos = sys.argv[1:] if argumentos is None else argumentos
    if argumentos[:1] == ["--version"]:
        if sys.stdout is not None:
            print(__version__)
        return 0
    if argumentos[:1] == ["--verificar"]:
        return _executar_verificacao(argumentos[1:])

    configuracao = config.carregar()
    try:
        configuracao.criar_pastas()
        destino_log = registro.iniciar(configuracao.pasta_logs)
    except OSError as erro:
        _avisar("showerror", f"Não foi possível usar a pasta de dados:\n{erro}")
        return 1

    try:
        with instancia_unica(configuracao.arquivo_trava):
            _abrir(configuracao)
        return 0
    except JaAbertoError as erro:
        _avisar("showwarning", str(erro))
    except ErroSistema as erro:
        registro.log.error("Não foi possível abrir: %s", erro)
        _avisar("showerror", str(erro))
    except Exception:  # noqa: BLE001 - sem isto o .exe fecharia sem dizer nada
        registro.log.exception("Falha inesperada")
        _avisar("showerror", f"Algo deu errado. O detalhe foi salvo em:\n{configuracao.pasta_logs}")
    finally:
        registro.encerrar(destino_log)
    return 1


def _avisar(tipo: str, mensagem: str) -> None:
    """Mostra um aviso quando a janela principal não está aberta."""
    import tkinter
    from tkinter import messagebox

    raiz = tkinter.Tk()
    raiz.withdraw()
    getattr(messagebox, tipo)("Sistema Vendas", mensagem, parent=raiz)
    raiz.destroy()


def _abrir(configuracao: config.Configuracao) -> None:
    registro.log.info("Abrindo a versão %s", __version__)
    con = conectar(configuracao.arquivo_banco)
    try:
        try:
            fazer_backup(con, configuracao.pasta_backups)  # RNF05: cópia a cada abertura
        except (OSError, sqlite3.Error) as erro:
            registro.log.exception("Falha na cópia de segurança")
            _avisar("showwarning", f"Não foi possível fazer a cópia de segurança:\n{erro}")

        from sistema_vendas.ui.app import Aplicacao
        from sistema_vendas.ui.contexto import Contexto

        Aplicacao(Contexto(con, configuracao)).mainloop()
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())
