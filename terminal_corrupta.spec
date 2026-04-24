# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec para Terminal Corrupta
Genera un ejecutable único con todos los assets incluidos.

Linux:   pyinstaller terminal_corrupta.spec
Windows: pyinstaller terminal_corrupta.spec   (en cmd/PowerShell)
"""

import sys
from pathlib import Path

block_cipher = None

# Assets a empaquetar dentro del exe
added_files = [
    ('dnb_8bit_loop.mid', '.'),
    ('adhd.mp3',          '.'),
]

a = Analysis(
    ['juego_8bit.py'],
    pathex=['.'],
    binaries=[],
    datas=added_files,
    hiddenimports=[
        'pygame',
        'pygame.mixer',
        'pygame.font',
        'pygame.display',
        'pygame.event',
        'pygame.key',
        'pygame.locals',
        'pygame._sdl2',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TerminalCorrupta',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # sin ventana de consola negra al lanzar
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon='icon.ico',      # descomenta si tienes un icono .ico
)
