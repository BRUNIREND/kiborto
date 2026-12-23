# -*- coding: utf-8 -*-
"""Текст для врача по результату проверки «крепление помещается в оболочку».

Саму проверку делает воркер (app/engine/worker.py: fit_check) по реальной геометрии,
здесь только понятная формулировка.
"""
from __future__ import annotations

from typing import Optional, Tuple

from app.core.params import fmt

LEVELS = ((0.0, "0 % — щиколотка"), (0.45, "45 %"), (0.75, "75 %"), (1.0, "100 % — колено"))


def _short(name: str) -> str:
    return name.split(" — ")[0]


def nearest_levels(frac: float) -> str:
    """Какие уровни обхвата влияют на это сечение: «на уровне 45 %» или «между уровнями 0 % и 45 %»."""
    frac = min(max(frac, 0.0), 1.0)
    for pos, name in LEVELS:
        if abs(frac - pos) < 0.06:
            return f"на уровне {name}"
    for (a, na), (b, nb) in zip(LEVELS, LEVELS[1:]):
        if a <= frac <= b:
            near = na if frac - a < b - frac else nb
            return f"между уровнями {_short(na)} и {_short(nb)} (ближе к {_short(near)})"
    return ""


def describe(fit: Optional[dict], with_head: bool = True) -> str:
    """Пустая строка — всё помещается (или проверка не выполнялась).

    with_head=False — без вступления «Крепление не помещается…»: для плашки, где оно уже в заголовке.
    """
    if not fit or fit.get("ok", True):
        return ""
    if fit.get("outside"):
        z0, z1 = fit.get("mount_z_mm", [0, 0])
        head = "Крепление выходит за край оболочки: о" if with_head else "О"
        return (f"{head}болочка заканчивается на высоте "
                f"{fmt(fit.get('shell_top_mm', 0))} мм, а крепление занимает {fmt(z0)}–{fmt(z1)} мм. "
                "Опустите крепление или увеличьте длину штанги и отступы.")
    span = (f"{fmt(fit['z_from_mm'])}–{fmt(fit['z_to_mm'])} мм"
            if fit.get("z_from_mm") != fit.get("z_to_mm") else f"{fmt(fit['z_mm'])} мм")
    text = (f"{'Крепление не помещается в оболочку: на' if with_head else 'На'} высоте {span} не хватает "
            f"{fmt(fit['lack_mm'])} мм (с учётом стенки и монтажного зазора {fmt(fit.get('gap_mm', 1))} мм).")
    if fit.get("min_girth_mm"):
        where = nearest_levels(float(fit.get("frac", 0.0)))
        text += (f" Обхват там сейчас около {fmt(fit['girth_mm'])} мм, нужен не меньше "
                 f"{fmt(fit['min_girth_mm'])} мм: увеличьте обхват {where} или сдвиньте крепление по высоте.")
    else:
        text += " Увеличьте обхват в этом месте или сдвиньте крепление по высоте."
    return text


def headline(fit: Optional[dict]) -> str:
    """Заголовок плашки; пустая строка — всё помещается."""
    if not fit or fit.get("ok", True):
        return ""
    return "Крепление выходит за край оболочки" if fit.get("outside") else "Крепление не помещается"


def problem_span_mm(fit: Optional[dict]) -> Optional[Tuple[float, float]]:
    """Высоты (мм, в координатах модели), которые надо показать врачу; None — показывать нечего."""
    if not fit or fit.get("ok", True):
        return None
    if fit.get("outside"):
        z0, z1 = fit.get("mount_z_mm", [0, 0])
        return float(z0), float(z1)
    if "z_from_mm" in fit:
        return float(fit["z_from_mm"]), float(fit["z_to_mm"])
    if "z_mm" in fit:
        return float(fit["z_mm"]), float(fit["z_mm"])
    return None
