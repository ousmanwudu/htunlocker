# -*- mode: python -*-
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

a = Analysis(
    ['src/flash_desktop/main.py'],
    pathex=['src'],
    binaries=[],
    datas=collect_data_files('flash_desktop') + [
        ('src/flash_desktop/resources/style.qss',
         'flash_desktop/resources'),
    ],
    hiddenimports=['engines', 'usb', 'keyring'],
    hookspath=[],
    runtime_hooks=[],
    excludes=['PyQt5', 'PyQt6', 'PySide2'],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [],
          name='flash-desktop',
          console=False,
          icon=None)
coll = COLLECT(exe, a.binaries, a.datas, name='flash-desktop')