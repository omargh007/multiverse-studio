# -*- mode: python ; coding: utf-8 -*-
# Builds the Windows app: a folder with "Multiverse Studio.exe" that runs without Python.
# From the repo root, with the virtual environment active:
#   pip install -e ".[exe]"
#   pyinstaller --noconfirm --clean packaging/multiverse-studio.spec
# The result is dist/Multiverse Studio/. Zip that whole folder to share it.
# app.py is copied as a file because Streamlit runs it as a script, not as an import.
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all
from PyInstaller.utils.hooks import copy_metadata

datas = [('../src/multiverse_studio/gui/app.py', 'multiverse_studio/gui')]
binaries = []
hiddenimports = []
datas += collect_data_files('altair')
datas += copy_metadata('streamlit')
datas += copy_metadata('multiverse-studio')
hiddenimports += collect_submodules('multiverse_studio')
tmp_ret = collect_all('streamlit')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['../src/multiverse_studio/__main__.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Multiverse Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Multiverse Studio',
)
