"""Configuração do usuário. Tudo fica em %APPDATA%\\PromoMonitor (nunca na pasta do app),
com api_hash e sessão do Telegram criptografados (ver secure.py)."""
from __future__ import annotations

import json
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import secure
from .matcher import Rule

log = logging.getLogger(__name__)


def data_dir() -> Path:
    base = os.environ.get("APPDATA") if sys.platform == "win32" else None
    d = Path(base) / "PromoMonitor" if base else Path.home() / ".promo_monitor"
    d.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(d, 0o700)               # só o próprio usuário acessa a pasta
    return d


CONFIG_FILE = data_dir() / "config.json"
SESSION_FILE = data_dir() / "session.dat"
LOG_FILE = data_dir() / "promo_monitor.log"
_OLD_SQLITE_SESSION = data_dir() / "telegram"      # versões antigas (arquivo .session aberto)


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, "utf-8")
    if os.name == "posix":
        os.chmod(tmp, 0o600)
    tmp.replace(path)


@dataclass
class Config:
    api_id: int = 0
    api_hash: str = ""                  # só em memória; no disco vai criptografado
    chats: list[int] = field(default_factory=list)   # vazio = todos os grupos/canais
    ntfy_topic: str = ""
    popup_enabled: bool = True
    popup_seconds: int = 20             # 0 = fica até fechar
    sound: bool = True
    open_product_link: bool = True
    close_to_tray: bool = True
    dedupe_enabled: bool = True         # não repetir a mesma promoção
    dedupe_minutes: int = 60            # ...dentro desta janela de tempo
    keep_online: bool = False           # baixa latência: mantém a conta "online"
    rules: list[Rule] = field(default_factory=list)

    @classmethod
    def load(cls) -> "Config":
        if not CONFIG_FILE.exists():
            return cls()
        try:
            d = json.loads(CONFIG_FILE.read_text("utf-8"))
        except Exception:
            log.exception("config.json inválido; começando do zero")
            return cls()
        rules = [Rule.from_dict(r) for r in d.pop("rules", [])]
        plain_hash = d.pop("api_hash", "")            # formato antigo, sem criptografia
        enc_hash = d.pop("api_hash_enc", "")
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        cfg = cls(**known, rules=rules)
        cfg.api_hash = secure.unprotect(enc_hash, "api_hash") if enc_hash else plain_hash
        if plain_hash:
            cfg.save()                                # migra para o formato criptografado
        return cfg

    def save(self) -> None:
        d = {k: getattr(self, k) for k in self.__dataclass_fields__ if k not in ("rules", "api_hash")}
        d["api_hash_enc"] = secure.protect(self.api_hash, "api_hash")
        d["rules"] = [r.to_dict() for r in self.rules]
        _write_atomic(CONFIG_FILE, json.dumps(d, ensure_ascii=False, indent=2))


# ------------------------------------------------------------ sessão do Telegram
def load_session() -> str:
    if SESSION_FILE.exists():
        return secure.unprotect(SESSION_FILE.read_text("ascii").strip(), "session")
    old = _OLD_SQLITE_SESSION.with_suffix(".session")
    if old.exists():                                   # migra sessão antiga
        try:
            from telethon.sessions import SQLiteSession, StringSession
            s = SQLiteSession(str(_OLD_SQLITE_SESSION))
            string = StringSession.save(s)
            s.close()
            if string:
                save_session(string)
            old.unlink(missing_ok=True)
            return string
        except Exception:
            log.exception("Falha ao migrar sessão antiga")
    return ""


def save_session(string: str) -> None:
    if string:
        _write_atomic(SESSION_FILE, secure.protect(string, "session"))


def delete_session() -> None:
    SESSION_FILE.unlink(missing_ok=True)
    secure.forget("session")
    _OLD_SQLITE_SESSION.with_suffix(".session").unlink(missing_ok=True)
