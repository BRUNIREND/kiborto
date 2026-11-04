# -*- coding: utf-8 -*-
"""
Панель параметров гильзы.
Содержит все слайдеры и спинбоксы для настройки.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QDoubleSpinBox, QSpinBox, QSlider,
    QScrollArea, QPushButton, QSizePolicy, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from app.models.params import GilzaParams, RingParams


class ParamRow(QWidget):
    """Строка: подпись + спинбокс (Float)."""
    valueChanged = Signal(float)

    def __init__(self, label: str, value: float, min_val: float, max_val: float,
                 decimals: int = 1, suffix: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)

        lbl = QLabel(label)
        lbl.setMinimumWidth(160)
        lbl.setWordWrap(True)
        layout.addWidget(lbl)

        self.spin = QDoubleSpinBox()
        self.spin.setRange(min_val, max_val)
        self.spin.setValue(value)
        self.spin.setDecimals(decimals)
        self.spin.setSuffix(suffix)
        self.spin.setMinimumWidth(90)
        self.spin.setSingleStep(1.0 if decimals <= 1 else 0.01)
        layout.addWidget(self.spin)

        self.spin.valueChanged.connect(self.valueChanged.emit)

    def value(self) -> float:
        return self.spin.value()

    def setValue(self, v: float):
        self.spin.blockSignals(True)
        self.spin.setValue(v)
        self.spin.blockSignals(False)


class IntParamRow(QWidget):
    """Строка: подпись + спинбокс (Int)."""
    valueChanged = Signal(int)

    def __init__(self, label: str, value: int, min_val: int, max_val: int,
                 parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)

        lbl = QLabel(label)
        lbl.setMinimumWidth(160)
        layout.addWidget(lbl)

        self.spin = QSpinBox()
        self.spin.setRange(min_val, max_val)
        self.spin.setValue(value)
        self.spin.setMinimumWidth(90)
        layout.addWidget(self.spin)

        self.spin.valueChanged.connect(self.valueChanged.emit)

    def value(self) -> int:
        return self.spin.value()


class RingGroupBox(QGroupBox):
    """Группа параметров одного кольца."""
    changed = Signal()

    def __init__(self, ring_idx: int, ring: RingParams, parent=None):
        super().__init__(f"Кольцо {ring_idx + 1}", parent)
        self.ring_idx = ring_idx
        layout = QVBoxLayout(self)
        layout.setSpacing(2)

        self.circ_row = ParamRow(
            "Обхват (мм):", ring.circumference,
            min_val=50.0, max_val=1000.0, decimals=1, suffix=" мм"
        )
        self.ratio_row = ParamRow(
            "Соотношение:", ring.shape_ratio,
            min_val=0.1, max_val=10.0, decimals=2
        )

        layout.addWidget(self.circ_row)
        layout.addWidget(self.ratio_row)

        self.circ_row.valueChanged.connect(lambda _: self.changed.emit())
        self.ratio_row.valueChanged.connect(lambda _: self.changed.emit())

    def get_params(self) -> RingParams:
        return RingParams(
            circumference=self.circ_row.value(),
            shape_ratio=self.ratio_row.value()
        )


class ParamsPanel(QScrollArea):
    """
    Боковая панель всех параметров гильзы.
    Испускает сигнал paramsChanged(GilzaParams) при любом изменении.
    """
    paramsChanged = Signal(object)  # GilzaParams

    def __init__(self, params: GilzaParams, parent=None):
        super().__init__(parent)
        self._params = params
        self._updating = False

        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(300)
        self.setMaximumWidth(380)

        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)
        self._layout.setSpacing(6)
        self._layout.setContentsMargins(8, 8, 8, 8)

        self._build_ui()

    def _build_ui(self):
        p = self._params

        # --- Заголовок ---
        title = QLabel("Параметры гильзы")
        title.setFont(QFont("Arial", 12, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        self._layout.addWidget(title)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        self._layout.addWidget(line)

        # --- Общие параметры ---
        general_box = QGroupBox("Общие")
        gen_layout = QVBoxLayout(general_box)
        gen_layout.setSpacing(2)

        self.num_rings_row = IntParamRow("Кол-во колец:", p.num_rings, 1, 4)
        self.shin_row = ParamRow("Процент голени:", p.shin_percent, 1.0, 100.0,
                                  decimals=1, suffix="%")
        self.circ_row = ParamRow("Обхват общий:", p.circumference, 50.0, 1500.0,
                                  decimals=1, suffix=" мм")
        self.ratio_row = ParamRow("Shape Ratio:", p.shape_ratio, 0.1, 10.0,
                                   decimals=2)
        self.height_row = ParamRow("Высота:", p.height, -500.0, 500.0,
                                    decimals=1, suffix=" мм")

        gen_layout.addWidget(self.num_rings_row)
        gen_layout.addWidget(self.shin_row)
        gen_layout.addWidget(self.circ_row)
        gen_layout.addWidget(self.ratio_row)
        gen_layout.addWidget(self.height_row)

        self._layout.addWidget(general_box)

        # --- Параметры меша ---
        mesh_box = QGroupBox("Меш")
        mesh_layout = QVBoxLayout(mesh_box)
        mesh_layout.setSpacing(2)

        self.segments_row = IntParamRow("Сегментов:", p.segments, 8, 256)
        self.thickness_row = ParamRow("Толщина стенки:", p.thickness, 0.5, 20.0,
                                       decimals=1, suffix=" мм")

        mesh_layout.addWidget(self.segments_row)
        mesh_layout.addWidget(self.thickness_row)
        self._layout.addWidget(mesh_box)

        # --- Кольца ---
        rings_label = QLabel("Сечения (кольца)")
        rings_label.setFont(QFont("Arial", 10, QFont.Bold))
        rings_label.setAlignment(Qt.AlignCenter)
        self._layout.addWidget(rings_label)

        self._ring_boxes: list[RingGroupBox] = []
        for i, ring in enumerate(p.rings):
            box = RingGroupBox(i, ring)
            box.changed.connect(self._on_changed)
            self._ring_boxes.append(box)
            self._layout.addWidget(box)

        self._layout.addStretch()

        # --- Подключаем сигналы ---
        self.num_rings_row.valueChanged.connect(self._on_num_rings_changed)
        self.shin_row.valueChanged.connect(lambda _: self._on_changed())
        self.circ_row.valueChanged.connect(lambda _: self._on_changed())
        self.ratio_row.valueChanged.connect(lambda _: self._on_changed())
        self.height_row.valueChanged.connect(lambda _: self._on_changed())
        self.segments_row.valueChanged.connect(lambda _: self._on_changed())
        self.thickness_row.valueChanged.connect(lambda _: self._on_changed())

        # Начальное обновление видимости колец
        self._update_ring_visibility(p.num_rings)

    def _on_num_rings_changed(self, n: int):
        self._update_ring_visibility(n)
        self._on_changed()

    def _update_ring_visibility(self, n: int):
        for i, box in enumerate(self._ring_boxes):
            box.setVisible(i < n)

    def _on_changed(self, *args):
        if self._updating:
            return
        self.paramsChanged.emit(self.get_params())

    def get_params(self) -> GilzaParams:
        rings = [box.get_params() for box in self._ring_boxes]
        return GilzaParams(
            num_rings=self.num_rings_row.value(),
            shin_percent=self.shin_row.value(),
            circumference=self.circ_row.value(),
            shape_ratio=self.ratio_row.value(),
            height=self.height_row.value(),
            rings=rings,
            segments=self.segments_row.value(),
            thickness=self.thickness_row.value(),
        )
