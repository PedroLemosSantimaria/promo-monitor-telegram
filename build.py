"""Gera dist/PromoMonitor.exe. Uso: python build.py  (requer: pip install -r requirements.txt pyinstaller)"""
from pathlib import Path

import PyInstaller.__main__

from promo_monitor import __version__
from promo_monitor.icon import make_icon

ROOT = Path(__file__).parent
BUILD = ROOT / "build"
BUILD.mkdir(exist_ok=True)

ico = BUILD / "icon.ico"
make_icon(256).save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

# metadados do .exe (aparecem em Propriedades > Detalhes)
v = tuple(int(x) for x in __version__.split(".")) + (0,)
(BUILD / "version.txt").write_text(f"""
VSVersionInfo(
  ffi=FixedFileInfo(filevers={v}, prodvers={v}),
  kids=[StringFileInfo([StringTable('041604B0', [
    StringStruct('FileDescription', 'Promo Monitor - alertas de promoções do Telegram'),
    StringStruct('ProductName', 'Promo Monitor'),
    StringStruct('FileVersion', '{__version__}'),
    StringStruct('ProductVersion', '{__version__}'),
    StringStruct('OriginalFilename', 'PromoMonitor.exe')])]),
    VarFileInfo([VarStruct('Translation', [1046, 1200])])]
)
""", "utf-8")

PyInstaller.__main__.run([
    str(ROOT / "run.py"),
    "--name", "PromoMonitor",
    "--onefile",
    "--windowed",
    "--noconfirm",
    "--clean",
    "--icon", str(ico),
    "--version-file", str(BUILD / "version.txt"),
    "--hidden-import", "pystray._win32",
    "--hidden-import", "PIL._tkinter_finder",
    "--distpath", str(ROOT / "dist"),
    "--workpath", str(BUILD / "pyinstaller"),
    "--specpath", str(BUILD),
])
print("\nPronto: dist/PromoMonitor.exe")
