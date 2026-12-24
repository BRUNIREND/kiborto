# -*- coding: utf-8 -*-
"""Рисунки к подсказкам «?»: assets/hints/<id параметра>.svg, по одному на параметр.

Запуск: python scripts/dev/build_hints.py (только stdlib). Рисунок можно заменить
работой дизайнера или фото: положите файл в assets/hints и укажите путь в
params.json → hint.image.

SVG показывает QtSvg (SVG Tiny): без clipPath, marker, filter, <style> и
dominant-baseline — иначе в программе рисунок будет не таким, как в браузере.
"""
from __future__ import annotations

import math
from pathlib import Path

W, H = 320, 360
OUT = Path(__file__).resolve().parents[2] / "assets" / "hints"

INK, ACCENT, MUTED = "#14143F", "#444190", "#5C6178"
SKIN, SKIN_LINE, FAINT = "#E9ECFA", "#98A3D3", "#C6CCE8"
TAPE, TAPE_LINE, TAPE_INK = "#F6CB57", "#A87B14", "#6B4E0A"
METAL, METAL_LINE, DARK_METAL = "#D9DDE8", "#7F86A6", "#A9B0C6"
SHELL, SHELL_LINE = "#4656A8", "#34418A"
MOUNT, MOUNT_LINE = "#E0A23B", "#8A5A0B"


# ── простые элементы ──────────────────────────────────────────────────
def path(d, fill="none", stroke="none", w=2.0, extra=""):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}/>')


def line(x0, y0, x1, y1, stroke=ACCENT, w=2.0, dash=""):
    d = f'stroke-dasharray="{dash}"' if dash else ""
    return path(f"M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}", stroke=stroke, w=w, extra=d)


def rect(x, y, w, h, r=0.0, fill="none", stroke="none", sw=2.0, extra=""):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}" {extra}/>')


def text(x, y, s, size=14, fill=INK, weight=600, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Manrope" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>')


def tag(cx, cy, s, size=15):
    """Подпись главного размера: белый текст на индиго."""
    w = len(s) * size * 0.62 + 20
    return rect(cx - w / 2, cy - 14, w, 28, 8, fill=ACCENT) + text(cx, cy + 5, s, size, "#FFFFFF", 700, "middle")


def head(x, y, deg, size=9, color=ACCENT):
    a = math.radians(deg)
    p = [(x, y)] + [(x - size * math.cos(a + s * 0.45), y - size * math.sin(a + s * 0.45)) for s in (1, -1)]
    return path("M" + "L".join(f"{u:.1f} {v:.1f}" for u, v in p) + "Z", fill=color, stroke=color, w=1)


def vdim(x, y0, y1, color=ACCENT):
    """Вертикальный размер со стрелками (y0 выше y1)."""
    return line(x, y0 + 4, x, y1 - 4, color, 2.4) + head(x, y0, -90, color=color) + head(x, y1, 90, color=color)


def hdim(x0, x1, y):
    return line(x0 + 4, y, x1 - 4, y, ACCENT, 2.4) + head(x0, y, 180) + head(x1, y, 0)


def guide(x0, x1, y):
    return line(x0, y, x1, y, ACCENT, 1.4, "5 4")


# ── нога сбоку: пятка слева, носок справа ─────────────────────────────
ANKLE, KNEE = 286.0, 66.0          # уровни 0 % и 100 % в координатах схемы
BACK = [(-60, 92), (-20, 104), (15, 116), (42, 125), (66, 122), (92, 109), (121, 101), (150, 105),
        (187, 119), (230, 133), (262, 139), (286, 139)]
FRONT = [(-60, 214), (-20, 208), (15, 204), (40, 206), (54, 200), (66, 195), (92, 192), (121, 189),
         (150, 186), (187, 181), (230, 177), (262, 176), (286, 178)]
FOOT = [(139, 286), (137, 304), (130, 320), (131, 338), (143, 346), (190, 345), (236, 347), (262, 343),
        (266, 332), (254, 323), (228, 315), (204, 303), (188, 292), (178, 286)]


def spline(pts):
    out = ""
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out += "C" + " ".join(f"{v:.1f}" for v in (*c1, *c2, *p2))
    return out


def level(frac):
    return ANKLE - (ANKLE - KNEE) * frac


class Leg:
    def __init__(self, s=1.0, dx=0.0, dy=0.0):
        self.s, self.dx, self.dy = s, dx, dy

    def x(self, v):
        return v * self.s + self.dx

    def y(self, v):
        return v * self.s + self.dy

    def edges(self, y):
        """Край икры и край голени на высоте y (в координатах схемы)."""
        def at(pts):
            for (a, xa), (b, xb) in zip(pts, pts[1:]):
                if a <= y <= b:
                    return xa + (xb - xa) * (y - a) / (b - a)
            return pts[-1][1]
        return self.x(at(BACK)), self.x(at(FRONT))

    def draw(self, w=2.2, details=True):
        pts = [(x, y) for y, x in BACK] + FOOT[1:-1] + [(x, y) for y, x in reversed(FRONT)]
        p = [(self.x(x), self.y(y)) for x, y in pts]
        out = path(f"M{p[0][0]:.1f} {p[0][1]:.1f}{spline(p)}Z", SKIN, SKIN_LINE, w)
        if details:
            cx, cy, r = self.x(156), self.y(304), 8.5 * self.s
            out += (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#F6F7FE" stroke="{SKIN_LINE}" stroke-width="{w * .8:.1f}"/>')
            k = [(self.x(x), self.y(y)) for x, y in ((192, 18), (184, 32), (187, 47), (196, 52))]
            out += path(f"M{k[0][0]:.1f} {k[0][1]:.1f}{spline(k)}", stroke=SKIN_LINE, w=w * .8)
        return out


def tape(leg, frac, h=17.0, tail=.30):
    """Сантиметровая лента вокруг ноги: видна передняя половина и свободный конец."""
    y = leg.y(level(frac))
    x0, x1 = leg.edges(level(frac))
    x0, x1, t, sag = x0 - 2, x1 + 2, h / 2, 9
    q = lambda u: sag * 4 * u * (1 - u) * .5
    out = path(f"M{x0:.1f} {y - t:.1f}A{(x1 - x0) / 2:.1f} 8 0 0 1 {x1:.1f} {y - t:.1f}", stroke=TAPE_LINE, w=1.6, extra='stroke-dasharray="4 4"')
    # свободный конец ленты
    ex = x1 - (x1 - x0) * tail
    out += path(f"M{ex - 13:.1f} {y + 4:.1f}L{ex + 5:.1f} {y + 4:.1f}L{ex + 13:.1f} {y + 45:.1f}L{ex - 5:.1f} {y + 45:.1f}Z", TAPE, TAPE_LINE, 1.6)
    for i in range(4):
        yy, xx = y + 18 + i * 7, ex - 10 + i * 1.35
        out += line(xx, yy, xx + (9 if i % 2 else 6), yy, TAPE_INK, 1.3)
    out += path(f"M{x0:.1f} {y - t:.1f}Q{(x0 + x1) / 2:.1f} {y - t + sag:.1f} {x1:.1f} {y - t:.1f}"
                f"L{x1:.1f} {y + t:.1f}Q{(x0 + x1) / 2:.1f} {y + t + sag:.1f} {x0:.1f} {y + t:.1f}Z", TAPE, TAPE_LINE, 1.8)
    n = max(6, int((x1 - x0) / 8))
    for i in range(1, n):
        u = i / n
        xx, yy = x0 + (x1 - x0) * u, y - t + q(u)
        out += line(xx, yy + 1, xx, yy + (h * .55 if i % 5 == 0 else h * .32), TAPE_INK, 1.3)
    return out


def minimap(frac):
    """Вся нога в углу: видно, какой участок показан крупно."""
    x, y, w, h = 12, 12, 78, 128
    m = Leg(0.34, x - 22, y + 6)
    out = rect(x, y, w, h, 10, "#FFFFFF", FAINT, 1.4)
    pts = [(xx, yy) for yy, xx in BACK[2:]] + FOOT[1:-1] + [(xx, yy) for yy, xx in reversed(FRONT[2:])]
    p = [(m.x(a), m.y(b)) for a, b in pts]
    out += path(f"M{p[0][0]:.1f} {p[0][1]:.1f}{spline(p)}Z", SKIN, SKIN_LINE, 1.3)
    a, b = m.edges(level(frac))
    yy = m.y(level(frac))
    return out + line(a - 5, yy, b + 5, yy, TAPE_LINE, 6) + line(a - 5, yy, b + 5, yy, TAPE, 3.4)


# ── сцены: обхваты и высота ───────────────────────────────────────────
def girth_1():
    leg = Leg(1.75, -112, -290)
    bx, by = leg.x(156), leg.y(304)
    out = leg.draw(2.6) + tape(leg, 0, 20, .14) + minimap(0)
    out += line(96, by - 4, bx - 16, by, MUTED, 1.4)
    return out + text(12, by - 9, "косточка", 14, INK, 700) + text(12, by + 8, "щиколотки", 14, INK, 700) \
        + tag(236, leg.y(ANKLE) - 44, "над косточкой")


def percent(frac, leg, label):
    y1, y0 = leg.y(ANKLE), leg.y(level(frac))
    front = leg.edges(level(frac))[1]
    x = 262
    out = leg.draw(2.4) + guide(leg.edges(ANKLE)[0] - 6, x + 14, y1) + guide(front, x + 14, y0)
    out += tape(leg, frac, 19) + minimap(frac) + vdim(x, y0, y1) + tag(x + 2, (y0 + y1) / 2, label)
    return out


def girth_2():
    leg = Leg(1.62, -76, -190)
    return percent(.45, leg, "45 %") + text(12, leg.y(ANKLE) + 5, "щиколотка", 14, INK, 700)


def girth_3():
    leg = Leg(1.2, -4, -72)
    return percent(.75, leg, "75 %") + text(12, leg.y(ANKLE) + 5, "щиколотка", 14, INK, 700) \
        + text(16, 164, "икра", 14, INK, 700) + text(16, 181, "в самом", 13, MUTED, 600) + text(16, 197, "широком", 13, MUTED, 600) \
        + text(16, 213, "месте", 13, MUTED, 600)


def girth_4():
    leg = Leg(1.75, -122, 62)
    out = leg.draw(2.6) + tape(leg, 1, 20) + minimap(1)
    out += line(leg.x(198), leg.y(34), 262, 106, MUTED, 1.4)
    return out + text(308, 82, "коленная", 14, INK, 700, "end") + text(308, 99, "чашечка", 14, INK, 700, "end") \
        + tag(248, leg.y(KNEE) + 62, "под коленом")


def leg_height():
    leg = Leg(1.0, -22, 2)
    y0, y1 = leg.y(KNEE), leg.y(ANKLE)
    rx = 232
    out = leg.draw(2.4)
    out += rect(rx, y0 - 10, 26, y1 - y0 + 20, 3, TAPE, TAPE_LINE, 1.8)
    for i in range(23):
        yy = y0 + (y1 - y0) * i / 22
        out += line(rx + 2, yy, rx + (15 if i % 5 == 0 else 9), yy, TAPE_INK, 1.3)
    out += guide(leg.edges(KNEE)[0] - 10, rx, y0) + guide(leg.edges(ANKLE)[0] - 10, rx, y1)
    out += vdim(58, y0, y1) + tag(58, y0 + (y1 - y0) * .72, "высота")
    out += text(12, y0 - 10, "под коленом", 13, INK, 700) + text(12, y1 + 20, "над косточкой", 13, INK, 700)
    return out


# ── сцены: протез ─────────────────────────────────────────────────────
TX, TW = 150, 24                   # ось и ширина штанги
TOP, BOT = 116, 236                # концы прямого участка


def prosthesis(top=TOP, bot=BOT):
    c = TX
    out = path(f"M{c - 24} {bot + 40}C{c - 30} {bot + 58} {c - 36} {bot + 66} {c - 34} {bot + 84}"
               f"C{c - 32} {bot + 94} {c - 10} {bot + 92} {c + 30} {bot + 92}C{c + 66} {bot + 93} {c + 96} {bot + 94} {c + 96} {bot + 82}"
               f"C{c + 92} {bot + 68} {c + 46} {bot + 64} {c + 24} {bot + 40}Z", SKIN, SKIN_LINE, 2.2)
    out += path(f"M{c - 52} {top - 122}L{c - 46} {top - 62}C{c - 42} {top - 38} {c - 22} {top - 32} {c} {top - 32}"
                f"C{c + 22} {top - 32} {c + 42} {top - 38} {c + 46} {top - 62}L{c + 52} {top - 122}Z", SKIN, SKIN_LINE, 2.2)
    out += rect(c - TW / 2, top - 6, TW, bot - top + 12, 0, METAL, METAL_LINE, 2)
    out += line(c - 5, top + 4, c - 5, bot - 4, "#FFFFFF", 3)
    for y, h in ((top - 32, 32), (bot, 40)):
        out += rect(c - 20, y, 40, h, 5, DARK_METAL, METAL_LINE, 2)
        out += f'<circle cx="{c}" cy="{y + h / 2}" r="4.5" fill="{METAL}" stroke="{METAL_LINE}" stroke-width="1.6"/>'
    return out


def shell_side(y0, y1, opacity=.20):
    """Оболочка сбоку поверх протеза, полупрозрачная."""
    c = TX
    d = (f"M{c - 62} {y0}C{c - 70} {y0 + 40} {c - 46} {y1 - 60} {c - 42} {y1}L{c + 42} {y1}"
         f"C{c + 46} {y1 - 60} {c + 56} {y0 + 40} {c + 54} {y0}Z")
    return path(d, SHELL, "none", 0, f'fill-opacity="{opacity}"') + path(d, "none", SHELL_LINE, 2.4)


def shaft_length():
    out = prosthesis() + guide(TX + 20, 262, TOP) + guide(TX + 20, 262, BOT)
    out += rect(TX - TW / 2, TOP, TW, BOT - TOP, 0, ACCENT, "none", 0, 'fill-opacity="0.28"')
    out += vdim(250, TOP, BOT) + tag(250, (TOP + BOT) / 2, "длина")
    out += text(116, TOP - 11, "адаптер", 13, MUTED, 600, "end") + text(116, BOT + 25, "адаптер", 13, MUTED, 600, "end")
    return out + text(120, 172, "только", 14, INK, 700, "end") + text(120, 189, "ровная часть", 14, INK, 700, "end")


def shaft_diameter():
    c, r, y = 160, 40, 168
    out = rect(c - r, -10, 2 * r, 380, 0, METAL, METAL_LINE, 2.4) + rect(c - r + 13, -10, 9, 380, 0, "#FFFFFF")
    # штангенциркуль: губки по бокам штанги, шкала снизу
    jaw = "#8E96B4"
    out += path(f"M{c - r} {y - 46}L{c - r} {y + 62}L{c - r - 34} {y + 62}L{c - r - 34} {y - 6}Z", jaw, INK, 1.8)
    out += path(f"M{c + r} {y - 46}L{c + r} {y + 62}L{c + r + 44} {y + 62}L{c + r + 44} {y - 6}Z", jaw, INK, 1.8)
    out += rect(c - r - 34, y + 62, 238, 34, 3, "#EEF0F7", INK, 1.8)
    for i in range(24):
        x = c - r + i * 8
        if x < 312:
            out += line(x, y + 65, x, y + (80 if i % 5 == 0 else 74), INK, 1.2)
    out += rect(c + r - 2, y + 56, 60, 46, 5, "#C9CEE0", INK, 1.8) + rect(c + r + 8, y + 68, 40, 20, 3, "#FFFFFF", INK, 1.2)
    out += text(c + r + 28, y + 83, "мм", 12, INK, 700, "middle")
    out += guide(c - r, c - r, y) + hdim(c - r, c + r, 82) + line(c - r, 70, c - r, 94, ACCENT, 2) + line(c + r, 70, c + r, 94, ACCENT, 2)
    out += tag(c, 48, "диаметр")
    return out + text(c, 318, "губки вплотную к штанге", 14, INK, 700, "middle").replace("<text", rect(c - 100, 298, 200, 30, 8, "#FFFFFF") + "<text", 1)


def offset(bottom):
    top, bot = 128, 212
    y0, y1 = top - 66, bot + 66
    out = prosthesis(top, bot) + shell_side(y0, y1)
    a, b = (bot, y1) if bottom else (y0, top)
    half = 43 if bottom else 60
    out += rect(TX - half, a, 2 * half - (0 if bottom else 7), b - a, 0, ACCENT, "none", 0, 'fill-opacity="0.38"')
    if bottom:      # справа носок, поэтому размер слева
        out += guide(40, TX + 46, a) + guide(40, TX + 46, b) + vdim(54, a, b) + tag(54, (a + b) / 2, "отступ")
        return out + text(12, a - 9, "низ штанги", 13, INK, 700) + text(12, b + 20, "край оболочки", 13, INK, 700)
    out += guide(TX - 60, 268, a) + guide(TX - 60, 268, b) + vdim(256, a, b) + tag(256, (a + b) / 2, "отступ")
    return out + text(308, a - 9, "край оболочки", 13, INK, 700, "end") + text(308, b + 20, "верх штанги", 13, INK, 700, "end")


def cutout_depth():
    """Оболочка сзади: вырез под коленом и шов посередине."""
    c, y0, y1, d = 116, 62, 322, 96
    out = path(f"M{c - 88} {y0}C{c - 98} {y0 + 90} {c - 66} {y1 - 80} {c - 58} {y1}Q{c} {y1 + 18} {c + 58} {y1}"
               f"C{c + 66} {y1 - 80} {c + 98} {y0 + 90} {c + 88} {y0}Q{c} {y0 - 36} {c - 88} {y0}Z", "#B9C1E6", SHELL_LINE, 2.4)
    out += path(f"M{c - 88} {y0}C{c - 98} {y0 + 90} {c - 66} {y1 - 80} {c - 58} {y1}Q{c} {y1 + 18} {c + 58} {y1}"
                f"C{c + 66} {y1 - 80} {c + 98} {y0 + 90} {c + 88} {y0}C{c + 66} {y0 + 14} {c + 60} {y0 + d} {c} {y0 + d}"
                f"C{c - 60} {y0 + d} {c - 66} {y0 + 14} {c - 88} {y0}Z", SHELL, SHELL_LINE, 2.4)
    out += line(c, y0 + d + 2, c, y1 + 7, "#C9D0F2", 2)
    out += guide(c - 88, 284, y0) + guide(c, 284, y0 + d) + vdim(268, y0, y0 + d) + tag(262, y0 + d / 2, "глубина")
    return out + text(c, 24, "вид сзади", 14, INK, 700, "middle") + text(308, y0 - 10, "верхний край", 13, INK, 700, "end") \
        + text(308, y0 + d + 20, "низ выреза", 13, INK, 700, "end")


def cutout_angle():
    """Оболочка сверху: дуга выреза сзади."""
    c, cy, rx, ry, half = 160, 178, 96, 108, 72
    pt = lambda deg, k=1.0: (c + rx * k * math.sin(math.radians(deg)), cy + ry * k * math.cos(math.radians(deg)))
    (ax, ay), (bx, by) = pt(-half), pt(half)
    out = path(f"M{c} {cy}L{ax:.1f} {ay:.1f}A{rx} {ry} 0 0 0 {bx:.1f} {by:.1f}Z", ACCENT, "none", 0, 'fill-opacity="0.16"')
    arc = f"M{ax:.1f} {ay:.1f}A{rx} {ry} 0 1 1 {bx:.1f} {by:.1f}"
    out += path(arc, stroke=SHELL_LINE, w=15) + path(arc, stroke=SHELL, w=11)
    out += path(f"M{ax:.1f} {ay:.1f}A{rx} {ry} 0 0 0 {bx:.1f} {by:.1f}", stroke=FAINT, w=3, extra='stroke-dasharray="6 6"')
    out += line(c, cy, ax, ay, ACCENT, 2) + line(c, cy, bx, by, ACCENT, 2)
    k = .50
    (px, py), (qx, qy) = pt(-half + 6, k), pt(half - 6, k)
    out += path(f"M{px:.1f} {py:.1f}A{rx * k} {ry * k} 0 0 0 {qx:.1f} {qy:.1f}", stroke=ACCENT, w=2.4)
    out += head(px, py, 250) + head(qx, qy, -70) + tag(c, cy + 78, "угол")
    return out + text(c, 30, "вид сверху", 14, INK, 700, "middle") + text(c, 122, "перед", 13, MUTED, 600, "middle") \
        + text(c, 318, "сзади — вырез", 14, INK, 700, "middle")


def mount_height():
    top, bot = 116, 236
    y1, m = bot + 40, 168
    out = prosthesis(top, bot) + shell_side(top - 50, y1)
    out += rect(TX - 54, m - 11, 102, 22, 5, MOUNT, MOUNT_LINE, 2) + rect(TX - 22, m - 17, 44, 34, 6, MOUNT, MOUNT_LINE, 2)
    out += line(TX - 8, m, TX + 8, m, MOUNT_LINE, 2) + line(TX, m - 8, TX, m + 8, MOUNT_LINE, 2)
    out += guide(40, TX - 22, m) + guide(40, TX + 42, y1) + vdim(54, m, y1) + tag(54, (m + y1) / 2, "высота")
    return out + text(12, m - 26, "середина", 13, INK, 700) + text(12, m - 10, "крепления", 13, INK, 700) \
        + text(12, y1 + 20, "низ оболочки", 13, INK, 700)


SCENES = {
    "girth_1": (girth_1, "Лента вокруг голени над косточкой щиколотки"),
    "girth_2": (girth_2, "Лента вокруг голени на 45 % высоты от щиколотки"),
    "girth_3": (girth_3, "Лента вокруг икры на 75 % высоты от щиколотки"),
    "girth_4": (girth_4, "Лента вокруг голени под коленом"),
    "leg_height": (leg_height, "Линейка вдоль голени от щиколотки до колена"),
    "shaft_length": (shaft_length, "Длина ровной части штанги между адаптерами"),
    "shaft_diameter": (shaft_diameter, "Штангенциркуль на штанге"),
    "offset_bottom": (lambda: offset(True), "От нижнего конца штанги до нижнего края оболочки"),
    "offset_top": (lambda: offset(False), "От верхнего конца штанги до верхнего края оболочки"),
    "cutout_depth": (cutout_depth, "Глубина заднего выреза, вид сзади"),
    "cutout_angle": (cutout_angle, "Угол заднего выреза, вид сверху"),
    "mount_height": (mount_height, "От низа оболочки до середины крепления"),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (scene, title) in SCENES.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
               f"<title>{title}</title>{scene()}</svg>\n")
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(f"Готово: {len(SCENES)} рисунков в {OUT}")


if __name__ == "__main__":
    main()
