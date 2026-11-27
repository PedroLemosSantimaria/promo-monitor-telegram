"""Conexão com o Telegram (Telethon) rodando numa thread própria com asyncio.

O Telegram EMPURRA as mensagens novas para o cliente (não há polling), então
o aviso sai normalmente em menos de 1 segundo após a postagem.

Privacidade: o conteúdo das mensagens nunca é gravado em disco nem no log.
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Callable

from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.types import Channel, Chat

from . import __version__, config, notifier
from .config import Config
from .matcher import Deduplicator, Matcher, first_url

log = logging.getLogger(__name__)

Emit = Callable[[str, dict], None]          # (tipo, dados) -> GUI
Ask = Callable[[str, bool], str]            # (pergunta, secreto) -> resposta


def fmt_price(p: float | None) -> str:
    if p is None:
        return ""
    return f"R$ {p:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class Monitor(threading.Thread):
    def __init__(self, cfg: Config, emit: Emit, ask: Ask):
        super().__init__(daemon=True, name="telegram-monitor")
        self.cfg = cfg
        self.emit = emit
        self.ask = ask
        self.loop = asyncio.new_event_loop()
        self.client: TelegramClient | None = None
        self.connected = False
        self.matcher = Matcher(cfg.rules)
        self.dedup = Deduplicator()
        self.chat_filter: set[int] = set(cfg.chats)

    # ---------- chamado pela GUI (outra thread) ----------
    def reload(self, cfg: Config) -> None:
        self.cfg = cfg
        self.matcher = Matcher(cfg.rules)        # troca atômica de referência
        self.chat_filter = set(cfg.chats)

    def call(self, coro, timeout: float = 60):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    def stop(self) -> None:
        if self.client and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self.client.disconnect(), self.loop)

    # ---------- thread ----------
    def run(self) -> None:
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._main())
        except Exception as e:
            log.exception("monitor parou")
            msg = str(e)
            if "api_id" in msg.lower() or "api_hash" in msg.lower():
                msg = "api_id/api_hash inválidos — confira em Configurações"
            self.emit("status", {"text": f"Erro: {msg}", "ok": False})
        finally:
            self.connected = False

    async def _main(self) -> None:
        self.emit("status", {"text": "Conectando ao Telegram…", "ok": None})
        self.client = TelegramClient(
            StringSession(config.load_session()), self.cfg.api_id, self.cfg.api_hash,
            device_model="Promo Monitor", app_version=__version__,
            receive_updates=True, catch_up=True,
        )
        await self.client.start(
            phone=lambda: self.ask("Seu número com DDI (ex: +5511999999999):", False),
            code_callback=lambda: self.ask("Código que o Telegram enviou para você:", False),
            password=lambda: self.ask("Senha de verificação em duas etapas (2FA):", True),
        )
        config.save_session(self.client.session.save())   # criptografado
        me = await self.client.get_me()
        # aquece o cache de entidades: evita chamadas de rede ao receber mensagens
        await self.client.get_dialogs(limit=None)

        self.client.add_event_handler(self._on_message, events.NewMessage())
        self.client.add_event_handler(self._on_message, events.MessageEdited())
        self.connected = True
        self.emit("status", {"text": f"Monitorando como {me.first_name}", "ok": True})
        await self.client.run_until_disconnected()
        self.connected = False
        self.emit("status", {"text": "Desconectado", "ok": False})

    async def _on_message(self, event) -> None:
        t0 = time.perf_counter()
        if event.is_private:
            return
        if self.chat_filter and event.chat_id not in self.chat_filter:
            return
        text = event.raw_text
        if not text:
            return
        matches = self.matcher.match(text)
        if not matches:
            return

        chat = event.chat or await event.get_chat()
        chat_title = getattr(chat, "title", None) or "?"
        tg_link = self._message_link(chat, event.id)
        product_link = first_url(text)
        click = (product_link or tg_link) if self.cfg.open_product_link else (tg_link or product_link)
        delay = (datetime.now(timezone.utc) - event.message.date).total_seconds()
        first_line = next((l.strip() for l in text.splitlines() if l.strip()), text)[:180]

        for rule, price in matches:
            if self.dedup.seen(rule.id, text):
                continue
            price_txt = f" — {fmt_price(price)}" if price else ""
            title = f"🔔 {rule.name}{price_txt}"
            # 1º o aviso no PC (vai direto para a fila da GUI, sem rede)
            self.emit("match", {
                "time": datetime.now().strftime("%H:%M:%S"),
                "chat": chat_title, "rule": rule.name, "price": price, "title": title,
                "first_line": first_line, "text": text, "click": click,
                "tg_link": tg_link, "product_link": product_link,
                "delay": max(delay, 0.0), "proc_ms": (time.perf_counter() - t0) * 1000,
            })
            if self.cfg.ntfy_topic:
                asyncio.create_task(notifier.notify_phone(
                    self.cfg.ntfy_topic, title, f"{first_line}\n📢 {chat_title}", click))

    @staticmethod
    def _message_link(chat, msg_id: int) -> str | None:
        username = getattr(chat, "username", None)
        if username:
            return f"https://t.me/{username}/{msg_id}"
        if isinstance(chat, Channel):            # supergrupo/canal privado
            return f"https://t.me/c/{chat.id}/{msg_id}"
        return None

    async def list_chats(self) -> list[dict]:
        out = []
        async for d in self.client.iter_dialogs():
            if isinstance(d.entity, (Channel, Chat)):
                kind = "Canal" if getattr(d.entity, "broadcast", False) else "Grupo"
                out.append({"id": d.id, "title": d.name, "kind": kind})
        return out

    async def logout(self) -> None:
        await self.client.log_out()
