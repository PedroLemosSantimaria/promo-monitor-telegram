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
from telethon.tl.functions.account import UpdateStatusRequest
from telethon.tl.types import Channel, Chat
from telethon.utils import get_peer_id

from . import __version__, config, notifier
from .config import Config
from .matcher import Matcher, PromoDeduplicator, SeenMessages, first_url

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
        self.dedup = PromoDeduplicator(cfg.dedupe_minutes)
        self.seen = SeenMessages()
        self.chat_filter: set[int] = set(cfg.chats)
        # cache local dos grupos: o aviso sai sem precisar consultar o Telegram
        self.chat_info: dict[int, tuple[str, str | None, int | None]] = {}

    # ---------- chamado pela GUI (outra thread) ----------
    def reload(self, cfg: Config) -> None:
        self.cfg = cfg
        self.matcher = Matcher(cfg.rules)        # troca atômica de referência
        self.chat_filter = set(cfg.chats)
        self.dedup.set_window(cfg.dedupe_minutes)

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
        try:
            import cryptg  # noqa: F401  (criptografia nativa: decifra mensagens bem mais rápido)
            log.info("cryptg ativo")
        except ImportError:
            log.warning("cryptg não instalado: usando criptografia em Python puro (mais lenta)")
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

        # handlers ANTES de carregar a lista de grupos: nada se perde na inicialização
        self.client.add_event_handler(self._on_message, events.NewMessage())
        self.client.add_event_handler(self._on_message, events.MessageEdited())
        self.connected = True
        self.emit("status", {"text": f"Monitorando como {me.first_name}", "ok": True})
        asyncio.create_task(self._load_chat_cache())
        asyncio.create_task(self._keep_online_loop())
        await self.client.run_until_disconnected()
        self.connected = False
        self.emit("status", {"text": "Desconectado", "ok": False})

    def _remember_chat(self, chat) -> tuple[str, str | None, int | None]:
        title = getattr(chat, "title", None) or "?"
        username = getattr(chat, "username", None)
        channel_id = chat.id if isinstance(chat, Channel) else None
        info = (title, username, channel_id)
        try:
            self.chat_info[get_peer_id(chat)] = info
        except Exception:
            pass
        return info

    async def _load_chat_cache(self) -> None:
        try:
            async for d in self.client.iter_dialogs():
                if isinstance(d.entity, (Channel, Chat)):
                    self._remember_chat(d.entity)
        except Exception as e:
            log.warning("Falha ao carregar grupos: %s", type(e).__name__)

    async def _keep_online_loop(self) -> None:
        """Modo baixa latência: o Telegram prioriza entregar mensagens a sessões online."""
        was_on = False
        while self.client.is_connected():
            on = self.cfg.keep_online
            try:
                if on:
                    await self.client(UpdateStatusRequest(offline=False))
                elif was_on:
                    await self.client(UpdateStatusRequest(offline=True))
            except Exception as e:
                log.debug("UpdateStatus: %s", type(e).__name__)
            was_on = on
            await asyncio.sleep(45)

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
        # edição de uma mensagem que já gerou aviso: ignora
        if not self.seen.add(event.chat_id, event.id):
            return
        price = next((p for _, p in matches if p is not None), None)
        repeat = self.cfg.dedupe_enabled and self.dedup.is_repeat(text, price)

        info = self.chat_info.get(event.chat_id)
        if info is None:
            chat = event.chat or await event.get_chat()
            info = self._remember_chat(chat)
        chat_title, username, channel_id = info
        tg_link = self._message_link(username, channel_id, event.id)
        product_link = first_url(text)
        click = (product_link or tg_link) if self.cfg.open_product_link else (tg_link or product_link)
        sent = event.message.edit_date or event.message.date
        delay = (datetime.now(timezone.utc) - sent).total_seconds()
        first_line = next((l.strip() for l in text.splitlines() if l.strip()), text)[:180]

        # um único aviso por mensagem, mesmo que ela combine com vários alertas
        rule_names = ", ".join(dict.fromkeys(r.name for r, _ in matches))
        price_txt = f" — {fmt_price(price)}" if price else ""
        title = f"🔔 {rule_names}{price_txt}"
        # 1º o aviso no PC (fila da GUI, sem rede)
        self.emit("match", {
            "time": datetime.now().strftime("%H:%M:%S"),
            "chat": chat_title, "rule": rule_names, "price": price, "title": title,
            "first_line": first_line, "text": text, "click": click,
            "tg_link": tg_link, "product_link": product_link,
            "delay": max(delay, 0.0), "proc_ms": (time.perf_counter() - t0) * 1000,
            "repeat": repeat,
        })
        if self.cfg.ntfy_topic and not repeat:
            asyncio.create_task(notifier.notify_phone(
                self.cfg.ntfy_topic, title, f"{first_line}\n📢 {chat_title}", click))

    @staticmethod
    def _message_link(username: str | None, channel_id: int | None, msg_id: int) -> str | None:
        if username:
            return f"https://t.me/{username}/{msg_id}"
        if channel_id:                           # supergrupo/canal privado
            return f"https://t.me/c/{channel_id}/{msg_id}"
        return None

    async def list_chats(self) -> list[dict]:
        out = []
        async for d in self.client.iter_dialogs():
            if isinstance(d.entity, (Channel, Chat)):
                self._remember_chat(d.entity)
                kind = "Canal" if getattr(d.entity, "broadcast", False) else "Grupo"
                out.append({"id": d.id, "title": d.name, "kind": kind})
        return out

    async def logout(self) -> None:
        await self.client.log_out()
