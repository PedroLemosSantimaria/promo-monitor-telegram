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
