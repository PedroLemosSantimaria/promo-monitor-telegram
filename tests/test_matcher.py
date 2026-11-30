from promo_monitor.categories import CATEGORIES
from promo_monitor.matcher import (Matcher, PromoDeduplicator, Rule, SeenMessages, extract_price,
                                   fingerprint, same_promo)


def cat_rule(name, **kw):
    c = CATEGORIES[name]
    return Rule(name=name, keywords=c["keywords"], exclude=c["exclude"], **kw)


MSGS = {
    "mobo": "🚨 Placa-mãe Msi A520m-a Pro Am4 Matx Ddr4\n💰 R$ 399,90\nhttps://mercadolivre.com/x",
    "aorus": "Gigabyte Aorus B550m Aorus Elite Rev. 1.3 por R$ 649",
    "gpu": "🔥 Placa de Vídeo Husky Alpha RX 580 AMD 8GB — de R$ 1.199,00 por R$ 899,90",
    "teclado": "⏰ Teclado Mecânico Sem Fio SOLAKAKA R$ 129,90",
    "cupom_ml": "🔥 Novo Cupom Mercado Livre! 20% OFF, Limite R$ 60 OFF em compras acima de R$ 200",
    "cupom_shopee": "NOVO CUPOM SHOPEE (ESGOTA RÁPIDO) 🔴 R$ 15 OFF",
    "headset": "Headset Gamer HyperX Cloud Stinger 2 por R$ 189,99",
}


def names(matcher, text):
    return [r.name for r, _ in matcher.match(text)]


def test_prices():
    assert extract_price(MSGS["mobo"]) == 399.90
    assert extract_price(MSGS["gpu"]) == 899.90
    assert extract_price(MSGS["aorus"]) == 649
    assert extract_price(MSGS["cupom_ml"]) is None      # só valores de cupom/mínimo
    assert extract_price("R$1.234,5") == 1234.50
    assert extract_price("sem preço") is None


def test_categories():
    m = Matcher([cat_rule(n) for n in CATEGORIES if n != "Qualquer cupom"])
    assert names(m, MSGS["mobo"]) == ["Placa-mãe"]
    assert names(m, MSGS["aorus"]) == ["Placa-mãe"]
    assert names(m, MSGS["gpu"]) == ["Placa de vídeo"]
    assert names(m, MSGS["teclado"]) == ["Teclado"]
    assert names(m, MSGS["headset"]) == ["Headset / Fone"]
    assert names(m, MSGS["cupom_shopee"]) == ["Cupom Shopee"]
    assert names(m, MSGS["cupom_ml"]) == ["Cupom Mercado Livre"]


def test_specific_item_and_price():
    m = Matcher([Rule(name="B550 Aorus", keywords=["b550 aorus"], max_price=700)])
    assert names(m, MSGS["aorus"]) == ["B550 Aorus"]
    m = Matcher([Rule(name="B550 Aorus", keywords=["b550 aorus"], max_price=600)])
    assert names(m, MSGS["aorus"]) == []
    m = Matcher([Rule(name="x", keywords=["b550 aorus"], max_price=600, notify_without_price=False)])
    assert names(m, "Aorus B550 promo!") == []
    m = Matcher([Rule(name="x", keywords=["b550 aorus"], max_price=600)])
    assert names(m, "Aorus B550 promo!") == ["x"]


def test_phrase_regex_exclude_disabled():
    assert names(Matcher([Rule(name="p", keywords=['"placa mae"'])]), "PLACA-MÃE top") == ["p"]
    assert names(Matcher([Rule(name="r", keywords=[r"re:rtx\s?40[67]0"])]), "RTX4060 barata") == ["r"]
    assert names(Matcher([Rule(name="e", keywords=["mouse"], exclude=["mousepad"])]), "Mousepad gamer") == []
    assert names(Matcher([Rule(name="d", keywords=["mouse"], enabled=False)]), "mouse") == []


def _same(a, b):
    return same_promo(fingerprint(a), fingerprint(b), extract_price(a), extract_price(b))


SAME = [
    ("🚨 Placa-mãe Msi A520m-a Pro Am4 Matx Ddr4\n💰 R$ 399,90\nhttps://mercadolivre.com/sec/abc",
     "🔥 PLACA MÃE MSI A520M-A PRO, AMD AM4, mATX, DDR4 - por R$399,90 🛒 https://amzn.to/xyz"),
    ("Gigabyte Aorus B550m Aorus Elite Rev. 1.3 por R$ 649 https://a.co/1",
     "⏰ Placa Mãe Gigabyte B550M AORUS ELITE (rev 1.3) — R$ 649,00 frete grátis https://b.co/2"),
    ("Headset Gamer HyperX Cloud Stinger 2 por R$ 189,99",
     "🎧 HyperX Cloud Stinger 2 Headset Gamer\nR$ 189,99 no PIX\nCorre!"),
    ("NOVO CUPOM SHOPEE (ESGOTA RÁPIDO) 🔴 R$ 15 OFF código SHOPEE15",
     "🔴 Cupom Shopee R$15 OFF — código SHOPEE15 corre que esgota"),
]
DIFFERENT = [
    ("Placa-mãe MSI A520M-A Pro AM4 DDR4 R$ 399,90", "Placa-mãe MSI B550M Pro AM4 DDR4 R$ 399,90"),
    ("Placa de Vídeo RTX 4060 Gigabyte Windforce 8GB R$ 1.899", "Placa de Vídeo RTX 4070 Gigabyte Windforce 12GB R$ 1.899"),
    ("Headset HyperX Cloud Stinger 2 R$ 189,99", "Headset HyperX Cloud Stinger 2 R$ 149,99"),   # baixou o preço
    ("SSD Kingston NV2 1TB NVMe R$ 399", "Monitor LG UltraGear 24GN60R 144Hz R$ 799"),
    ("Cupom Shopee R$ 15 OFF código SHOPEE15", "Cupom Shopee R$ 20 OFF código SHOPEE20"),
]


def test_same_promo_detected():
    for a, b in SAME:
        assert _same(a, b), (a, b)


def test_different_promos_not_merged():
    for a, b in DIFFERENT:
        assert not _same(a, b), (a, b)


def test_promo_deduplicator_window():
    d = PromoDeduplicator(window_minutes=60)
    a, b = SAME[0]
    assert not d.is_repeat(a, extract_price(a))
    assert d.is_repeat(b, extract_price(b))
    other = DIFFERENT[0][1]
    assert not d.is_repeat(other, extract_price(other))
    d.set_window(0)            # mínimo 1 min; itens antigos expiram pelo tempo
    assert d.window == 60


def test_seen_messages_ignores_edits():
    s = SeenMessages()
    assert s.add(1, 10)
    assert not s.add(1, 10)
    assert s.add(2, 10)
