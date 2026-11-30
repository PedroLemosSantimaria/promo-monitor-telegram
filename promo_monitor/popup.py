"""Aviso próprio do app no canto inferior direito da tela.

Não depende do sistema de notificações do Windows (que bloqueia apps não
registrados, modo foco etc.), então SEMPRE aparece por cima das outras janelas.
"""
from __future__ import annotations

import tkinter as tk
import webbrowser

from . import winutil

BG = "#1f1d2b"
BG_HOVER = "#272436"
FG = "#ffffff"
FG_DIM = "#a9a6bd"
ACCENT = "#7c5cff"
WIDTH = 380
MARGIN = 12
GAP = 8
MAX_VISIBLE = 5


class Popup(tk.Toplevel):
    def __init__(self, manager: "PopupManager", title: str, body: str, footer: str,
                 url: str | None, tg_url: str | None, seconds: int):
        super().__init__(manager.root)
        self.manager = manager
        self.url, self.tg_url, self.seconds = url, tg_url, seconds
        self._timer = None

        self.overrideredirect(True)                 # sem barra de título
        self.attributes("-topmost", True)
        try:
            self.attributes("-alpha", 0.97)
            self.attributes("-toolwindow", True)    # Windows: não aparece no Alt+Tab
        except tk.TclError:
            pass
        try:
            self.attributes("-type", "notification")  # Linux/X11: tratado como notificação
        except tk.TclError:
            pass
        self.configure(bg=ACCENT)

        outer = tk.Frame(self, bg=BG, cursor="hand2")
        outer.pack(fill="both", expand=True, padx=(4, 0))   # faixa roxa à esquerda
        self.outer = outer

        head = tk.Frame(outer, bg=BG)
        head.pack(fill="x", padx=12, pady=(10, 2))
        tk.Label(head, text=title, bg=BG, fg=FG, font=("Segoe UI", 11, "bold"),
                 anchor="w", justify="left", wraplength=WIDTH - 70).pack(side="left", fill="x", expand=True)
        close = tk.Label(head, text="✕", bg=BG, fg=FG_DIM, font=("Segoe UI", 11), cursor="hand2")
        close.pack(side="right", anchor="n")
        close.bind("<Button-1>", lambda e: self.close())

        tk.Label(outer, text=body, bg=BG, fg=FG, font=("Segoe UI", 10), anchor="w",
                 justify="left", wraplength=WIDTH - 30).pack(fill="x", padx=12)
        tk.Label(outer, text=footer, bg=BG, fg=FG_DIM, font=("Segoe UI", 9), anchor="w",
                 justify="left", wraplength=WIDTH - 30).pack(fill="x", padx=12, pady=(4, 0))

        btns = tk.Frame(outer, bg=BG)
        btns.pack(fill="x", padx=12, pady=(8, 10))
        if url:
            self._button(btns, "Abrir oferta", url, primary=True)
        if tg_url and tg_url != url:
            self._button(btns, "Ver no Telegram", tg_url)

        for w in self._all_widgets(outer):
            if w is not close and not isinstance(w, tk.Button):
                w.bind("<Button-1>", lambda e: self._open(self.url or self.tg_url))
        self.bind("<Enter>", self._hover_on)
        self.bind("<Leave>", self._hover_off)
        self._start_timer()

    def _all_widgets(self, w):
        yield w
        for c in w.winfo_children():
            yield from self._all_widgets(c)

    def _button(self, parent, text, url, primary=False):
        b = tk.Button(parent, text=text, relief="flat", bd=0, padx=12, pady=4, cursor="hand2",
                      font=("Segoe UI", 9, "bold" if primary else "normal"),
                      bg=ACCENT if primary else "#3a3750", fg=FG,
                      activebackground="#9b83ff" if primary else "#4a4766", activeforeground=FG,
                      command=lambda: self._open(url))
        b.pack(side="left", padx=(0, 6))

    def _open(self, url):
        if url:
            webbrowser.open(url)
        self.close()

    def _start_timer(self):
        if self.seconds > 0:
            self._timer = self.after(self.seconds * 1000, self.close)

    def _hover_on(self, _):
        if self._timer:
            self.after_cancel(self._timer)
            self._timer = None

    def _hover_off(self, e):
        # <Leave> também dispara ao passar entre widgets filhos; confere se saiu mesmo
        x, y = self.winfo_pointerxy()
        if self.winfo_containing(x, y) is None or not str(self.winfo_containing(x, y)).startswith(str(self)):
            if self._timer is None:
                self._start_timer()

    def close(self):
        self.manager._remove(self)
        try:
            self.destroy()
        except tk.TclError:
            pass


class PopupManager:
    def __init__(self, root: tk.Misc):
        self.root = root
        self.popups: list[Popup] = []

    def show(self, title, body, footer="", url=None, tg_url=None, seconds=20, sound=True):
        while len(self.popups) >= MAX_VISIBLE:
            self.popups[0].close()
        p = Popup(self, title, body, footer, url, tg_url, seconds)
        self.popups.append(p)
        self._layout()
        if sound:
            winutil.play_sound(self.root)

    def _remove(self, p):
        if p in self.popups:
            self.popups.remove(p)
            self._layout()

    def _layout(self):
        left, top, right, bottom = winutil.work_area(self.root)
        y = bottom - MARGIN
        for p in reversed(self.popups):                   # mais novo embaixo
            p.update_idletasks()
            h = p.winfo_reqheight()
            y -= h
            geo = f"{WIDTH}x{h}+{right - WIDTH - MARGIN}+{max(top, y)}"
            p.geometry(geo)
            p.lift()
            # alguns gerenciadores de janela ignoram o 1º movimento de janelas sem borda;
            # reaplica logo depois para garantir a posição
            p.after(60, lambda p=p, geo=geo: p.winfo_exists() and p.geometry(geo))
            y -= GAP
