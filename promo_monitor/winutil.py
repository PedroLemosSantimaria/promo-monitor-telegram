"""Integrações com o Windows: instância única, iniciar com o Windows, som, área útil da tela."""
from __future__ import annotations

import sys

IS_WIN = sys.platform == "win32"
IS_FROZEN = getattr(sys, "frozen", False)      # rodando como .exe (PyInstaller)
APP_NAME = "PromoMonitor"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_mutex = None


def enable_dpi_awareness() -> None:
    if IS_WIN:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def already_running() -> bool:
    """True se já existe outra janela do app aberta (evita 2 conexões na mesma conta)."""
    global _mutex
    if not IS_WIN:
        return False
    import ctypes
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\PromoMonitorSingleInstance")
    return ctypes.windll.kernel32.GetLastError() == 183   # ERROR_ALREADY_EXISTS


def play_sound(root=None) -> None:
    if IS_WIN:
        try:
            import winsound
            winsound.PlaySound("SystemNotification", winsound.SND_ALIAS | winsound.SND_ASYNC)
            return
        except Exception:
            pass
    if root is not None:
        root.bell()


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


def autostart_supported() -> bool:
    return IS_WIN and IS_FROZEN


def _autostart_cmd() -> str:
    return f'"{sys.executable}" --minimized'


def get_autostart() -> bool:
    if not autostart_supported():
        return False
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
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, _autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass
