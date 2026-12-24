"""Script de entrada usado pelo PyInstaller para gerar o executável.

O PyInstaller precisa de um arquivo .py para começar; este só chama o main() do pacote.
"""

import sys

from sistema_vendas.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
