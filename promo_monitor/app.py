"""Interface (Tkinter): alertas, encontrados, grupos e configurações."""
from __future__ import annotations

import concurrent.futures
import logging
import logging.handlers
import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, simpledialog, ttk

from . import __version__, config, winutil
from .categories import CATEGORIES
from .config import Config, LOG_FILE, data_dir
from .matcher import Matcher, Rule, extract_price
from .notifier import random_topic
from .popup import PopupManager

log = logging.getLogger(__name__)


def _parse_price(s: str) -> float | None:
    s = s.strip().replace("R$", "").replace(" ", "")
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


def _fmt_price(p: float | None) -> str:
    if p is None:
        return "—"
    return f"R$ {p:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ====================================================================== regra
class RuleDialog(tk.Toplevel):
    def __init__(self, parent, rule: Rule | None):
        super().__init__(parent)
        self.title("Novo alerta" if rule is None else f"Editar: {rule.name}")
        self.transient(parent)
        self.result: Rule | None = None
        self._orig = rule
        r = rule or Rule(name="", keywords=[])

        f = ttk.Frame(self, padding=12)
        f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text="Categoria pronta:").grid(row=0, column=0, sticky="w")
        self.cat = ttk.Combobox(f, values=["(personalizado)"] + list(CATEGORIES), state="readonly")
        self.cat.set(r.category or "(personalizado)")
        self.cat.grid(row=0, column=1, sticky="ew", pady=3)
        self.cat.bind("<<ComboboxSelected>>", self._apply_category)

        ttk.Label(f, text="Nome do alerta:").grid(row=1, column=0, sticky="w")
        self.name = ttk.Entry(f)
        self.name.insert(0, r.name)
        self.name.grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Label(f, text="Palavras-chave\n(uma alternativa\npor linha):").grid(row=2, column=0, sticky="nw")
        self.kw = tk.Text(f, height=7, width=55)
        self.kw.insert("1.0", "\n".join(r.keywords))
        self.kw.grid(row=2, column=1, sticky="nsew", pady=3)
        f.rowconfigure(2, weight=1)

        ttk.Label(f, text="Ignorar se tiver\n(uma por linha):").grid(row=3, column=0, sticky="nw")
        self.ex = tk.Text(f, height=3, width=55)
        self.ex.insert("1.0", "\n".join(r.exclude))
        self.ex.grid(row=3, column=1, sticky="nsew", pady=3)

        pf = ttk.Frame(f)
        pf.grid(row=4, column=1, sticky="w", pady=3)
        ttk.Label(f, text="Preço (R$):").grid(row=4, column=0, sticky="w")
        ttk.Label(pf, text="mín").pack(side="left")
        self.minp = ttk.Entry(pf, width=10)
        self.minp.pack(side="left", padx=(2, 10))
        ttk.Label(pf, text="máx").pack(side="left")
        self.maxp = ttk.Entry(pf, width=10)
        self.maxp.pack(side="left", padx=2)
        ttk.Label(pf, text="(vazio = qualquer preço)", foreground="gray").pack(side="left", padx=8)
        if r.min_price is not None:
            self.minp.insert(0, str(r.min_price).replace(".", ","))
        if r.max_price is not None:
            self.maxp.insert(0, str(r.max_price).replace(".", ","))

        self.nowprice = tk.BooleanVar(value=r.notify_without_price)
        ttk.Checkbutton(f, text="Avisar mesmo se a mensagem não tiver preço", variable=self.nowprice)\
            .grid(row=5, column=1, sticky="w")
        self.enabled = tk.BooleanVar(value=r.enabled)
        ttk.Checkbutton(f, text="Ativo", variable=self.enabled).grid(row=6, column=1, sticky="w")

        help_ = ('Dicas:  b550m aorus  → as duas palavras, em qualquer ordem   |   '
                 '"placa mae"  → frase exata\nre:rtx\\s?40[67]0  → expressão regular   |   '
                 'acentos e maiúsculas são ignorados; "b550" também acha "b550m"')
        ttk.Label(f, text=help_, foreground="gray", justify="left").grid(row=7, column=0, columnspan=2, sticky="w", pady=6)

        tf = ttk.LabelFrame(f, text="Testar com uma mensagem", padding=6)
        tf.grid(row=8, column=0, columnspan=2, sticky="ew")
        tf.columnconfigure(0, weight=1)
        self.sample = tk.Text(tf, height=3)
        self.sample.insert("1.0", "🚨 Placa-mãe MSI A520M-A Pro AM4 DDR4 por R$ 399,90 https://...")
        self.sample.grid(row=0, column=0, sticky="ew")
        ttk.Button(tf, text="Testar", command=self._test).grid(row=0, column=1, padx=6)
        self.test_out = ttk.Label(tf, text="")
        self.test_out.grid(row=1, column=0, columnspan=2, sticky="w")

        bf = ttk.Frame(f)
        bf.grid(row=9, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(bf, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(bf, text="Salvar", command=self._save).pack(side="right", padx=6)

        self.grab_set()
        self.name.focus_set()

    def _lines(self, w: tk.Text) -> list[str]:
        return [l.strip() for l in w.get("1.0", "end").splitlines() if l.strip()]

    def _apply_category(self, _=None):
        c = CATEGORIES.get(self.cat.get())
        if not c:
            return
        self.kw.delete("1.0", "end")
        self.kw.insert("1.0", "\n".join(c["keywords"]))
        self.ex.delete("1.0", "end")
        self.ex.insert("1.0", "\n".join(c["exclude"]))
        if not self.name.get().strip():
            self.name.insert(0, self.cat.get())

    def _build(self) -> Rule:
        cat = self.cat.get()
        r = Rule(
            name=self.name.get().strip() or "Sem nome",
            keywords=self._lines(self.kw), exclude=self._lines(self.ex),
            min_price=_parse_price(self.minp.get()), max_price=_parse_price(self.maxp.get()),
            notify_without_price=self.nowprice.get(), enabled=self.enabled.get(),
            category="" if cat == "(personalizado)" else cat,
        )
        if self._orig:
            r.id = self._orig.id
        return r

    def _test(self):
        try:
            r = self._build()
            r.enabled = True
        except Exception as e:
            self.test_out.config(text=f"Erro: {e}", foreground="red")
            return
        txt = self.sample.get("1.0", "end")
        hit = Matcher([r]).match(txt)
        p = _fmt_price(extract_price(txt))
        if hit:
            self.test_out.config(text=f"✔ AVISARIA  (preço detectado: {p})", foreground="green")
        else:
            self.test_out.config(text=f"✘ não avisaria  (preço detectado: {p})", foreground="red")

    def _save(self):
        try:
            r = self._build()
        except ValueError:
            messagebox.showerror("Preço inválido", "Use números, ex: 450 ou 1.299,90", parent=self)
            return
        except Exception as e:
            messagebox.showerror("Erro", str(e), parent=self)
            return
        if not r.keywords:
            messagebox.showerror("Faltou", "Informe pelo menos uma palavra-chave.", parent=self)
            return
        self.result = r
        self.destroy()


# ====================================================================== app
class App:
    def __init__(self, root: tk.Tk, start_minimized: bool = False):
        self.root = root
        self.cfg = Config.load()
        self.monitor = None
        self.events: queue.Queue = queue.Queue()
        self.history: list[dict] = []
        self.popups = PopupManager(root)
        self.tray = None
        self._tray_hint_shown = False

        root.title(f"Promo Monitor {__version__}")
        root.geometry(f"1000x{min(780, root.winfo_screenheight() - 90)}")
        root.minsize(800, 520)
        self._set_icon()

        top = ttk.Frame(root, padding=(10, 8))
        top.pack(fill="x")
        self.status = ttk.Label(top, text="● Desconectado", foreground="gray", font=("Segoe UI", 10, "bold"))
        self.status.pack(side="left")
        self.last_delay = ttk.Label(top, text="", foreground="gray")
        self.last_delay.pack(side="left", padx=12)
        self.btn_connect = ttk.Button(top, text="Conectar", command=self.connect)
        self.btn_connect.pack(side="right")
        ttk.Button(top, text="Testar aviso", command=self.test_notification).pack(side="right", padx=6)

        self.nb = nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        nb.add(self._tab_rules(nb), text="  Alertas  ")
        nb.add(self._tab_history(nb), text="  Encontrados  ")
        nb.add(self._tab_chats(nb), text="  Grupos  ")
        nb.add(self._tab_settings(nb), text="  Configurações  ")

        self.refresh_rules()
        self._start_tray()
        root.after(15, self._pump)
        root.protocol("WM_DELETE_WINDOW", self._on_close_button)
        if start_minimized:
            root.iconify() if not (winutil.IS_WIN and self.tray) else root.withdraw()
        if self.cfg.api_id and self.cfg.api_hash:
            root.after(300, self.connect)
        else:
            nb.select(3)

    # ------------------------------------------------------------ ícone/bandeja
    def _set_icon(self):
        self._icon_img = None
        try:
            from PIL import ImageTk
            from .icon import make_icon
            self._icon_pil = make_icon(64)
            self._icon_img = ImageTk.PhotoImage(self._icon_pil)
            self.root.iconphoto(True, self._icon_img)
        except Exception as e:
            log.info("Sem ícone personalizado: %s", e)

    def _start_tray(self):
        try:
            from .icon import make_icon
            from .tray import start_tray
            self.tray = start_tray(make_icon(64),
                                   on_show=lambda: self.events.put(("tray", {"action": "show"})),
                                   on_quit=lambda: self.events.put(("tray", {"action": "quit"})))
        except Exception as e:
            log.info("Bandeja indisponível: %s", e)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _on_close_button(self):
        if self.cfg.close_to_tray and not winutil.IS_WIN:
            # no Linux nem todo ambiente mostra ícone na bandeja: minimiza para a barra de tarefas
            self.root.iconify()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.popups.show("Promo Monitor continua rodando",
                                 "A janela foi minimizada e segue monitorando. "
                                 "Para fechar de vez, desmarque a opção em Configurações → Aplicativo.",
                                 seconds=8, sound=False)
        elif self.cfg.close_to_tray and self.tray:
            self.root.withdraw()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.popups.show("Promo Monitor continua rodando",
                                 "Ele segue monitorando na bandeja (perto do relógio). "
                                 "Para fechar de vez: clique com o botão direito no ícone → Sair.",
                                 seconds=8, sound=False)
        else:
            self.quit()

    def quit(self):
        if self.monitor:
            self.monitor.stop()
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.after(300, self.root.destroy)

    # ------------------------------------------------------------ abas
    def _tab_rules(self, nb):
        f = ttk.Frame(nb, padding=8)
        cols = ("on", "name", "kw", "price")
        tv = ttk.Treeview(f, columns=cols, show="headings", selectmode="browse")
        for c, t, w in (("on", "Ativo", 50), ("name", "Alerta", 180), ("kw", "Palavras-chave", 480), ("price", "Preço", 150)):
            tv.heading(c, text=t)
            tv.column(c, width=w, stretch=(c == "kw"), anchor="center" if c == "on" else "w")
        bf = ttk.Frame(f, padding=(8, 0))
        bf.pack(side="right", fill="y")          # botões primeiro: a lista não os espreme
        tv.pack(side="left", fill="both", expand=True)
        tv.bind("<Double-1>", lambda e: self.edit_rule())
        self.tv_rules = tv
        for txt, cmd in (("+ Novo alerta", self.add_rule), ("Editar", self.edit_rule),
                         ("Ativar/Desativar", self.toggle_rule), ("Excluir", self.del_rule)):
            ttk.Button(bf, text=txt, command=cmd, width=17).pack(pady=3)
        return f

    def _tab_history(self, nb):
        f = ttk.Frame(nb, padding=8)
        cols = ("time", "rule", "price", "chat", "delay", "text")
        tv = ttk.Treeview(f, columns=cols, show="headings")
        for c, t, w in (("time", "Hora", 70), ("rule", "Alerta", 170), ("price", "Preço", 100),
                        ("chat", "Grupo", 160), ("delay", "Atraso", 70), ("text", "Mensagem", 400)):
            tv.heading(c, text=t)
            tv.column(c, width=w, stretch=(c == "text"))
        sb = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        bf = ttk.Frame(f, padding=(8, 0))
        bf.pack(side="right", fill="y")
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        tv.bind("<Double-1>", lambda e: self._open_history())
        tv.tag_configure("repeat", foreground="#999999")
        self.tv_hist = tv
        ttk.Button(bf, text="Abrir link da loja", width=20, command=lambda: self._open_history("product")).pack(pady=3)
        ttk.Button(bf, text="Abrir no Telegram", width=20, command=lambda: self._open_history("tg")).pack(pady=3)
        ttk.Button(bf, text="Limpar", width=20, command=self._clear_history).pack(pady=3)
        ttk.Label(bf, text="Fica só na memória;\nsome ao fechar o app.", foreground="gray",
                  justify="center").pack(pady=10)
        return f

    def _tab_chats(self, nb):
        f = ttk.Frame(nb, padding=8)
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Button(top, text="Carregar meus grupos/canais", command=self.load_chats).pack(side="left")
        ttk.Button(top, text="Salvar seleção", command=self.save_chats).pack(side="left", padx=6)
        self.chats_info = ttk.Label(top, text="")
        self.chats_info.pack(side="left", padx=10)
        ttk.Label(f, text="Clique duas vezes para marcar/desmarcar. Nenhum marcado = monitora TODOS os grupos e canais.",
                  foreground="gray").pack(anchor="w", pady=4)
        tv = ttk.Treeview(f, columns=("sel", "kind", "title"), show="headings")
        for c, t, w in (("sel", "Monitorar", 80), ("kind", "Tipo", 70), ("title", "Nome", 600)):
            tv.heading(c, text=t)
            tv.column(c, width=w, stretch=(c == "title"), anchor="center" if c != "title" else "w")
        tv.pack(fill="both", expand=True)
        tv.bind("<Double-1>", self._toggle_chat)
        self.tv_chats = tv
        self._update_chats_info()
        return f

    def _scrollable(self, nb):
        """Frame com barra de rolagem (a aba de configurações não cabe em telas pequenas)."""
        wrap = ttk.Frame(nb)
        bg = ttk.Style().lookup("TFrame", "background") or None
        canvas = tk.Canvas(wrap, highlightthickness=0, bd=0, background=bg)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas, padding=(12, 8))
        win = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        def wheel(e):
            if inner.winfo_height() > canvas.winfo_height():
                step = -1 if (getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0) else 1
                canvas.yview_scroll(step, "units")
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            wrap.bind_all(seq, lambda e: wheel(e) if self.nb.index("current") == 3 else None, add="+")
        return wrap, inner

    def _tab_settings(self, nb):
        wrap, outer = self._scrollable(nb)
        outer.columnconfigure(0, weight=1)

        # --- Telegram
        tg = ttk.LabelFrame(outer, text="Conta do Telegram", padding=10)
        tg.grid(row=0, column=0, sticky="ew")
        tg.columnconfigure(1, weight=1)
        ttk.Label(tg, text="Cada pessoa usa as PRÓPRIAS chaves: entre em my.telegram.org → API development tools,\n"
                           "crie um app (nome e descrição quaisquer) e copie o api_id e o api_hash.",
                  justify="left").grid(row=0, column=0, columnspan=3, sticky="w")
        link = ttk.Label(tg, text="Abrir my.telegram.org", foreground="#2a7ae2", cursor="hand2")
        link.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 6))
        link.bind("<Button-1>", lambda e: webbrowser.open("https://my.telegram.org/apps"))
        ttk.Label(tg, text="api_id:").grid(row=2, column=0, sticky="w", pady=3)
        self.e_id = ttk.Entry(tg, width=20)
        self.e_id.insert(0, str(self.cfg.api_id or ""))
        self.e_id.grid(row=2, column=1, sticky="w")
        ttk.Label(tg, text="api_hash:").grid(row=3, column=0, sticky="w", pady=3)
        self.e_hash = ttk.Entry(tg, width=45, show="•")
        self.e_hash.insert(0, self.cfg.api_hash)
        self.e_hash.grid(row=3, column=1, sticky="w")
        bt = ttk.Frame(tg)
        bt.grid(row=4, column=1, sticky="w", pady=(6, 0))
        ttk.Button(bt, text="Salvar e Conectar", command=self.save_settings).pack(side="left")
        ttk.Button(bt, text="Sair da conta neste PC", command=self.logout).pack(side="left", padx=6)

        # --- avisos
        nt = ttk.LabelFrame(outer, text="Avisos", padding=10)
        nt.grid(row=1, column=0, sticky="ew", pady=6)
        self.v_popup = tk.BooleanVar(value=self.cfg.popup_enabled)
        ttk.Checkbutton(nt, text="Mostrar aviso na tela (canto inferior direito, por cima de tudo)",
                        variable=self.v_popup).grid(row=0, column=0, columnspan=3, sticky="w")
        self.v_sound = tk.BooleanVar(value=self.cfg.sound)
        ttk.Checkbutton(nt, text="Tocar som", variable=self.v_sound).grid(row=1, column=0, columnspan=3, sticky="w")
        ttk.Label(nt, text="Fechar o aviso após (s, 0 = só ao clicar):").grid(row=2, column=0, sticky="w")
        self.v_secs = tk.IntVar(value=self.cfg.popup_seconds)
        ttk.Spinbox(nt, from_=0, to=600, width=6, textvariable=self.v_secs).grid(row=2, column=1, sticky="w", padx=6)
        self.v_product = tk.BooleanVar(value=self.cfg.open_product_link)
        ttk.Checkbutton(nt, text="Clicar no aviso abre o link da loja (senão abre a mensagem no Telegram)",
                        variable=self.v_product).grid(row=3, column=0, columnspan=3, sticky="w")
        ttk.Label(nt, text="Celular (ntfy):").grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.e_ntfy = ttk.Entry(nt, width=30)
        self.e_ntfy.insert(0, self.cfg.ntfy_topic)
        self.e_ntfy.grid(row=4, column=1, sticky="w", pady=(8, 0), padx=6)
        ttk.Button(nt, text="Gerar tópico aleatório", command=self._gen_topic).grid(row=4, column=2, sticky="w", pady=(8, 0))
        ttk.Label(nt, text="Opcional: assine o mesmo tópico no app ntfy do celular. Use um nome aleatório (botão).",
                  foreground="gray", justify="left").grid(row=5, column=0, columnspan=3, sticky="w")

        # --- repetidas e velocidade
        dd = ttk.LabelFrame(outer, text="Promoções repetidas e velocidade", padding=10)
        dd.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        rowf = ttk.Frame(dd)
        rowf.grid(row=0, column=0, sticky="w")
        self.v_dedupe = tk.BooleanVar(value=self.cfg.dedupe_enabled)
        ttk.Checkbutton(rowf, text="Não repetir a mesma promoção (mesmo produto e preço, em qualquer grupo) por",
                        variable=self.v_dedupe).pack(side="left")
        self.v_dedupe_min = tk.IntVar(value=self.cfg.dedupe_minutes)
        ttk.Spinbox(rowf, from_=1, to=1440, width=5, textvariable=self.v_dedupe_min).pack(side="left", padx=4)
        ttk.Label(rowf, text="min").pack(side="left")
        ttk.Label(dd, text="Se o preço baixar, você é avisado de novo. As repetidas aparecem em Encontrados marcadas como (repetida).",
                  foreground="gray").grid(row=1, column=0, sticky="w")
        self.v_online = tk.BooleanVar(value=self.cfg.keep_online)
        ttk.Checkbutton(dd, text="Modo baixa latência: manter a conta online (seus contatos verão você \"online\")",
                        variable=self.v_online).grid(row=2, column=0, sticky="w", pady=(4, 0))

        # --- app
        ap = ttk.LabelFrame(outer, text="Aplicativo", padding=10)
        ap.grid(row=3, column=0, sticky="ew")
        self.v_tray = tk.BooleanVar(value=self.cfg.close_to_tray)
        ttk.Checkbutton(ap, text="Ao fechar a janela, continuar rodando " + ("na bandeja" if winutil.IS_WIN else "(minimizado)"),
                        variable=self.v_tray).grid(row=0, column=0, sticky="w")
        self.v_autostart = tk.BooleanVar(value=winutil.get_autostart())
        sysname = "Windows" if winutil.IS_WIN else "sistema"
        cb = ttk.Checkbutton(ap, text=f"Iniciar junto com o {sysname} (minimizado)", variable=self.v_autostart)
        cb.grid(row=1, column=0, sticky="w")
        if not winutil.autostart_supported():
            cb.state(["disabled"])
            cb.config(text=f"Iniciar junto com o {sysname} (disponível na versão baixada do GitHub)")
        ttk.Button(ap, text="Salvar configurações", command=self.save_settings).grid(row=2, column=0, sticky="w", pady=(6, 0))

        how = "criptografadas com a conta do Windows" if winutil.IS_WIN else "no chaveiro do sistema"
        ttk.Label(outer, text=f"Privacidade: suas chaves e a sessão do Telegram ficam só neste computador, {how}. "
                              f"Nada é enviado a terceiros\n(exceto o aviso ao ntfy, se você ativar). Pasta de dados: {data_dir()}",
                  foreground="gray", justify="left").grid(row=4, column=0, sticky="w", pady=(6, 0))
        return wrap

    def _popup_secs(self) -> int:
        try:
            return max(0, int(self.v_secs.get()))
        except (tk.TclError, ValueError):
            return self.cfg.popup_seconds

    def _gen_topic(self):
        self.e_ntfy.delete(0, "end")
        self.e_ntfy.insert(0, random_topic())

    # ------------------------------------------------------------ regras
    def refresh_rules(self):
        self.tv_rules.delete(*self.tv_rules.get_children())
        for r in self.cfg.rules:
            pr = []
            if r.min_price is not None:
                pr.append(f"≥ {_fmt_price(r.min_price)}")
            if r.max_price is not None:
                pr.append(f"≤ {_fmt_price(r.max_price)}")
            self.tv_rules.insert("", "end", iid=r.id, values=(
                "✔" if r.enabled else "—", r.name, "  |  ".join(r.keywords), " ".join(pr) or "qualquer"))

    def _selected_rule(self) -> Rule | None:
        sel = self.tv_rules.selection()
        return next((r for r in self.cfg.rules if sel and r.id == sel[0]), None)

    def _rules_changed(self):
        self.cfg.save()
        self.refresh_rules()
        if self.monitor:
            self.monitor.reload(self.cfg)

    def add_rule(self):
        d = RuleDialog(self.root, None)
        self.root.wait_window(d)
        if d.result:
            self.cfg.rules.append(d.result)
            self._rules_changed()

    def edit_rule(self):
        r = self._selected_rule()
        if not r:
            return
        d = RuleDialog(self.root, r)
        self.root.wait_window(d)
        if d.result:
            self.cfg.rules[self.cfg.rules.index(r)] = d.result
            self._rules_changed()

    def toggle_rule(self):
        r = self._selected_rule()
        if r:
            r.enabled = not r.enabled
            self._rules_changed()

    def del_rule(self):
        r = self._selected_rule()
        if r and messagebox.askyesno("Excluir", f"Excluir o alerta '{r.name}'?"):
            self.cfg.rules.remove(r)
            self._rules_changed()

    # ------------------------------------------------------------ grupos
    def _update_chats_info(self):
        n = len(self.cfg.chats)
        self.chats_info.config(text=f"Monitorando: {'TODOS os grupos/canais' if n == 0 else f'{n} selecionado(s)'}")

    def load_chats(self):
        if not self.monitor or not self.monitor.connected:
            messagebox.showinfo("Conecte primeiro", "Conecte ao Telegram antes de carregar os grupos.")
            return

        def work():
            try:
                chats = self.monitor.call(self.monitor.list_chats(), timeout=120)
                self.events.put(("chats", {"chats": chats}))
            except Exception as e:
                self.events.put(("status", {"text": f"Erro ao listar grupos: {e}", "ok": None}))
        threading.Thread(target=work, daemon=True).start()
        self.chats_info.config(text="Carregando…")

    def _fill_chats(self, chats):
        self.tv_chats.delete(*self.tv_chats.get_children())
        sel = set(self.cfg.chats)
        for c in chats:
            self.tv_chats.insert("", "end", iid=str(c["id"]),
                                 values=("✔" if c["id"] in sel else "", c["kind"], c["title"]))
        self._update_chats_info()

    def _toggle_chat(self, event):
        iid = self.tv_chats.identify_row(event.y)
        if iid:
            vals = list(self.tv_chats.item(iid, "values"))
            vals[0] = "" if vals[0] else "✔"
            self.tv_chats.item(iid, values=vals)

    def save_chats(self):
        ids = self.tv_chats.get_children()
        if not ids:
            return
        self.cfg.chats = [int(i) for i in ids if self.tv_chats.item(i, "values")[0]]
        self.cfg.save()
        if self.monitor:
            self.monitor.reload(self.cfg)
        self._update_chats_info()

    # ------------------------------------------------------------ encontrados
    def _add_history(self, d):
        self.history.insert(0, d)
        del self.history[500:]
        short = " ".join(d["text"].split())[:200]
        rule = ("(repetida) " if d.get("repeat") else "") + d["rule"]
        self.tv_hist.insert("", 0, iid=str(id(d)), values=(
            d["time"], rule, _fmt_price(d["price"]), d["chat"], f'{d["delay"]:.1f}s', short),
            tags=("repeat",) if d.get("repeat") else ())
        kids = self.tv_hist.get_children()
        if len(kids) > 500:
            self.tv_hist.delete(*kids[500:])

    def _open_history(self, kind=None):
        sel = self.tv_hist.selection()
        if not sel:
            return
        d = next((h for h in self.history if str(id(h)) == sel[0]), None)
        if not d:
            return
        url = (d["tg_link"] or d["product_link"]) if kind == "tg" else (d["product_link"] or d["tg_link"])
        if url:
            webbrowser.open(url)

    def _clear_history(self):
        self.history.clear()
        self.tv_hist.delete(*self.tv_hist.get_children())

    # ------------------------------------------------------------ conexão
    def save_settings(self):
        id_txt = self.e_id.get().strip()
        try:
            new_id = int(id_txt) if id_txt else 0
        except ValueError:
            messagebox.showerror("api_id", "O api_id é um número.")
            return
        new_hash = self.e_hash.get().strip()
        creds_changed = (new_id, new_hash) != (self.cfg.api_id, self.cfg.api_hash)
        self.cfg.api_id, self.cfg.api_hash = new_id, new_hash
        self.cfg.ntfy_topic = self.e_ntfy.get().strip()
        self.cfg.popup_enabled = self.v_popup.get()
        self.cfg.sound = self.v_sound.get()
        self.cfg.popup_seconds = self._popup_secs()
        self.cfg.open_product_link = self.v_product.get()
        self.cfg.close_to_tray = self.v_tray.get()
        self.cfg.dedupe_enabled = self.v_dedupe.get()
        try:
            self.cfg.dedupe_minutes = max(1, int(self.v_dedupe_min.get()))
        except (tk.TclError, ValueError):
            pass
        self.cfg.keep_online = self.v_online.get()
        self.cfg.save()
        try:
            winutil.set_autostart(self.v_autostart.get())
        except OSError as e:
            log.warning("autostart: %s", e)

        if self.monitor and self.monitor.is_alive():
            self.monitor.reload(self.cfg)
            if creds_changed:
                self._reconnect()
        else:
            self.connect()

    def _reconnect(self):
        self.monitor.stop()

        def wait():
            if self.monitor and self.monitor.is_alive():
                self.root.after(200, wait)
            else:
                self.connect()
        self.root.after(200, wait)

    def connect(self):
        if self.monitor and self.monitor.is_alive():
            return
        if not (self.cfg.api_id and self.cfg.api_hash):
            self.nb.select(3)
            messagebox.showinfo("Configuração", "Preencha api_id e api_hash na aba Configurações.")
            return
        from .monitor import Monitor  # import tardio: GUI abre mesmo sem telethon
        self.monitor = Monitor(self.cfg, emit=lambda k, d: self.events.put((k, d)), ask=self._ask)
        self.monitor.start()
        self.btn_connect.state(["disabled"])

    def logout(self):
        if not messagebox.askyesno("Sair da conta",
                                   "Desconectar sua conta do Telegram deste PC e apagar a sessão salva?\n"
                                   "Seus alertas continuam salvos."):
            return
        mon = self.monitor

        def work():
            try:
                if mon and mon.connected:
                    mon.call(mon.logout(), timeout=30)
            except Exception as e:
                log.warning("logout: %s", type(e).__name__)
            config.delete_session()
            self.events.put(("status", {"text": "Conta desconectada deste PC", "ok": False}))
        threading.Thread(target=work, daemon=True).start()

    def _ask(self, prompt: str, secret: bool) -> str:
        """Chamado pela thread do Telegram; abre a pergunta na thread da GUI."""
        fut: concurrent.futures.Future = concurrent.futures.Future()

        def do():
            self.show_window()
            v = simpledialog.askstring("Login no Telegram", prompt, parent=self.root,
                                       show="•" if secret else None)
            fut.set_result(v or "")
        self.events.put(("call", {"fn": do}))
        return fut.result()

    def test_notification(self):
        self.popups.show("🔔 Teste — R$ 399,90",
                         "Placa-mãe MSI A520M-A Pro AM4 Matx DDR4",
                         footer="📢 Grupo de exemplo · agora",
                         url="https://telegram.org", seconds=self._popup_secs(),
                         sound=self.v_sound.get())
        topic = self.e_ntfy.get().strip()
        if topic:
            import asyncio
            from .notifier import notify_phone
            threading.Thread(target=lambda: asyncio.run(
                notify_phone(topic, "🔔 Teste Promo Monitor", "Se você recebeu isto, o celular está ok.", None)),
                daemon=True).start()

    # ------------------------------------------------------------ eventos
    def _pump(self):
        try:
            while True:
                kind, d = self.events.get_nowait()
                if kind == "match":
                    if d.get("repeat"):
                        pass                                  # só registra no histórico
                    elif self.cfg.popup_enabled:
                        self.popups.show(d["title"], d["first_line"],
                                         footer=f"📢 {d['chat']} · {d['time']}",
                                         url=d["click"], tg_url=d["tg_link"],
                                         seconds=self.cfg.popup_seconds, sound=self.cfg.sound)
                    elif self.cfg.sound:
                        winutil.play_sound(self.root)
                    self._add_history(d)
                    if not d.get("repeat"):
                        self.last_delay.config(text=f"último aviso: {d['delay']:.1f}s após a postagem")
                elif kind == "status":
                    color = {True: "#1a9b3c", False: "#c0392b", None: "#b9770e"}[d["ok"]]
                    self.status.config(text=f"● {d['text']}", foreground=color)
                    if d["ok"] is True:
                        self.btn_connect.state(["disabled"])
                    elif d["ok"] is False:
                        self.btn_connect.state(["!disabled"])
                elif kind == "chats":
                    self._fill_chats(d["chats"])
                elif kind == "call":
                    d["fn"]()
                elif kind == "tray":
                    self.show_window() if d["action"] == "show" else self.quit()
        except queue.Empty:
            pass
        except Exception:
            log.exception("erro na interface")
        self.root.after(15, self._pump)


def _setup_logging():
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    fh = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)
    if sys.stderr is not None:                 # no .exe (sem console) stderr é None
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        root.addHandler(sh)
    logging.getLogger("telethon").setLevel(logging.WARNING)


def main():
    _setup_logging()
    winutil.enable_dpi_awareness()
    if winutil.already_running():
        r = tk.Tk()
        r.withdraw()
        messagebox.showinfo("Promo Monitor", "O Promo Monitor já está aberto (veja o ícone perto do relógio).")
        return
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    app = App(root, start_minimized="--minimized" in sys.argv)
    try:
        root.mainloop()
    finally:
        if app.tray:
            try:
                app.tray.stop()
            except Exception:
                pass
        os._exit(0)          # garante que nenhuma thread (Telegram/bandeja) segure o processo


if __name__ == "__main__":
    main()
