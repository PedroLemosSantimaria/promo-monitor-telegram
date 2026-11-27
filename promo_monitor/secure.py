"""Criptografia dos dados sensíveis (api_hash e sessão do Telegram).

No Windows usa o DPAPI: os dados só podem ser lidos pelo MESMO usuário do
Windows, no MESMO computador. Copiar a pasta para outro PC não dá acesso à conta.
Em outros sistemas cai para base64 (apenas ofuscação) e avisa no log.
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


def protect(text: str) -> str:
    if not text:
        return ""
    if PREFIX == "plain:":
        log.warning("Sem DPAPI neste sistema: dados sensíveis só ofuscados (base64).")
    return PREFIX + base64.b64encode(_protect(text.encode("utf-8"))).decode("ascii")


def unprotect(value: str) -> str:
    """Retorna '' se não conseguir decifrar (outro usuário/PC, arquivo corrompido)."""
    if not value:
        return ""
    try:
        prefix, _, b64 = value.partition(":")
        raw = base64.b64decode(b64)
        if prefix == "dpapi":
            if sys.platform != "win32":
                return ""
            return _unprotect(raw).decode("utf-8")
        if prefix == "plain":
            return raw.decode("utf-8")
    except Exception as e:
        log.warning("Não foi possível decifrar um dado salvo: %s", type(e).__name__)
    return ""
