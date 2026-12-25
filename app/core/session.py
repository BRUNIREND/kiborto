# -*- coding: utf-8 -*-
"""Сессия открытого проекта: что сейчас в полях, что подтверждено,
какие ошибки и есть ли несохранённые изменения.

Модель всегда строится по последнему полностью корректному набору значений,
поэтому пустое или ошибочное поле не ломает картинку во вьюпорте.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from app.core.params import ParamCatalog, fmt


@dataclass
class ParamState:
    text: str
    confirmed: bool = False
    error: Optional[str] = None


@dataclass
class ProjectSession:
    catalog: ParamCatalog
    project_id: Optional[int]
    patient_name: str
    notes: str = ""
    created_at: Optional[datetime] = None
    states: Dict[str, ParamState] = field(default_factory=dict)
    values: Dict[str, float] = field(default_factory=dict)   # последний корректный набор
    dirty: bool = False

    # ── создание ──────────────────────────────────────────────────────
    @classmethod
    def new(cls, catalog: ParamCatalog, patient_name: str, notes: str = "",
            project_id: Optional[int] = None) -> "ProjectSession":
        s = cls(catalog=catalog, project_id=project_id, patient_name=patient_name, notes=notes,
                created_at=datetime.now())
        for p in catalog.params:
            s.states[p.id] = ParamState(text=fmt(p.default), confirmed=False)
            s.values[p.id] = p.default
        return s

    @classmethod
    def restore(cls, catalog: ParamCatalog, project_id: int, patient_name: str, notes: str,
                created_at: Optional[datetime], stored: Dict[str, tuple]) -> "ProjectSession":
        """stored: {param_id: (value, confirmed)}; отсутствующие берутся по умолчанию."""
        s = cls.new(catalog, patient_name, notes, project_id)
        s.created_at = created_at
        for pid, (value, confirmed) in stored.items():
            if pid not in s.states:
                continue          # параметр удалён из каталога — игнорируем
            s.states[pid] = ParamState(text=fmt(float(value)), confirmed=bool(confirmed))
        s._revalidate()
        s.dirty = False
        return s

    # ── редактирование ────────────────────────────────────────────────
    def set_text(self, param_id: str, text: str) -> bool:
        """Пользователь изменил поле. Возвращает True, если изменился набор
        значений, по которому строится модель."""
        st = self.states[param_id]
        if st.text == text:
            return False
        st.text = text
        _, err = self.catalog.check_value(param_id, text)
        if err is None:
            st.confirmed = True
        self.dirty = True
        return self._revalidate()

    def hint_mark(self, param_id: str) -> str:
        """Где поставить метку для обхвата на 45 % и 75 % высоты, в миллиметрах.

        По высоте «по умолчанию» не считаем: врач отмерил бы не то место."""
        fraction = self.catalog.get(param_id).height_fraction
        if not fraction:
            return ""
        height = self.states["leg_height"]
        if not height.confirmed or height.error:
            return "Сначала введите полную высоту голени — программа посчитает расстояние до метки"
        value = self.values["leg_height"]
        return f"{fmt(round(value * fraction))} мм от щиколотки вверх (высота голени {fmt(value)} мм)"

    def confirm(self, param_id: str) -> None:
        """Подтвердить значение по умолчанию без изменения (Enter в поле)."""
        st = self.states[param_id]
        if not st.confirmed and st.error is None:
            st.confirmed = True
            self.dirty = True

    def set_info(self, patient_name: str, notes: str) -> None:
        if (patient_name, notes) != (self.patient_name, self.notes):
            self.patient_name, self.notes = patient_name, notes
            self.dirty = True

    def _revalidate(self) -> bool:
        parsed: Dict[str, float] = {}
        for pid, st in self.states.items():
            value, err = self.catalog.check_value(pid, st.text)
            st.error = err
            if value is not None:
                parsed[pid] = value
        for pid, msg in self.catalog.check_rules(parsed).items():
            if self.states[pid].error is None:
                self.states[pid].error = msg
        if self.has_errors() or len(parsed) != len(self.states):
            return False
        if parsed != self.values:
            self.values = parsed
            return True
        return False

    # ── состояние ─────────────────────────────────────────────────────
    def has_errors(self) -> bool:
        return any(st.error for st in self.states.values())

    def errors(self) -> Dict[str, str]:
        return {pid: st.error for pid, st in self.states.items() if st.error}

    def unconfirmed(self) -> List[str]:
        return [pid for pid, st in self.states.items() if not st.confirmed]

    def engine_inputs(self) -> Dict[str, float]:
        return self.catalog.engine_inputs(self.values)

    def snapshot(self) -> Dict[str, tuple]:
        """Для сохранения: {param_id: (value, confirmed)} по последнему корректному набору."""
        return {pid: (self.values[pid], self.states[pid].confirmed) for pid in self.states}

    def mark_saved(self, project_id: int) -> None:
        self.project_id = project_id
        self.dirty = False
