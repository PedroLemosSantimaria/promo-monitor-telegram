"""Lógica de detecção: normalização de texto, extração de preço e regras.

Não depende do Telegram nem da interface, para poder ser testada isoladamente.
"""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
import uuid
from dataclasses import dataclass, field, asdict


# ---------------------------------------------------------------- texto
def normalize(text: str) -> str:
    """minúsculas, sem acentos, hífens/barras viram espaço."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = re.sub(r"[-_/|]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


URL_RE = re.compile(r"https?://\S+")


def first_url(text: str) -> str | None:
    m = URL_RE.search(text or "")
    return m.group(0).rstrip(").,]") if m else None


# ---------------------------------------------------------------- preço
# R$ 1.234,56 | R$1234 | R$ 599,90 | R$ 59.90
_PRICE_RE = re.compile(
    r"r\$\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:[,.](\d{1,2}))?(?!\d)", re.I
)
# preços que NÃO são o preço do produto (valor do cupom, pedido mínimo...)
_PRICE_BEFORE_IGNORE = re.compile(
    r"(acima de|a partir de|minimo|min\.?|compras? de|pedidos? de|ate|desconto de|economize)\s*$"
)
_PRICE_AFTER_IGNORE = re.compile(r"^\s*(off|de desconto|de cashback)")


def extract_prices(text: str) -> list[float]:
    t = normalize(text)
    prices: list[float] = []
    for m in _PRICE_RE.finditer(t):
        before = t[max(0, m.start() - 20): m.start()]
        after = t[m.end(): m.end() + 15]
        if _PRICE_BEFORE_IGNORE.search(before) or _PRICE_AFTER_IGNORE.search(after):
            continue
        inteiro = m.group(1).replace(".", "")
        cents = m.group(2) or "0"
        if len(cents) == 1:
            cents += "0"
        try:
            prices.append(float(f"{inteiro}.{cents}"))
        except ValueError:
            pass
    return prices


def extract_price(text: str) -> float | None:
    """Menor preço encontrado ("De R$ 899 por R$ 599" -> 599)."""
    prices = [p for p in extract_prices(text) if p > 0]
    return min(prices) if prices else None


# ---------------------------------------------------------------- termos
def _compile_alternative(alt: str) -> list[re.Pattern]:
    """Uma linha de palavras-chave -> lista de padrões que TODOS devem casar.

    - palavras separadas por espaço: todas precisam aparecer (qualquer ordem)
    - "entre aspas": frase exata
    - re:<regex>: expressão regular sobre o texto normalizado
    O casamento é por início de palavra: 'b550' casa com 'b550m'.
    """
    alt = alt.strip()
    if not alt:
        return []
    if alt.lower().startswith("re:"):
        return [re.compile(alt[3:].strip(), re.I)]
    pats = []
    for phrase, word in re.findall(r'"([^"]+)"|(\S+)', alt):
        t = normalize(phrase or word)
        if t:
            pats.append(re.compile(r"(?<![a-z0-9])" + re.escape(t)))
    return pats


def _compile_list(lines: list[str]) -> list[list[re.Pattern]]:
    return [p for p in (_compile_alternative(l) for l in lines) if p]


def _any_alternative(alts: list[list[re.Pattern]], text: str) -> bool:
    return any(all(p.search(text) for p in alt) for alt in alts)


# ---------------------------------------------------------------- regras
@dataclass
class Rule:
    name: str
    keywords: list[str]                 # cada linha é uma alternativa (OU)
    exclude: list[str] = field(default_factory=list)
    max_price: float | None = None
    min_price: float | None = None
    notify_without_price: bool = True   # se tem filtro de preço e a msg não tem preço
    enabled: bool = True
    category: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Rule":
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known)


class _Compiled:
    def __init__(self, rule: Rule):
        self.rule = rule
        self.include = _compile_list(rule.keywords)
        self.exclude = _compile_list(rule.exclude)


class Matcher:
    def __init__(self, rules: list[Rule]):
        self._rules = [_Compiled(r) for r in rules if r.enabled]

    def match(self, text: str) -> list[tuple[Rule, float | None]]:
        if not text:
            return []
        norm = normalize(text)
        price: float | None = None
        price_done = False
        out = []
        for c in self._rules:
            if not c.include or not _any_alternative(c.include, norm):
                continue
            if c.exclude and _any_alternative(c.exclude, norm):
                continue
            if not price_done:
                price, price_done = extract_price(text), True
            r = c.rule
            if r.max_price is not None or r.min_price is not None:
                if price is None:
                    if not r.notify_without_price:
                        continue
                else:
                    if r.max_price is not None and price > r.max_price:
                        continue
                    if r.min_price is not None and price < r.min_price:
                        continue
            out.append((r, price))
        return out


class Deduplicator:
    """Evita notificar a mesma promo repostada em vários grupos / editada."""

    def __init__(self, window_s: float = 900):
        self.window = window_s
        self._seen: dict[str, float] = {}

    def seen(self, rule_id: str, text: str) -> bool:
        now = time.monotonic()
        if len(self._seen) > 2000:
            self._seen = {k: t for k, t in self._seen.items() if now - t < self.window}
        body = normalize(URL_RE.sub("", text))[:300]
        key = rule_id + hashlib.md5(body.encode()).hexdigest()
        last = self._seen.get(key)
        self._seen[key] = now
        return last is not None and now - last < self.window
