from promo_monitor.categories import CATEGORIES
from promo_monitor.matcher import Deduplicator, Matcher, Rule, extract_price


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


def test_dedup():
    d = Deduplicator()
    assert not d.seen("a", "Promo X https://a.com/1")
    assert d.seen("a", "promo x https://a.com/2")   # mesmo texto, link de afiliado diferente
    assert not d.seen("b", "Promo X")
