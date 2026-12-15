# -*- mode: python ; coding: utf-8 -*-
# Receita do PyInstaller para gerar o executável único do Sistema Marta.
#
#   pyinstaller packaging/marta.spec --noconfirm
#
# Resultado: dist/SistemaMarta.exe (Windows) ou dist/SistemaMarta (Linux/macOS).
# Rode a partir da raiz do repositório.

from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("marta")  # inclui schema.sql, lido em tempo de execução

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
    name="SistemaMarta",
    debug=False,
    strip=False,
    upx=False,        # UPX costuma disparar falsos positivos em antivírus
    console=False,    # programa de janela: não abre o terminal preto
    runtime_tmpdir=None,
)
