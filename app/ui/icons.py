# -*- coding: utf-8 -*-
"""Векторные иконки и логотип (временные — до получения исходников от дизайнера).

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

START_NEW = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <rect x="34" y="16" width="22" height="44" rx="11" transform="rotate(-38 45 38)" fill="#8D9BE3"/>
  <rect x="38" y="20" width="9" height="36" rx="4.5" transform="rotate(-38 45 38)" fill="#B3BFF5"/>
  <circle cx="59" cy="58" r="10" fill="#7B8AD8"/>
  <circle cx="57" cy="56" r="4" fill="#B3BFF5"/>
  <rect x="47" y="58" width="20" height="36" rx="10" transform="rotate(12 57 76)" fill="#8D9BE3"/>
  <rect x="51" y="62" width="7" height="28" rx="3.5" transform="rotate(12 57 76)" fill="#B3BFF5"/>
  <circle cx="49" cy="94" r="7" fill="#7B8AD8"/>
  <path d="M42,94 L74,94 C82,94 84,104 76,106 L44,106 C38,106 37,96 42,94 Z" fill="#8D9BE3"/>
  <rect x="83" y="16" width="9" height="27" rx="3" fill="#8D9BE3"/>
  <rect x="74" y="25" width="27" height="9" rx="3" fill="#8D9BE3"/>
</svg>"""

START_OPEN = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <rect x="30" y="18" width="52" height="62" rx="6" transform="rotate(-8 56 49)" fill="#DDE3FB" stroke="#AEB9EE" stroke-width="1.5"/>
  <rect x="40" y="22" width="52" height="62" rx="6" fill="#EEF1FD" stroke="#AEB9EE" stroke-width="1.5"/>
  <path d="M60,36 L70,44 L66,60 L74,62" fill="none" stroke="#7B8AD8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M14,50 C14,46 17,44 21,44 L46,44 L52,50 L99,50 C103,50 106,53 106,57 L106,96 C106,101 102,104 97,104 L23,104 C18,104 14,101 14,96 Z" fill="#7B8AD8"/>
  <path d="M10,62 C10,58 13,56 17,56 L103,56 C108,56 111,59 110,63 L106,98 C105,102 102,104 98,104 L22,104 C18,104 15,102 14,98 Z" fill="#8D9BE3"/>
  <rect x="22" y="64" width="78" height="5" rx="2.5" fill="#A9B5F0"/>
</svg>"""

START_GUIDE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <path fill-rule="evenodd" fill="#7B8AD8" d="M52.0,22.0 L58.3,14.5 L64.3,16.2 L66.0,25.8 L70.0,28.6 L79.6,26.9 L83.2,32.0 L78.3,40.4 L79.6,45.1 L88.0,50.0 L87.5,56.3 L78.3,59.6 L76.2,64.0 L79.6,73.1 L75.1,77.6 L66.0,74.2 L61.6,76.3 L58.3,85.5 L52.0,86.0 L47.1,77.6 L42.4,76.3 L34.0,81.2 L28.9,77.6 L30.6,68.0 L27.8,64.0 L18.2,62.3 L16.5,56.3 L24.0,50.0 L24.4,45.1 L18.2,37.7 L20.8,32.0 L30.6,32.0 L34.0,28.6 L34.0,18.8 L39.7,16.2 L47.1,22.4 Z M64.0,50.0 A12,12 0 1,0 40.0,50.0 A12,12 0 1,0 64.0,50.0 Z"/>
  <path fill-rule="evenodd" fill="#A9B5F0" d="M88.0,65.0 L92.9,59.5 L97.6,60.9 L98.6,68.2 L101.4,70.6 L108.8,70.1 L111.1,74.4 L106.6,80.3 L107.0,84.0 L112.5,88.9 L111.1,93.6 L103.8,94.6 L101.4,97.4 L101.9,104.8 L97.6,107.1 L91.7,102.6 L88.0,103.0 L83.1,108.5 L78.4,107.1 L77.4,99.8 L74.6,97.4 L67.2,97.9 L64.9,93.6 L69.4,87.7 L69.0,84.0 L63.5,79.1 L64.9,74.4 L72.2,73.4 L74.6,70.6 L74.1,63.2 L78.4,60.9 L84.3,65.4 Z M96.0,84.0 A8,8 0 1,0 80.0,84.0 A8,8 0 1,0 96.0,84.0 Z"/>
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
