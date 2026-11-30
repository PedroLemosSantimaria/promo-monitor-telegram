"""Proteção dos dados sensíveis (api_hash e sessão do Telegram).

- Windows: DPAPI. Só o MESMO usuário do Windows, no MESMO PC, consegue ler.
- Linux/macOS: chaveiro do sistema (GNOME Keyring, KWallet, Keychain) via `keyring`;
  o arquivo em disco guarda só uma referência ("keyring:<nome>").
- Sem chaveiro disponível: base64 em arquivo com permissão 600 (só o seu usuário lê)
  e um aviso no log.
"""
from __future__ import annotations

import base64
import logging
import sys

log = logging.getLogger(__name__)

_ENTROPY = b"PromoMonitor.v1"


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32
    _UI_FORBIDDEN = 0x1

    def _blob(data: bytes):
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    def _call(fn, data: bytes) -> bytes:
        inp, _keep = _blob(data)
        ent, _keep2 = _blob(_ENTROPY)
        out = _Blob()
        ok = fn(ctypes.byref(inp), None, ctypes.byref(ent), None, None, _UI_FORBIDDEN, ctypes.byref(out))
        if not ok:
            raise ctypes.WinError()
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            _kernel32.LocalFree(out.pbData)

    def _protect(data: bytes) -> bytes:
        return _call(_crypt32.CryptProtectData, data)

    def _unprotect(data: bytes) -> bytes:
        return _call(_crypt32.CryptUnprotectData, data)

    PREFIX = "dpapi:"
else:
    def _protect(data: bytes) -> bytes:
        return data

    def _unprotect(data: bytes) -> bytes:
        return data

    PREFIX = "plain:"


_KEYRING_SERVICE = "PromoMonitor"


def _keyring():
    if sys.platform == "win32":
        return None
    try:
        import keyring
        from keyring.backends import fail
        kr = keyring.get_keyring()
        if isinstance(kr, fail.Keyring) or "chainer" in type(kr).__module__ and not kr.backends:
            return None
        return keyring
    except Exception:
        return None


def protect(text: str, name: str = "") -> str:
    if not text:
        return ""
    if PREFIX == "plain:" and name:
        kr = _keyring()
        if kr is not None:
            try:
                kr.set_password(_KEYRING_SERVICE, name, text)
                return f"keyring:{name}"
            except Exception as e:
                log.warning("Chaveiro do sistema indisponível (%s); usando arquivo protegido.", type(e).__name__)
        log.warning("Sem chaveiro do sistema: dado sensível salvo em arquivo com permissão restrita (600).")
    return PREFIX + base64.b64encode(_protect(text.encode("utf-8"))).decode("ascii")


def unprotect(value: str, name: str = "") -> str:
    """Retorna '' se não conseguir decifrar (outro usuário/PC, arquivo corrompido)."""
    if not value:
        return ""
    try:
        prefix, _, rest = value.partition(":")
        if prefix == "keyring":
            kr = _keyring()
            return (kr.get_password(_KEYRING_SERVICE, rest) or "") if kr else ""
        raw = base64.b64decode(rest)
        if prefix == "dpapi":
            if sys.platform != "win32":
                return ""
            return _unprotect(raw).decode("utf-8")
        if prefix == "plain":
            return raw.decode("utf-8")
    except Exception as e:
        log.warning("Não foi possível decifrar um dado salvo: %s", type(e).__name__)
    return ""


def forget(name: str) -> None:
    """Apaga o segredo do chaveiro do sistema (se estiver lá)."""
    kr = _keyring()
    if kr is not None:
        try:
            kr.delete_password(_KEYRING_SERVICE, name)
        except Exception:
            pass
