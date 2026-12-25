# -*- coding: utf-8 -*-
"""Цвета, шрифты и таблица стилей по макетам дизайнера (docs/mockups).

Редизайн v2 (docs/design-system/MASTER.md, Figma «Редизайн v2»): айдентика та же,
тона текста, рамок и статусов подтянуты под контраст WCAG — текст от 4,5,
границы элементов от 3. Пары проверяет tests/test_contrast.py (CONTRAST_PAIRS).

Дизайн-токены (docs/design.md):
  Туман  #E3E8FA  — фон приложения        Стекло  #F6F7FD — карточки
  Чернила #16154A — текст                 Индиго  #3F3C8F — действия
  Ночь   #1F1E5C — главная кнопка «Выгрузить»
  Шрифт Manrope (OFL, кириллица). Шкала: 12 / 13 / 14 / 16 / 20 / 26 px.
  Единственный яркий элемент экрана — 3D-модель, всё остальное тихое.
"""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from app.paths import resource
from app.ui.palette import C, CONTRAST_PAIRS, contrast  # noqa: F401  (палитра без Qt — её проверяют тесты)


C.TINT = QColor(46, 48, 112, 56)  # мягкое индиговое затемнение под модальными окнами


FONT_FAMILIES = ["Manrope", "Montserrat", "Segoe UI", "SF Pro Display", "Helvetica Neue", "Arial"]


def load_fonts() -> str:
    """Подхватывает шрифты из assets/fonts (если дизайнер их положит)."""
    folder = resource("assets", "fonts")
    if folder.exists():
        for f in sorted(folder.glob("*.[ot]tf")):
            if "variable" in f.stem.lower():
                continue          # вариативный исходник: Qt берёт статичные начертания
            fid = QFontDatabase.addApplicationFont(str(f))
            for fam in QFontDatabase.applicationFontFamilies(fid):
                # «Manrope Medium» и т. п. — начертания семейства Manrope, а не новые семейства
                if not any(fam == f0 or fam.startswith(f0 + " ") for f0 in FONT_FAMILIES):
                    FONT_FAMILIES.insert(0, fam)
    available = set(QFontDatabase.families())
    for fam in FONT_FAMILIES:
        if fam in available:
            return fam
    return QApplication.font().family()


def font_stack() -> str:
    return ", ".join(f'"{f}"' for f in FONT_FAMILIES)


QSS = """
* {{ font-family: {fonts}; color: {TEXT}; }}
QWidget {{ font-size: 14px; }}
QToolTip {{ background: white; color: {TEXT}; border: 1px solid {LINE}; padding: 6px; border-radius: 6px; }}

#StartScreen, #EditorScreen {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {BG_TOP}, stop:1 {BG_BOTTOM});
}}
#Card {{ background: {CARD}; border: 1px solid {CARD_BORDER}; border-radius: 16px; }}
#ViewCard {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {VIEW_TOP}, stop:1 {VIEW_BOTTOM}); border: 1px solid {CARD_BORDER}; border-radius: 16px; }}
#CardFlat, #DialogCardFlat {{ background: transparent; border: 1px solid transparent; border-radius: 16px; }}
#DialogCard {{ background: #FAFBFF; border: 1px solid white; border-radius: 16px; }}

#BrandSubtitle {{ color: {BRAND_SUB}; font-size: 19px; font-weight: 500; }}
#StartCard {{ background: rgba(255,255,255,120); border: 1px solid rgba(255,255,255,220); border-radius: 18px; }}
#StartCard:hover {{ background: rgba(255,255,255,190); border: 1px solid white; }}
#StartCard:focus {{ border: 2px solid {FOCUS}; }}
#StartCardTitle {{ color: #1A1466; font-size: 17px; font-weight: 700; }}

#DialogTitle {{ font-size: 22px; font-weight: 800; color: #12114A; }}
#DialogSubtitle {{ color: {MUTED}; font-size: 14px; font-weight: 500; }}
#FieldLabel {{ font-weight: 700; color: {TEXT}; font-size: 14px; }}
#Separator {{ background: {LINE}; min-height: 1px; max-height: 1px; border: none; }}
#VSeparator {{ background: {LINE}; min-width: 1px; max-width: 1px; border: none; }}

QLineEdit, QPlainTextEdit {{
    background: {FIELD_BG}; border: 1px solid {FIELD_BORDER}; border-radius: 8px;
    padding: 7px 10px; selection-background-color: {SELECTED}; selection-color: {TEXT};
}}
QLineEdit:focus, QPlainTextEdit:focus {{ border: 1px solid {FOCUS}; background: white; }}
QLineEdit[error="true"], QPlainTextEdit[error="true"] {{ border: 1px solid {ERROR}; }}

QComboBox {{
    background: {FIELD_BG}; border: 1px solid {FIELD_BORDER}; border-radius: 8px; padding: 8px 10px; font-weight: 600;
}}
QComboBox:focus {{ border: 2px solid {FOCUS}; background: white; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: url("{chevron}"); width: 14px; height: 14px; }}
QComboBox QAbstractItemView {{
    background: white; border: 1px solid {FIELD_BORDER}; outline: none;
    selection-background-color: {SELECTED}; selection-color: {TEXT};
}}

QPushButton {{ border-radius: 10px; padding: 10px 20px; font-weight: 700; font-size: 14px; }}
QPushButton#Primary {{ background: {ACCENT}; color: white; border: 1px solid {ACCENT}; }}
QPushButton#Primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#Primary:disabled {{ background: #A9A8CF; border-color: #A9A8CF; }}
QPushButton#Secondary {{ background: rgba(255,255,255,200); color: {ACCENT}; border: 2px solid {ACCENT}; }}
QPushButton#Secondary:hover {{ background: white; }}
QPushButton#Dark {{ background: {DARK}; color: white; border: none; font-size: 16px; padding: 13px; }}
QPushButton#Dark:hover {{ background: {DARK_HOVER}; }}
QPushButton#Dark:disabled {{ background: #8C8CB0; }}
QPushButton#Outline {{ background: rgba(255,255,255,170); color: {DARK}; border: 2px solid {DARK}; font-size: 16px; padding: 11px; }}
QPushButton#Outline:hover {{ background: white; }}
QPushButton#Ghost {{ background: rgba(255,255,255,150); color: {TEXT}; border: 1px solid {LINE}; font-weight: 500; padding: 7px 14px; }}
QPushButton#Ghost:hover {{ background: white; }}
QPushButton#Danger {{ background: white; color: {ERROR}; border: 2px solid {ERROR}; }}

/* v2: видимый фокус с клавиатуры на всём, что нажимается */
QPushButton:focus {{ border: 2px solid {FOCUS}; }}
QPushButton#Primary:focus, QPushButton#Dark:focus {{ border: 2px solid white; outline: none; }}
QToolButton:focus {{ border: 2px solid {FOCUS}; border-radius: 8px; }}

QToolButton#IconButton {{ background: transparent; border: none; border-radius: 8px; padding: 4px; }}
QToolButton#IconButton:hover {{ background: rgba(68,65,144,25); }}
QToolButton#HelpButton {{
    background: transparent; border: 2px solid {FIELD_BORDER}; border-radius: 11px; color: {MUTED};
    min-width: 19px; max-width: 19px; min-height: 19px; max-height: 19px; font-weight: 700; font-size: 12px; padding: 0;
}}
QToolButton#HelpButton:hover, QToolButton#HelpButton[active="true"] {{ border-color: {ACCENT}; color: {ACCENT}; background: {ACCENT_SOFT}; }}
QToolButton#ViewButton {{
    background: rgba(255,255,255,220); border: 1px solid {LINE}; border-radius: 8px;
    min-width: 30px; max-width: 30px; min-height: 30px; max-height: 30px; padding: 0;
}}
QToolButton#ViewButton:hover {{ background: white; border-color: {FOCUS}; }}

#TopTitle {{ font-size: 16px; font-weight: 700; color: #12114A; }}
#CaptionSmall {{ color: {TEXT_LABEL}; font-size: 12px; }}
#PatientName {{ font-size: 24px; font-weight: 800; color: #12114A; }}
#Muted {{ color: {MUTED}; }}
#MutedSmall {{ color: {MUTED}; font-size: 12px; }}
#SectionTitle {{ font-size: 20px; font-weight: 800; color: #12114A; }}
#ParamLabel {{ color: {TEXT_LABEL}; font-size: 15px; font-weight: 500; }}
#ParamSub {{ color: {MUTED}; font-size: 12px; }}
#ParamError {{ color: {ERROR}; font-size: 12px; }}
#FitWarning {{ background: {WARNING_BG}; border: 1px solid {WARNING_BORDER}; border-radius: 12px; }}
#FitWarningTitle {{ color: {WARNING}; font-size: 14px; font-weight: 700; }}
#FitWarningText {{ color: {TEXT}; font-size: 12px; }}
QPushButton#WarnAction {{ background: rgba(255,255,255,180); color: {WARNING}; border: 1px solid {WARNING}; border-radius: 8px; padding: 5px 12px; font-size: 13px; }}
QPushButton#WarnAction:hover {{ background: white; }}
#FitOk {{ color: {MUTED}; font-size: 12px; }}
#SubSection {{ color: {MUTED}; font-size: 12px; font-weight: 700; }}

#NumberField {{ background: {FIELD_BG}; border: 1px solid {FIELD_BORDER}; border-radius: 8px; }}
#NumberField[focus="true"] {{ border: 1px solid {FOCUS}; background: white; }}
#NumberField[error="true"] {{ border: 1px solid {ERROR}; background: {ERROR_SOFT}; }}
#NumberField QLineEdit {{ background: transparent; border: none; padding: 7px 4px 7px 12px; font-size: 17px; font-weight: 600; }}
#NumberField QLineEdit[default="true"] {{ color: {DEFAULT_VALUE}; }}
#NumberUnit {{ color: {MUTED}; font-size: 12px; padding-right: 12px; }}

#CalcStatusText {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
#CalcStatusText[kind="busy"] {{ color: {ACCENT}; }}
#CalcStatusText[kind="ready"] {{ color: {SUCCESS}; }}
#CalcStatusText[kind="error"] {{ color: {ERROR}; }}
#LegendText {{ font-size: 12px; color: {TEXT}; }}
#UnconfirmedTag {{ background: {ACCENT_SOFT}; color: {DEFAULT_VALUE}; border-radius: 6px; padding: 1px 6px; font-size: 11px; }}
#ParamHelp {{ color: {MUTED}; font-size: 12px; }}

#ViewTitle {{ color: {TEXT_LABEL}; font-size: 13px; font-weight: 600; }}
#StatusPill {{ background: {ACCENT_SOFT}; border-radius: 11px; padding: 3px 10px; color: {ACCENT}; font-size: 12px; }}
#StatusPill[kind="error"] {{ background: {ERROR_SOFT}; color: {ERROR}; }}
#StepNum {{ background: {ACCENT}; color: white; border-radius: 13px; font-weight: 800; font-size: 13px; }}
#DemoBadge {{ background: {WARNING_BG}; color: {WARNING}; border-radius: 11px; padding: 3px 10px; font-size: 12px; }}

#HintHeading {{ font-size: 18px; font-weight: 800; color: #12114A; }}
#HintText {{ color: {TEXT_LABEL}; font-size: 15px; }}
#HintMark {{ background: {ACCENT_SOFT}; color: {TEXT}; border-radius: 8px; padding: 8px 10px; font-size: 15px; font-weight: 700; }}

QTableView {{
    background: white; border: 1px solid {LINE}; border-radius: 10px; gridline-color: transparent;
    selection-background-color: {SELECTED}; selection-color: {TEXT}; outline: none;
}}
QTableView::item {{ padding: 6px 12px; border-bottom: 1px solid #EEF0F8; }}
QTableView::item:hover {{ background: #F1F3FD; }}
QTableView::item:selected {{ background: {SELECTED}; color: {TEXT}; }}
QHeaderView::section {{
    background: {TABLE_HEAD}; color: {TEXT}; font-weight: 700; border: none; padding: 9px 12px;
}}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #BFC5E6; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}

#Toast {{ background: {DARK}; border-radius: 20px; }}
#ToastText {{ color: white; font-weight: 700; font-size: 14px; }}
#StageRow QLabel {{ font-size: 15px; }}
"""


def apply_theme(app: QApplication) -> None:
    family = load_fonts()
    app.setStyle("Fusion")
    base = QFont(family, 10)
    base.setHintingPreference(QFont.PreferNoHinting)
    base.setStyleStrategy(QFont.PreferAntialias)
    app.setFont(base)
    pal = app.palette()
    pal.setColor(QPalette.Window, QColor(C.EDITOR_BG))
    pal.setColor(QPalette.Base, QColor("white"))
    pal.setColor(QPalette.Text, QColor(C.TEXT))
    pal.setColor(QPalette.WindowText, QColor(C.TEXT))
    pal.setColor(QPalette.ButtonText, QColor(C.TEXT))
    pal.setColor(QPalette.Highlight, QColor(C.SELECTED))
    pal.setColor(QPalette.HighlightedText, QColor(C.TEXT))
    pal.setColor(QPalette.PlaceholderText, QColor(C.DEFAULT_VALUE))
    app.setPalette(pal)
    values = {k: v for k, v in vars(C).items() if not k.startswith("_") and isinstance(v, str)}
    app.setStyleSheet(QSS.format(fonts=font_stack(), chevron=resource("assets", "ui", "chevron.png").as_posix(), **values))

