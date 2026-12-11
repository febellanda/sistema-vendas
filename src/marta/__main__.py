"""Ponto de entrada:  python -m marta   (ou o comando `sistema-marta`)."""

from __future__ import annotations

import sys
from tkinter import messagebox

from marta import config
from marta.banco import conectar, fazer_backup


def main() -> int:
    configuracao = config.carregar()
    configuracao.criar_pastas()
    con = conectar(configuracao.arquivo_banco)
    try:
        fazer_backup(con, configuracao.pasta_backups)  # RNF05: cópia a cada abertura
    except OSError as erro:
        messagebox.showwarning("Backup", f"Não foi possível fazer a cópia de segurança:\n{erro}")

    from marta.ui.app import Aplicacao
    from marta.ui.contexto import Contexto

    try:
        Aplicacao(Contexto(con, configuracao)).mainloop()
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
