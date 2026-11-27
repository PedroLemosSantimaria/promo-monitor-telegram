"""Categorias prontas. Cada linha é uma alternativa (basta UMA casar).

Dentro de uma linha todas as palavras precisam aparecer; "aspas" = frase exata;
re: = expressão regular. Você pode editar tudo isso na tela de regras.
"""

CATEGORIES: dict[str, dict[str, list[str]]] = {
    "Placa-mãe": {
        "keywords": [
            '"placa mae"', "motherboard", "mobo",
            r"re:\b(a320|a520|a620|b450|b550|b650|b840|b850|x570|x670|x870|h610|h810|b660|b760|b860|z690|z790|z890)m?\b",
        ],
        "exclude": [],
    },
    "Headset / Fone": {
        "keywords": ["headset", "headphone", '"fone de ouvido"', '"fone gamer"', "earbuds", '"fone bluetooth"'],
        "exclude": ["suporte"],
    },
    "Placa de vídeo": {
        "keywords": ['"placa de video"', "gpu", r"re:\b(rtx|gtx|rx|arc)\s?\d{3,4}", "geforce", "radeon"],
        "exclude": ["notebook", "suporte"],
    },
    "Processador": {
        "keywords": ["processador", r"re:\bryzen\s?[3579]\b", r"re:\bcore\s?(i[3579]|ultra)", "intel core"],
        "exclude": ["notebook"],
    },
    "Memória RAM": {
        "keywords": ['"memoria ram"', r"re:\bddr[45]\b"],
        "exclude": ["notebook", '"placa mae"'],
    },
    "SSD / Armazenamento": {
        "keywords": ["ssd", "nvme", '"m.2"', "hd externo", '"hd interno"'],
        "exclude": ["notebook", "gabinete"],
    },
    "Monitor": {"keywords": ["monitor"], "exclude": ["suporte", '"monitor de"']},
    "Teclado": {"keywords": ["teclado"], "exclude": ['"kit teclado e mouse"']},
    "Mouse": {"keywords": ["mouse"], "exclude": ["mousepad", '"mouse pad"']},
    "Fonte (PSU)": {
        "keywords": ['"fonte de alimentacao"', r"re:\bfonte\b.*\b\d{3,4}\s?w\b", "psu"],
        "exclude": [],
    },
    "Gabinete": {"keywords": ["gabinete"], "exclude": []},
    "Notebook": {"keywords": ["notebook", "laptop"], "exclude": ["suporte", "mochila", "capa"]},
    "Cupom Shopee": {"keywords": ["cupom shopee", "shopee cupom", "shopee codigo"], "exclude": []},
    "Cupom Mercado Livre": {"keywords": ['cupom "mercado livre"', "cupom meli"], "exclude": []},
    "Cupom Amazon": {"keywords": ["cupom amazon"], "exclude": []},
    "Qualquer cupom": {"keywords": ["cupom", "cupons"], "exclude": []},
}
