import json

from promo_monitor import config, secure
from promo_monitor.matcher import Rule


def test_secure_roundtrip():
    enc = secure.protect("segredo123")
    assert "segredo123" not in enc
    assert secure.unprotect(enc) == "segredo123"
    assert secure.unprotect("lixo:???") == ""
    assert secure.protect("") == ""


def test_config_never_saves_plain_hash(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    c = config.Config(api_id=123, api_hash="abcdef0123456789", rules=[Rule(name="x", keywords=["mouse"])])
    c.save()
    raw = (tmp_path / "config.json").read_text("utf-8")
    assert "abcdef0123456789" not in raw
    loaded = config.Config.load()
    assert loaded.api_hash == "abcdef0123456789" and loaded.rules[0].name == "x"


def test_migrates_old_plain_config(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    (tmp_path / "config.json").write_text(json.dumps({"api_id": 1, "api_hash": "old", "desktop_notify": True}))
    assert config.Config.load().api_hash == "old"
    assert '"api_hash":' not in (tmp_path / "config.json").read_text()


class _FakeKeyring:
    def __init__(self):
        self.store = {}

    def set_password(self, svc, name, value):
        self.store[(svc, name)] = value

    def get_password(self, svc, name):
        return self.store.get((svc, name))

    def delete_password(self, svc, name):
        self.store.pop((svc, name), None)


def test_linux_keyring_keeps_secret_out_of_file(monkeypatch):
    import sys
    if sys.platform == "win32":
        return
    fake = _FakeKeyring()
    monkeypatch.setattr(secure, "_keyring", lambda: fake)
    ref = secure.protect("sessao-super-secreta", "session")
    assert ref == "keyring:session"
    assert secure.unprotect(ref, "session") == "sessao-super-secreta"
    secure.forget("session")
    assert secure.unprotect(ref, "session") == ""


def test_falls_back_when_no_keyring(monkeypatch):
    monkeypatch.setattr(secure, "_keyring", lambda: None)
    enc = secure.protect("abc", "api_hash")
    assert not enc.startswith("keyring:")
    assert secure.unprotect(enc, "api_hash") == "abc"
