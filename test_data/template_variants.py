# Шаблони з вибором кольору та контенту (ai-switcher)
NEW_DESIGN_COLOR_TEMPLATE_PATH = "/resume-templates/caregiver-resume-template-example-and-blank.php"
OLD_DESIGN_COLOR_TEMPLATE_PATH = "/notes-template/interview-notes-template-example-and-blank.php"

COLORS = ["teal", "mono", "navy", "terracotta", "forest"]
FILLS = ["example", "blank"]
ALL_VARIANTS = [(color, fill) for color in COLORS for fill in FILLS]

# Платформа на сайті -> ключ у get_variant_sources()
NEW_DESIGN_PLATFORMS = {"Google Docs": "source", "Microsoft Word": "file", "PDF": "pdf"}
OLD_DESIGN_PLATFORMS = {"Google Docs": "source", "Microsoft Word": "file"}

# Послідовність перемикань: кожен крок змінює колір і/або контент відносно попереднього
SWITCH_SEQUENCE = [
    ("mono", "example"),
    ("terracotta", "blank"),
    ("navy", "blank"),
    ("navy", "example"),
    ("forest", "blank"),
]

# Відкриття сторінки одразу з вибраним варіантом (?color=...&fill=...)
URL_VARIANTS = [("forest", "blank"), ("mono", "example")]

# Карточки в блоці «All Color & Content Variants»
CARD_VARIANTS = [("terracotta", "blank"), ("navy", "example")]
