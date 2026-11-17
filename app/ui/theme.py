# -*- coding: utf-8 -*-
"""Цвета, шрифты и таблица стилей по макетам дизайнера (docs/mockups)."""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from app.paths import resource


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
    MUTED = "#7C8094"
    DEFAULT_VALUE = "#9AA0B4"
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
    FIELD_BORDER = "#D3D8EC"
    FOCUS = "#5B5FC7"
    ERROR = "#C63B3B"
    ERROR_SOFT = "#FBEAEA"
    SUCCESS = "#2F8A5B"
    WARNING = "#B7791F"
    MODEL = "#4656A8"
    VIEW_TOP = "#FFFFFF"
    VIEW_BOTTOM = "#EEF1FA"
    GRID = "#D8DDF0"
    TINT = QColor(222, 228, 250, 150)          # затемнение под модальными окнами


FONT_FAMILIES = ["Manrope", "Montserrat", "Segoe UI", "SF Pro Display", "Helvetica Neue", "Arial"]


def load_fonts() -> str:
    """Подхватывает шрифты из assets/fonts (если дизайнер их положит)."""
    folder = resource("assets", "fonts")
    if folder.exists():
        for f in sorted(folder.glob("*.[ot]tf")):
            fid = QFontDatabase.addApplicationFont(str(f))
            for fam in QFontDatabase.applicationFontFamilies(fid):
                if fam not in FONT_FAMILIES:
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
#DialogCard {{ background: #FAFBFF; border: 1px solid white; border-radius: 16px; }}

#BrandSubtitle {{ color: {BRAND_SUB}; font-size: 17px; }}
#StartCard {{ background: rgba(255,255,255,120); border: 1px solid rgba(255,255,255,220); border-radius: 18px; }}
#StartCard:hover {{ background: rgba(255,255,255,190); border: 1px solid white; }}
#StartCardTitle {{ color: #1A1466; font-size: 16px; font-weight: 700; }}

#DialogTitle {{ font-size: 21px; font-weight: 700; color: #0F0F3A; }}
#DialogSubtitle {{ color: {MUTED}; font-size: 14px; }}
#FieldLabel {{ font-weight: 700; color: {TEXT}; }}
#Separator {{ background: {LINE}; min-height: 1px; max-height: 1px; border: none; }}
#VSeparator {{ background: {LINE}; min-width: 1px; max-width: 1px; border: none; }}

QLineEdit, QPlainTextEdit {{
    background: {FIELD_BG}; border: 1px solid {FIELD_BORDER}; border-radius: 8px;
    padding: 7px 10px; selection-background-color: {SELECTED}; selection-color: {TEXT};
}}
QLineEdit:focus, QPlainTextEdit:focus {{ border: 1px solid {FOCUS}; background: white; }}
QLineEdit[error="true"], QPlainTextEdit[error="true"] {{ border: 1px solid {ERROR}; }}

QPushButton {{ border-radius: 9px; padding: 9px 18px; font-weight: 600; font-size: 14px; }}
QPushButton#Primary {{ background: {ACCENT}; color: white; border: 1px solid {ACCENT}; }}
QPushButton#Primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#Primary:disabled {{ background: #A9A8CF; border-color: #A9A8CF; }}
QPushButton#Secondary {{ background: rgba(255,255,255,200); color: {ACCENT}; border: 2px solid {ACCENT}; }}
QPushButton#Secondary:hover {{ background: white; }}
QPushButton#Dark {{ background: {DARK}; color: white; border: none; font-size: 16px; padding: 12px; }}
QPushButton#Dark:hover {{ background: {DARK_HOVER}; }}
QPushButton#Dark:disabled {{ background: #8C8CB0; }}
QPushButton#Outline {{ background: rgba(255,255,255,170); color: {DARK}; border: 2px solid {DARK}; font-size: 16px; padding: 11px; }}
QPushButton#Outline:hover {{ background: white; }}
QPushButton#Ghost {{ background: rgba(255,255,255,150); color: {TEXT}; border: 1px solid {LINE}; font-weight: 500; padding: 7px 14px; }}
QPushButton#Ghost:hover {{ background: white; }}
QPushButton#Danger {{ background: white; color: {ERROR}; border: 2px solid {ERROR}; }}

QToolButton#IconButton {{ background: transparent; border: none; border-radius: 8px; padding: 4px; }}
QToolButton#IconButton:hover {{ background: rgba(68,65,144,25); }}
QToolButton#HelpButton {{
    background: transparent; border: 2px solid #A3A7BC; border-radius: 11px; color: #55586E;
    min-width: 19px; max-width: 19px; min-height: 19px; max-height: 19px; font-weight: 700; font-size: 12px; padding: 0;
}}
QToolButton#HelpButton:hover, QToolButton#HelpButton[active="true"] {{ border-color: {ACCENT}; color: {ACCENT}; background: {ACCENT_SOFT}; }}
QToolButton#ViewButton {{
    background: rgba(255,255,255,220); border: 1px solid {LINE}; border-radius: 8px;
    min-width: 30px; max-width: 30px; min-height: 30px; max-height: 30px; padding: 0;
}}
QToolButton#ViewButton:hover {{ background: white; border-color: {FOCUS}; }}

#TopTitle {{ font-size: 16px; font-weight: 700; }}
#CaptionSmall {{ color: {TEXT_LABEL}; font-size: 12px; }}
#PatientName {{ font-size: 21px; font-weight: 700; color: #0F0F3A; }}
#Muted {{ color: {MUTED}; }}
#MutedSmall {{ color: {MUTED}; font-size: 12px; }}
#SectionTitle {{ font-size: 20px; font-weight: 700; color: #0F0F3A; }}
#ParamLabel {{ color: {TEXT_LABEL}; font-size: 14px; }}
#ParamSub {{ color: {MUTED}; font-size: 11px; }}
#ParamError {{ color: {ERROR}; font-size: 12px; }}

#NumberField {{ background: {FIELD_BG}; border: 1px solid {FIELD_BORDER}; border-radius: 8px; }}
#NumberField[focus="true"] {{ border: 1px solid {FOCUS}; background: white; }}
#NumberField[error="true"] {{ border: 1px solid {ERROR}; background: {ERROR_SOFT}; }}
#NumberField QLineEdit {{ background: transparent; border: none; padding: 6px 4px 6px 10px; font-size: 16px; }}
#NumberField QLineEdit[default="true"] {{ color: {DEFAULT_VALUE}; }}
#NumberUnit {{ color: {MUTED}; font-size: 11px; padding-right: 10px; }}

#ViewTitle {{ color: {TEXT_LABEL}; font-size: 13px; }}
#StatusPill {{ background: {ACCENT_SOFT}; border-radius: 11px; padding: 3px 10px; color: {ACCENT}; font-size: 12px; }}
#StatusPill[kind="error"] {{ background: {ERROR_SOFT}; color: {ERROR}; }}
#DemoBadge {{ background: #FFF3DC; color: {WARNING}; border-radius: 11px; padding: 3px 10px; font-size: 12px; }}

#HintHeading {{ font-size: 18px; font-weight: 700; color: #0F0F3A; }}
#HintText {{ color: {TEXT_LABEL}; font-size: 14px; }}
#HintImage {{ background: white; border-radius: 12px; border: 1px solid {LINE}; }}

QTableView {{
    background: white; border: 1px solid {LINE}; border-radius: 10px; gridline-color: transparent;
    selection-background-color: {SELECTED}; selection-color: {TEXT}; outline: none;
}}
QTableView::item {{ padding: 6px 10px; border-bottom: 1px solid #EEF0F8; }}
QTableView::item:selected {{ background: {SELECTED}; color: {TEXT}; }}
QHeaderView::section {{
    background: {TABLE_HEAD}; color: {TEXT}; font-weight: 700; border: none; padding: 7px 10px;
}}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #BFC5E6; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}

#Toast {{ background: {DARK}; color: white; border-radius: 10px; padding: 10px 16px; font-weight: 600; }}
#StageRow QLabel {{ font-size: 15px; }}
"""


def apply_theme(app: QApplication) -> None:
    family = load_fonts()
    app.setStyle("Fusion")
    base = QFont(family, 10)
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
    app.setStyleSheet(QSS.format(fonts=font_stack(), **values))
