# -*- coding: utf-8 -*-
"""
Параметры гильзы — датаклассы.
Соответствуют входным сокетам Blender Geometry Nodes.
"""
from dataclasses import dataclass, field
from typing import List


@dataclass
class RingParams:
    """Параметры одного кольца (сечения) гильзы."""
    circumference: float = 350.0   # Обхват в мм
    shape_ratio: float = 1.3       # Соотношение осей эллипса (W/H)


@dataclass
class GilzaParams:
    """Все параметры гильзы."""
    num_rings: int = 4                     # Кол-во колец (1-4)
    shin_percent: float = 100.0            # Процент голени (1-100)
    circumference: float = 350.0           # Общий обхват (мм)
    shape_ratio: float = 1.3              # Общий Shape Ratio
    height: float = 0.0                   # Высота смещения

    rings: List[RingParams] = field(default_factory=lambda: [
        RingParams(circumference=350.0, shape_ratio=1.3),
        RingParams(circumference=320.0, shape_ratio=1.2),
        RingParams(circumference=300.0, shape_ratio=1.15),
        RingParams(circumference=280.0, shape_ratio=1.1),
    ])

    # Параметры меша
    segments: int = 64     # Кол-во сегментов по периметру
    thickness: float = 3.0  # Толщина стенки (мм)

    def ring(self, i: int) -> RingParams:
        """Получить параметры кольца по индексу (0-based)."""
        return self.rings[i] if i < len(self.rings) else RingParams()

    def active_rings(self) -> List[RingParams]:
        """Только активные кольца (по num_rings)."""
        return self.rings[:self.num_rings]
