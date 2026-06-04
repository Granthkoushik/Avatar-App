# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['server.py'],
    pathex=['C:\\AVATAR_APP'],
    binaries=[],
    datas=[('C:\\Users\\grant\\AppData\\Roaming\\Python\\Python311\\site-packages\\vosk', 'vosk')],
    hiddenimports=['state', 'main', 'commands', 'voice', 'wake', 'ai', 'indexer', 'screen_brightness_control'],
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
    a.binaries,
    a.datas,
    [],
    name='server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
