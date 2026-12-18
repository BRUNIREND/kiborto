"""Палитра Kiborto без зависимости от Qt: её читают тема и тест контраста.

Дизайн-токены (docs/design.md, docs/design-system/MASTER.md):
  Туман  #E3E8FA  — фон приложения        Стекло  #F6F7FD — карточки
  Чернила #16154A — текст                 Индиго  #3F3C8F — действия
  Ночь   #1F1E5C — главная кнопка «Выгрузить»
Редизайн v2: тона текста, рамок и статусов подтянуты под контраст WCAG
(текст от 4,5, границы элементов от 3); пары — CONTRAST_PAIRS ниже.
"""
from __future__ import annotations


class C:
    """Палитра, снята с макетов."""
    BG_TOP = "#DDE4FB"
    BG_BOTTOM = "#EEF1FA"
    EDITOR_BG = "#E8ECF8"
    CARD = "rgba(255, 255, 255, 160)"
    CARD_SOLID = "#F5F7FD"
    CARD_BORDER = "rgba(255, 255, 255, 230)"
    LINE = "#DDE2F2"
    TEXT = "#14143F"
    TEXT_LABEL = "#2C2C48"
    MUTED = "#5C6178"            # v2: было #7C8094 (3,3 на фоне редактора)
    DEFAULT_VALUE = "#62677E"    # v2: значение не подтверждено; было #9AA0B4 (2,5)
    BRAND = "#2E2A7A"
    BRAND_SUB = "#4444A4"
    ACCENT = "#444190"
    ACCENT_HOVER = "#383580"
    ACCENT_SOFT = "#E4E6FB"
    DARK = "#202060"
    DARK_HOVER = "#2B2B78"
    TABLE_HEAD = "#E3E6FB"
    SELECTED = "#D3D8FB"
    FIELD_BG = "#F7F8FD"
    FIELD_BORDER = "#7F86A6"     # v2: граница поля ≥3:1; было #D3D8EC (1,3)
    FOCUS = "#5B5FC7"
    ERROR = "#B83232"
    ERROR_SOFT = "#FBEAEA"
    SUCCESS = "#23704A"
    WARNING = "#8A5A0B"
    WARNING_BG = "#FFF4DC"
    WARNING_BORDER = "#E7B65A"
    MODEL = "#4656A8"
    MOUNT = "#E0A23B"          # детали крепления во вьюпорте
    VIEW_TOP = "#FBFCFF"
    VIEW_BOTTOM = "#ECEFF9"
    GRID = "#D8DDF0"
    SHADOW = "#2B2E6E"


# Пары «цвет — фон — минимум» для проверки контраста (tests/test_contrast.py).
# Текст — 4,5, границы элементов и иконки — 3 (WCAG 2.2, 1.4.3 и 1.4.11).
CONTRAST_PAIRS = [
    ("текст на фоне редактора", C.TEXT, C.EDITOR_BG, 4.5),
    ("подписи параметров", C.TEXT_LABEL, C.EDITOR_BG, 4.5),
    ("приглушённый текст на фоне редактора", C.MUTED, C.EDITOR_BG, 4.5),
    ("приглушённый текст на верху стартового экрана", C.MUTED, C.BG_TOP, 4.5),
    ("приглушённый текст в поле", C.MUTED, C.FIELD_BG, 4.5),
    ("значение не подтверждено", C.DEFAULT_VALUE, C.FIELD_BG, 4.5),
    ("ошибка в поле", C.ERROR, C.ERROR_SOFT, 4.5),
    ("ошибка под полем", C.ERROR, C.EDITOR_BG, 4.5),
    ("внимание на плашке", C.WARNING, C.WARNING_BG, 4.5),
    ("успех", C.SUCCESS, C.CARD_SOLID, 4.5),
    ("действие на мягком фоне", C.ACCENT, C.ACCENT_SOFT, 4.5),
    ("главная кнопка", "#FFFFFF", C.ACCENT, 4.5),
    ("кнопка «Выгрузить»", "#FFFFFF", C.DARK, 4.5),
    ("рамка поля", C.FIELD_BORDER, C.FIELD_BG, 3.0),
    ("рамка поля на фоне редактора", C.FIELD_BORDER, C.EDITOR_BG, 3.0),
    ("кольцо фокуса", C.FOCUS, "#FFFFFF", 3.0),
    ("рамка плашки внимания", C.WARNING, C.WARNING_BG, 3.0),
]


def contrast(fg: str, bg: str) -> float:
    """Контраст по WCAG для двух цветов #RRGGBB."""
    def lum(h: str) -> float:
        h = h.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)
