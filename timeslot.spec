# -*- mode: python ; coding: utf-8 -*-
#
# timeslot.spec — PyInstaller build spec for TimeSlot
#
# Build with:
#   pyinstaller timeslot.spec
#
# Output: dist/TimeSlot.exe  (single file, no console window)

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets/icon.ico', 'assets'),
    ],
    hiddenimports=[
        # pystray Windows backend
        'pystray._win32',
        # plyer Windows notification backend
        'plyer.platforms.win.notification',
        # PIL / Pillow internals sometimes missed
        'PIL._tkinter_finder',
        'PIL.ImageDraw',
        'PIL.Image',
        # stdlib modules that PyInstaller may overlook
        'winreg',
        'winsound',
        'tkinter',
        'tkinter.ttk',
        'tkinter.messagebox',
        'calendar',
        'csv',
        'tempfile',
        'threading',
        'json',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Trim unused heavy packages
        'matplotlib',
        'numpy',
        'scipy',
        'pandas',
        'IPython',
        'jupyter',
        'notebook',
    ],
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
    name='TimeSlot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,            # compress with UPX if available (reduces .exe size)
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,       # no console window — runs silently in tray
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',
    version=None,
)
