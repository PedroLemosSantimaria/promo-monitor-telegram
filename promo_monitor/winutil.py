"""Integração com o sistema (Windows e Linux): instância única, iniciar com o
sistema, som e área útil da tela."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

IS_WIN = sys.platform == "win32"
IS_LINUX = sys.platform.startswith("linux")
IS_FROZEN = getattr(sys, "frozen", False)      # rodando como executável (PyInstaller)
APP_NAME = "PromoMonitor"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_lock = None


def enable_dpi_awareness() -> None:
    if IS_WIN:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


# ------------------------------------------------------------ instância única
def already_running() -> bool:
    """True se já existe outra janela do app aberta (evita 2 conexões na mesma conta)."""
    global _lock
    if IS_WIN:
        import ctypes
        _lock = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\PromoMonitorSingleInstance")
        return ctypes.windll.kernel32.GetLastError() == 183   # ERROR_ALREADY_EXISTS
    try:
        import fcntl
        from .config import data_dir
        _lock = open(data_dir() / "app.lock", "w")
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    except Exception:
        return False


# ------------------------------------------------------------ som
_LINUX_SOUNDS = [
    "/usr/share/sounds/freedesktop/stereo/message-new-instant.oga",
    "/usr/share/sounds/freedesktop/stereo/bell.oga",
    "/usr/share/sounds/freedesktop/stereo/complete.oga",
]


def play_sound(root=None) -> None:
    if IS_WIN:
        try:
            import winsound
            winsound.PlaySound("SystemNotification", winsound.SND_ALIAS | winsound.SND_ASYNC)
            return
        except Exception:
            pass
    elif IS_LINUX:
        sound = next((s for s in _LINUX_SOUNDS if os.path.exists(s)), None)
        for player in ("paplay", "pw-play", "canberra-gtk-play"):
            exe = shutil.which(player)
            if not exe:
                continue
            args = [exe, "-i", "message-new-instant"] if player == "canberra-gtk-play" else [exe, sound]
            if player != "canberra-gtk-play" and not sound:
                continue
            try:
                subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
    if root is not None:
        root.bell()


# ------------------------------------------------------------ tela
def work_area(root) -> tuple[int, int, int, int]:
    """(esquerda, topo, direita, base) da área útil, sem a barra de tarefas."""
    if IS_WIN:
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
            return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


# ------------------------------------------------------------ iniciar com o sistema
def autostart_supported() -> bool:
    return IS_FROZEN and (IS_WIN or IS_LINUX)


def _autostart_cmd() -> str:
    return f'"{sys.executable}" --minimized'


def _linux_autostart_file() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "autostart" / "promo-monitor.desktop"


def get_autostart() -> bool:
    if not autostart_supported():
        return False
    if IS_LINUX:
        f = _linux_autostart_file()
        return f.exists() and sys.executable in f.read_text("utf-8", errors="ignore")
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            val, _ = winreg.QueryValueEx(k, APP_NAME)
            return val == _autostart_cmd()
    except OSError:
        return False


def set_autostart(enabled: bool) -> None:
    if not autostart_supported():
        return
    if IS_LINUX:
        f = _linux_autostart_file()
        if enabled:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(
                "[Desktop Entry]\nType=Application\nName=Promo Monitor\n"
                f"Exec={_autostart_cmd()}\nIcon=promo-monitor\nX-GNOME-Autostart-enabled=true\n",
                "utf-8",
            )
        else:
            f.unlink(missing_ok=True)
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, _autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass
