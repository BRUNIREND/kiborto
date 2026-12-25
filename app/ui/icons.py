# -*- coding: utf-8 -*-
"""Векторные иконки и логотип.

Иллюстрации стартового экрана — в «глиняном» объёмном стиле макетов: градиент
индиго от светлого к тёмному, мягкий блик, тень-эллипс под предметом.

Если дизайнер положит PNG/SVG в assets/ui/ с теми же именами
(logo, start_new, start_open, start_guide), они заменят встроенные.
"""
from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from app.paths import resource

INK = "#2C2C48"

LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 84">
  <ellipse cx="74" cy="47" rx="66" ry="23" transform="rotate(-20 74 47)" fill="none" stroke="#A9B8F2" stroke-width="2.4"/>
  <path d="M14,64 C4,44 40,20 92,14" fill="none" stroke="#2E2A7A" stroke-width="2.4" transform="rotate(-6 74 47)"/>
  <text x="34" y="70" font-family="Arial, Helvetica, sans-serif" font-weight="900" font-size="70" fill="#2E2A7A">K</text>
  <text x="86" y="70" font-family="Arial, Helvetica, sans-serif" font-weight="800" font-size="40" fill="#2E2A7A">ib</text>
  <text x="122" y="70" font-family="Arial, Helvetica, sans-serif" font-weight="400" font-size="40" fill="#2E2A7A">orto</text>
  <circle cx="30" cy="51" r="4.6" fill="#E8552E"/>
  <circle cx="113" cy="34" r="4.6" fill="#E8552E"/>
  <circle cx="102" cy="21" r="3.8" fill="#2E2A7A"/>
  <circle cx="26" cy="72" r="3.8" fill="#2E2A7A"/>
</svg>"""

START_NEW = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C9D1FA"/><stop offset="1" stop-color="#6A78D2"/></linearGradient><linearGradient id="bv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#AEB9F3"/><stop offset="1" stop-color="#5D6AC6"/></linearGradient><linearGradient id="bh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B7C1F6"/><stop offset="1" stop-color="#6774CF"/></linearGradient><linearGradient id="pa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F6FF"/><stop offset="1" stop-color="#D7DDF8"/></linearGradient></defs>
<ellipse cx="52" cy="109" rx="24" ry="4.5" fill="#5B67C4" opacity="0.2"/>
<path d="M30,24 C40,18 62,13 74,14 C76,14 77,16 76.5,18 C74,40 70,64 66,96 C65.5,102 61,106 54,106 L48,106 C41,106 37,102 36.5,96 C34,70 31,46 28.5,28 C28.3,26 28.8,24.8 30,24 Z" fill="url(#bh)"/>
<path d="M30,24 C40,18 62,13 74,14 C76,14 77,16 76.5,18 C66,17 44,21 33,27 C31,28 29.5,27 30,24 Z" fill="#4F5BB8"/>
<path d="M33,27 C44,21 66,17 76.5,18 C76,20 75,22 74,23 C63,22 45,25 35,31 Z" fill="#3F4AA3" opacity="0.6"/>
<path d="M44,26 C44.5,50 46,76 49,104" fill="none" stroke="#FFFFFF" stroke-width="2.2" opacity="0.45" stroke-linecap="round"/>
<path d="M40,34 C41,52 42,70 44,90" fill="none" stroke="#FFFFFF" stroke-width="5" opacity="0.18" stroke-linecap="round"/>
<rect x="87" y="14" width="9" height="27" rx="3.5" fill="url(#bv)"/>
<rect x="78" y="23" width="27" height="9" rx="3.5" fill="url(#bh)"/>
<rect x="88.5" y="16" width="2.5" height="9" rx="1.2" fill="#FFFFFF" opacity="0.55"/>
</svg>"""

START_OPEN = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C9D1FA"/><stop offset="1" stop-color="#6A78D2"/></linearGradient><linearGradient id="bv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#AEB9F3"/><stop offset="1" stop-color="#5D6AC6"/></linearGradient><linearGradient id="bh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B7C1F6"/><stop offset="1" stop-color="#6774CF"/></linearGradient><linearGradient id="pa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F6FF"/><stop offset="1" stop-color="#D7DDF8"/></linearGradient></defs>
<ellipse cx="60" cy="108" rx="44" ry="5" fill="#5B67C4" opacity="0.18"/>
<path d="M16,40 C16,36 19,33 23,33 L44,33 L51,40 L97,40 C101,40 104,43 104,47 L104,96 C104,100 101,103 97,103 L23,103 C19,103 16,100 16,96 Z" fill="#6A78D2"/>
<rect x="30" y="20" width="50" height="62" rx="5" transform="rotate(-9 55 51)" fill="url(#pa)" stroke="#C3CBF3" stroke-width="1"/>
<rect x="40" y="24" width="50" height="62" rx="5" fill="url(#pa)" stroke="#C3CBF3" stroke-width="1"/>
<rect x="48" y="33" width="20" height="4" rx="2" fill="#8F9DE6"/>
<rect x="48" y="41" width="32" height="3" rx="1.5" fill="#C3CBF3"/>
<rect x="48" y="47" width="28" height="3" rx="1.5" fill="#C3CBF3"/>
<path d="M12,58 C11,54 14,51 18,51 L102,51 C106,51 109,54 108,58 L104,97 C103.5,100.5 100.5,103 97,103 L23,103 C19.5,103 16.5,100.5 16,97 Z" fill="url(#b)"/>
<path d="M17,57 L103,57 L102,64 L18,64 Z" fill="#FFFFFF" opacity="0.3"/>
</svg>"""

START_GUIDE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C9D1FA"/><stop offset="1" stop-color="#6A78D2"/></linearGradient><linearGradient id="bv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#AEB9F3"/><stop offset="1" stop-color="#5D6AC6"/></linearGradient><linearGradient id="bh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B7C1F6"/><stop offset="1" stop-color="#6774CF"/></linearGradient><linearGradient id="pa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F6FF"/><stop offset="1" stop-color="#D7DDF8"/></linearGradient></defs>
<ellipse cx="62" cy="110" rx="40" ry="5" fill="#5B67C4" opacity="0.18"/>
<path fill-rule="evenodd" fill="url(#b)" d="M50.0,20.0 L56.3,12.5 L62.3,14.2 L64.0,23.8 L68.0,26.6 L77.6,24.9 L81.2,30.0 L76.3,38.4 L77.6,43.1 L86.0,48.0 L85.5,54.3 L76.3,57.6 L74.2,62.0 L77.6,71.1 L73.1,75.6 L64.0,72.2 L59.6,74.3 L56.3,83.5 L50.0,84.0 L45.1,75.6 L40.4,74.3 L32.0,79.2 L26.9,75.6 L28.6,66.0 L25.8,62.0 L16.2,60.3 L14.5,54.3 L22.0,48.0 L22.4,43.1 L16.2,35.7 L18.8,30.0 L28.6,30.0 L32.0,26.6 L32.0,16.8 L37.7,14.2 L45.1,20.4 Z M62.0,48.0 A12,12 0 1,0 38.0,48.0 A12,12 0 1,0 62.0,48.0 Z"/>
<circle cx="50" cy="48" r="20" fill="none" stroke="#FFFFFF" stroke-width="3" opacity="0.25"/>
<path fill-rule="evenodd" fill="url(#bv)" d="M86.0,63.0 L90.9,57.5 L95.6,58.9 L96.6,66.2 L99.4,68.6 L106.8,68.1 L109.1,72.4 L104.6,78.3 L105.0,82.0 L110.5,86.9 L109.1,91.6 L101.8,92.6 L99.4,95.4 L99.9,102.8 L95.6,105.1 L89.7,100.6 L86.0,101.0 L81.1,106.5 L76.4,105.1 L75.4,97.8 L72.6,95.4 L65.2,95.9 L62.9,91.6 L67.4,85.7 L67.0,82.0 L61.5,77.1 L62.9,72.4 L70.2,71.4 L72.6,68.6 L72.1,61.2 L76.4,58.9 L82.3,63.4 Z M94.0,82.0 A8,8 0 1,0 78.0,82.0 A8,8 0 1,0 94.0,82.0 Z"/>
<circle cx="86" cy="82" r="14" fill="none" stroke="#FFFFFF" stroke-width="2.5" opacity="0.3"/>
</svg>"""

def _stroke(body: str, size: int = 24, color: str = INK, width: float = 1.8) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{size}" height="{size}" '
            f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round">{body}</svg>')

ARROW_LEFT = '<path d="M19 12H5"/><path d="M11 6l-6 6 6 6"/>'
HELP = '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 0 1 4.8 .9c0 1.7-2.4 2.2-2.4 3.6"/><path d="M12 17h.01"/>'
GEAR = ('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 '
        '1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 '
        '.3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 '
        '1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 '
        '1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>')
CLOSE = '<path d="M6 6l12 12"/><path d="M18 6L6 18"/>'
PLUS = '<path d="M12 5v14"/><path d="M5 12h14"/>'
MINUS = '<path d="M5 12h14"/>'
FIT = '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M15 4h4a1 1 0 0 1 1 1v4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="M9 20H5a1 1 0 0 1-1-1v-4"/>'
MOUSE = '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/>'
CHECK = '<path d="M5 12.5l4.5 4.5L19 7.5"/>'
DOT = '<circle cx="12" cy="12" r="4"/>'
WARN = '<path d="M12 9v4"/><path d="M12 17h.01"/><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>'
SEARCH = '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>'
TARGET = '<circle cx="12" cy="12" r="8"/><path d="M22 12h-4M6 12H2M12 6V2M12 22v-4"/>'   # «Показать место»
DRAFT = '<circle cx="12" cy="12" r="8" stroke-dasharray="3 3"/>'                          # черновой вид
ALERT = '<circle cx="12" cy="12" r="9"/><path d="M12 8v4"/><path d="M12 16h.01"/>'         # ошибка поля


def render(svg: str, w: int, h: int, ratio: float = 2.0) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pm = QPixmap(int(w * ratio), int(h * ratio))
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p, QRectF(0, 0, pm.width(), pm.height()))
    p.end()
    pm.setDevicePixelRatio(ratio)
    return pm


def asset_or_svg(name: str, svg: str, w: int, h: int) -> QPixmap:
    """Иллюстрация от дизайнера из assets/ui/<name>.png|svg или встроенная заглушка."""
    for ext in ("png", "svg"):
        path = resource("assets", "ui", f"{name}.{ext}")
        if path.exists():
            if ext == "svg":
                return render(path.read_text(encoding="utf-8"), w, h)
            pm = QPixmap(str(path))
            if not pm.isNull():
                pm = pm.scaled(QSize(w * 2, h * 2), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                pm.setDevicePixelRatio(2.0)
                return pm
    return render(svg, w, h)


def icon(body: str, size: int = 20, color: str = INK, width: float = 1.8) -> QIcon:
    return QIcon(render(_stroke(body, size, color, width), size, size))
