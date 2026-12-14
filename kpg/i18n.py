"""Text printed on the page: Chinese, English, French, or Chinese + English."""

LANGUAGES = ("zh", "en", "fr", "bilingual")  # bilingual = English + Chinese

# key, English, Chinese, French, RGB
PALETTE = [
    ("red", "Red", "红", "Rouge", (220, 40, 40)),
    ("green", "Green", "绿", "Vert", (40, 150, 70)),
    ("yellow", "Yellow", "黄", "Jaune", (250, 210, 40)),
    ("orange", "Orange", "橙", "Orange", (245, 140, 40)),
    ("brown", "Brown", "棕", "Marron", (140, 85, 45)),
    ("peach", "Peach", "肤色", "Pêche", (250, 205, 170)),
    ("blue", "Light Blue", "浅蓝", "Bleu clair", (130, 190, 240)),
    ("pink", "Pink", "粉", "Rose", (245, 150, 190)),
    ("purple", "Purple", "紫", "Violet", (150, 100, 200)),
    ("gray", "Gray", "灰", "Gris", (140, 140, 140)),
    ("black", "Black", "黑", "Noir", (35, 35, 35)),
]
COLOR_KEYS = [p[0] for p in PALETTE]
RGB = {p[0]: p[4] for p in PALETTE}

_TEXT = {
    "name": {"zh": "名字", "en": "Name", "fr": "Prénom", "bilingual": "Name 名字"},
    "answer": {"zh": "答案", "en": "Answer key", "fr": "Corrigé", "bilingual": "Answer key 答案"},
}


def text(key, lang):
    return _TEXT[key][lang]


def color_label(key, lang):
    p = next(p for p in PALETTE if p[0] == key)
    if lang == "bilingual":
        return "%s %s" % (p[1], p[2])
    return {"en": p[1], "zh": p[2], "fr": p[3]}[lang]
