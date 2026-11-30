"""Gera o executável do Promo Monitor.

- Windows: dist/PromoMonitor.exe
- Linux:   dist/PromoMonitor-linux-x86_64.tar.gz  (binário + instalador + atalho)

Uso: python build.py   (requer: pip install -r requirements.txt pyinstaller)
"""
import platform
import shutil
import sys
import tarfile
from pathlib import Path

import PyInstaller.__main__

from promo_monitor import __version__
from promo_monitor.icon import make_icon

ROOT = Path(__file__).parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"
BUILD.mkdir(exist_ok=True)
IS_WIN = sys.platform == "win32"

common = [
    str(ROOT / "run.py"),
    "--name", "PromoMonitor",
    "--onefile",
    "--windowed",
    "--noconfirm",
    "--clean",
    "--hidden-import", "PIL._tkinter_finder",
    "--distpath", str(DIST),
    "--workpath", str(BUILD / "pyinstaller"),
    "--specpath", str(BUILD),
]


def build_windows():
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
    PyInstaller.__main__.run(common + [
        "--icon", str(ico),
        "--version-file", str(BUILD / "version.txt"),
        "--hidden-import", "pystray._win32",
    ])
    print(f"\nPronto: {DIST / 'PromoMonitor.exe'}")


def build_linux():
    PyInstaller.__main__.run(common + [
        "--hidden-import", "pystray._xorg",
        "--collect-submodules", "keyring.backends",
        "--copy-metadata", "keyring",          # o keyring acha os backends pelos metadados
    ])
    arch = {"x86_64": "x86_64", "amd64": "x86_64", "aarch64": "arm64"}.get(platform.machine().lower(), platform.machine())
    pkg = BUILD / "PromoMonitor"
    if pkg.exists():
        shutil.rmtree(pkg)
    pkg.mkdir(parents=True)
    shutil.copy2(DIST / "PromoMonitor", pkg / "PromoMonitor")
    make_icon(256).save(pkg / "promo-monitor.png")
    shutil.copy2(ROOT / "linux" / "install.sh", pkg / "install.sh")
    shutil.copy2(ROOT / "linux" / "uninstall.sh", pkg / "uninstall.sh")
    shutil.copy2(ROOT / "LICENSE", pkg / "LICENSE")
    for f in ("PromoMonitor", "install.sh", "uninstall.sh"):
        (pkg / f).chmod(0o755)
    out = DIST / f"PromoMonitor-linux-{arch}.tar.gz"
    with tarfile.open(out, "w:gz") as tar:
        tar.add(pkg, arcname="PromoMonitor")
    print(f"\nPronto: {out}")


if __name__ == "__main__":
    build_windows() if IS_WIN else build_linux()
