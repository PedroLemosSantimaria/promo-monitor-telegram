"""Lógica de detecção: normalização de texto, extração de preço e regras.

Não depende do Telegram nem da interface, para poder ser testada isoladamente.
"""
from __future__ import annotations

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


# ---------------------------------------------------------------- promoções repetidas
# palavras que não ajudam a identificar o produto
_STOPWORDS = frozenset("""
de da do das dos e o a os as em no na nos nas por para pra com sem um uma ao aos ou se
r rs off promo promocao promocoes oferta ofertas cupom cupons desconto descontos link links aqui
compre comprar frete gratis gratuito loja lojas vendido vendida entregue entrega via apenas so
hoje agora corre corra rapido esgota esgotando ate menor preco precos historico valor pix vista
parcelado parcelas juros novo nova top imperdivel baixou caiu saiu volta voltou mais confira
de por segue veja abaixo acima clique clica pelo pela app site ja
""".split())
# especificações comuns que aparecem em muitos produtos diferentes (não identificam o modelo)
_SPEC_RE = re.compile(
    r"^(\d+(gb|tb|mb|hz|mhz|ghz|w|mm|cm|pol|v|mah|k|p|fps|ms|rpm|x)"
    r"|ddr\d|gddr\d\w*|am\d|lga\d+|usb\d*|pcie\d*|gen\d|wifi\d*|bt\d*|m2|nvme\d*)$"
)
_PRICE_STRIP_RE = re.compile(r"r\$\s*[\d.,]+")
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def fingerprint(text: str) -> tuple[frozenset, frozenset]:
    """(palavras relevantes, códigos de modelo) da mensagem, sem links, preços e emojis."""
    t = normalize(URL_RE.sub(" ", text or ""))[:600]
    t = _PRICE_STRIP_RE.sub(" ", t)
    t = re.sub(r"\d+\s?%", " ", t)
    words = {w for w in _TOKEN_RE.findall(t) if len(w) >= 2 and w not in _STOPWORDS}
    models = frozenset(
        w for w in words
        if any(c.isdigit() for c in w) and len(w) >= 3 and not _SPEC_RE.match(w)
    )
    return frozenset(words), models


def _fuzzy_hits(small, big) -> int:
    """quantos itens de `small` aparecem em `big` (aceita prefixo: a520 ~ a520m)."""
    return sum(1 for x in small if any(x.startswith(y) or y.startswith(x) for y in big))


def same_promo(fa, fb, pa: float | None, pb: float | None) -> bool:
    words_a, models_a = fa
    words_b, models_b = fb
    if len(words_a) < 2 or len(words_b) < 2:
        return False
    # preço diferente (> 3%) = é outra oferta (ou baixou o preço): avisa de novo
    if pa is not None and pb is not None and abs(pa - pb) > 0.03 * min(pa, pb):
        return False
    # os dois citam modelos: precisam ser os mesmos (b550m != a520m, 4060 != 4070)
    if models_a and models_b:
        small, big = (models_a, models_b) if len(models_a) <= len(models_b) else (models_b, models_a)
        if _fuzzy_hits(small, big) / len(small) < 0.5:
            return False
    small, big = (words_a, words_b) if len(words_a) <= len(words_b) else (words_b, words_a)
    return len(small & big) / len(small) >= 0.6


class PromoDeduplicator:
    """Reconhece a mesma promoção repostada (no mesmo grupo ou em outros),
    mesmo com texto, emojis e links de afiliado diferentes."""

    def __init__(self, window_minutes: float = 60):
        self.window = window_minutes * 60
        self._items: list[tuple[float, tuple, float | None]] = []

    def set_window(self, minutes: float) -> None:
        self.window = max(1.0, minutes) * 60

    def is_repeat(self, text: str, price: float | None) -> bool:
        now = time.monotonic()
        self._items = [it for it in self._items if now - it[0] < self.window][-3000:]
        fp = fingerprint(text)
        for _, other_fp, other_price in self._items:
            if same_promo(fp, other_fp, price, other_price):
                return True
        self._items.append((now, fp, price))
        return False


class SeenMessages:
    """Mensagens já tratadas (evita avisar de novo quando o grupo EDITA a mensagem)."""

    def __init__(self, maxlen: int = 5000):
        self._seen: dict[tuple[int, int], None] = {}
        self.maxlen = maxlen

    def add(self, chat_id: int, msg_id: int) -> bool:
        """True se é nova."""
        key = (chat_id, msg_id)
        if key in self._seen:
            return False
        self._seen[key] = None
        if len(self._seen) > self.maxlen:
            for k in list(self._seen)[: self.maxlen // 5]:
                del self._seen[k]
        return True
