# -*- mode: python ; coding: utf-8 -*-
# Receita do PyInstaller para gerar o executável único do Sistema Vendas.
#
#   pyinstaller packaging/sistema_vendas.spec --noconfirm
#
# Resultado: dist/SistemaVendas.exe (Windows) ou dist/SistemaVendas (Linux/macOS).
# Rode a partir da raiz do repositório.

from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("sistema_vendas")  # inclui as migrações .sql, lidas em tempo de execução

a = Analysis(
    ["launcher.py"],
    pathex=["../src"],
    datas=datas,
    hiddenimports=[],
    excludes=["pytest", "unittest.mock", "pydoc"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SistemaVendas",
    debug=False,
    strip=False,
    upx=False,        # UPX costuma disparar falsos positivos em antivírus
    console=False,    # programa de janela: não abre o terminal preto
    runtime_tmpdir=None,
)
