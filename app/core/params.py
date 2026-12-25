# -*- coding: utf-8 -*-
"""Каталог параметров оболочки: описание полей, разбор ввода, проверки и
перевод значений интерфейса во входы Geometry Nodes.

Источник правды — app/config/params.json, его правим вместе с 3D-моделлером.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from app.paths import resource


@dataclass(frozen=True)
class Hint:
    subtitle: str = "Как снять замер"
    tool: str = ""                       # чем мерить; пусто — настройка формы, мерить не нужно
    place: str = ""
    how: str = ""
    image: str = ""                      # рисунок или фото от корня проекта, у каждого параметра свой


@dataclass(frozen=True)
class ParamDef:
    id: str
    label: str
    socket: str
    default: float
    min: float
    max: float
    unit: str = "мм"
    level: Optional[int] = None          # номер уровня обхвата (для схемы в подсказке)
    height_fraction: Optional[float] = None   # доля высоты голени от щиколотки (0,45 — это 45 %)
    transform: Optional[Dict[str, Any]] = None
    advanced: bool = False               # показывается только в расширенном режиме
    hint: Hint = field(default_factory=Hint)


@dataclass(frozen=True)
class Rule:
    type: str                   # "less_or_equal": param ≤ than; "sum_at_least": param + plus ≥ value
    param: str                  # у этого поля покажем ошибку
    message: str
    than: str = ""
    plus: List[str] = field(default_factory=list)
    value: float = 0.0


@dataclass(frozen=True)
class EngineConfig:
    blend_file: str
    object: str
    modifier: str
    unit_scale: float
    fixed_inputs: Dict[str, float]
    quality: Dict[str, Dict[str, Any]]
    print_spec: Dict[str, Any] = field(default_factory=dict)      # состав файла печати

    def blend_path(self) -> Path:
        path = Path(self.blend_file)
        return path if path.is_absolute() else resource(self.blend_file)


class ParamCatalog:
    """Загруженное описание параметров."""

    def __init__(self, engine: EngineConfig, params: List[ParamDef], rules: List[Rule]):
        self.engine = engine
        self.params = params
        self.rules = rules
        self._by_id = {p.id: p for p in params}

    # ── загрузка ──────────────────────────────────────────────────────
    @classmethod
    def load(cls, path: Optional[Path] = None) -> "ParamCatalog":
        path = path or resource("app", "config", "params.json")
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        eng = data["engine"]
        engine = EngineConfig(
            blend_file=eng["blend_file"],
            object=eng["object"],
            modifier=eng["modifier"],
            unit_scale=float(eng.get("unit_scale", 1.0)),
            fixed_inputs=dict(eng.get("fixed_inputs", {})),
            quality=dict(eng.get("quality", {})),
            print_spec=dict(eng.get("print", {})),
        )
        params = []
        for p in data["params"]:
            hint = Hint(**p.get("hint", {}))
            params.append(ParamDef(
                id=p["id"], label=p["label"], socket=p["socket"],
                default=float(p["default"]), min=float(p["min"]), max=float(p["max"]),
                unit=p.get("unit", "мм"), level=p.get("level"), height_fraction=p.get("height_fraction"),
                transform=p.get("transform"), advanced=bool(p.get("advanced", False)), hint=hint,
            ))
        rules = [Rule(**r) for r in data.get("rules", [])]
        return cls(engine, params, rules)

    def get(self, param_id: str) -> ParamDef:
        return self._by_id[param_id]

    def ids(self) -> List[str]:
        return [p.id for p in self.params]

    def basic(self) -> List[ParamDef]:
        return [p for p in self.params if not p.advanced]

    def advanced(self) -> List[ParamDef]:
        return [p for p in self.params if p.advanced]

    def defaults(self) -> Dict[str, float]:
        return {p.id: p.default for p in self.params}

    # ── ввод и проверки ───────────────────────────────────────────────
    @staticmethod
    def parse(text: str) -> Optional[float]:
        """Разбирает число из поля ввода. Запятая допустима. None — не число."""
        cleaned = (text or "").strip().replace(" ", "").replace(" ", "").replace(",", ".")
        if not cleaned:
            return None
        try:
            value = float(cleaned)
        except ValueError:
            return None
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return value

    def check_value(self, param_id: str, text: str) -> tuple[Optional[float], Optional[str]]:
        """Проверяет одно поле. Возвращает (значение, текст ошибки)."""
        p = self.get(param_id)
        if not (text or "").strip():
            return None, "Введите значение"
        value = self.parse(text)
        if value is None:
            return None, "Введите число, например 350"
        if value < p.min or value > p.max:
            return None, f"Допустимо от {fmt(p.min)} до {fmt(p.max)} {p.unit}"
        return value, None

    def check_rules(self, values: Mapping[str, float]) -> Dict[str, str]:
        """Проверки, связывающие несколько полей. Возвращает {param_id: ошибка}."""
        errors: Dict[str, str] = {}
        for rule in self.rules:
            if rule.type == "sum_at_least":
                items = [values.get(p) for p in (rule.param, *rule.plus)]
                if None not in items and sum(items) < rule.value:
                    errors[rule.param] = rule.message
                continue
            a, b = values.get(rule.param), values.get(rule.than)
            if a is None or b is None:
                continue
            if rule.type == "less_or_equal" and a > b:
                errors[rule.param] = rule.message
        return errors

    # ── перевод во входы Blender ──────────────────────────────────────
    def engine_inputs(self, values: Mapping[str, float]) -> Dict[str, float]:
        """Значения интерфейса (мм) → словарь входов модели.

        Ключи: «Socket_N» — модификатор оболочки, «<объект>:Socket_N» — модификатор
        другого объекта из engine.objects, «node:<узел>/<номер входа>» — значение узла."""
        scale = self.engine.unit_scale
        inputs: Dict[str, float] = dict(self.engine.fixed_inputs)
        for p in self.params:
            value = float(values[p.id])
            t = p.transform or {}
            if t.get("type") == "raw":
                value += float(t.get("add", 0.0))   # вход модели уже в мм — передаём как есть
            elif t.get("type") == "percent_of":
                base = float(values[t["param"]])
                pct = 100.0 * value / base if base > 0 else 100.0
                value = min(max(pct, float(t.get("min", 0.0))), float(t.get("max", 100.0)))
            else:
                value = value * scale
            inputs[p.socket] = value
        return inputs


def fmt(value: float) -> str:
    """Число без лишних нулей: 360 → '360', 12.5 → '12,5'."""
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.1f}".replace(".", ",")
