"""Aviso no celular via ntfy.sh (opcional). O aviso no PC fica em popup.py."""
from __future__ import annotations

import asyncio
import json
import logging
import secrets
import urllib.request

log = logging.getLogger(__name__)


def random_topic() -> str:
    return "promo-" + secrets.token_urlsafe(12).replace("_", "").replace("-", "").lower()


def _post_ntfy(topic: str, title: str, body: str, url: str | None) -> None:
    payload = {"topic": topic, "title": title, "message": body, "priority": 4, "tags": ["moneybag"]}
    if url:
        payload["click"] = url
    req = urllib.request.Request(
        "https://ntfy.sh", data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "PromoMonitor"},
    )
    urllib.request.urlopen(req, timeout=10).read()


async def notify_phone(topic: str, title: str, body: str, url: str | None) -> None:
    try:
        await asyncio.to_thread(_post_ntfy, topic, title, body, url)
    except Exception as e:
        log.error("ntfy falhou: %s", type(e).__name__)
