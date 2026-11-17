# -*- coding: utf-8 -*-
"""Локальная база проектов пациентов (SQLite, один файл в папке пользователя)."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

SCHEMA_VERSION = 1

_SCHEMA_V1 = """
CREATE TABLE IF NOT EXISTS projects (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_name    TEXT    NOT NULL,
    prosthesis_notes TEXT   NOT NULL DEFAULT '',
    created_at      TEXT    NOT NULL,
    updated_at      TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS param_values (
    project_id  INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    param_id    TEXT    NOT NULL,
    value       REAL    NOT NULL,
    confirmed   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (project_id, param_id)
);
CREATE INDEX IF NOT EXISTS idx_projects_created ON projects(created_at DESC);
"""


@dataclass
class ProjectRecord:
    id: int
    patient_name: str
    notes: str
    created_at: datetime
    updated_at: datetime


class ProjectRepository:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def close(self) -> None:
        self._conn.close()

    def _migrate(self) -> None:
        version = self._conn.execute("PRAGMA user_version").fetchone()[0]
        if version < 1:
            self._conn.executescript(_SCHEMA_V1)
            self._conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            self._conn.commit()

    # ── проекты ───────────────────────────────────────────────────────
    def create(self, patient_name: str, notes: str, values: Dict[str, tuple]) -> int:
        now = _now()
        with self._conn:
            cur = self._conn.execute(
                "INSERT INTO projects (patient_name, prosthesis_notes, created_at, updated_at)"
                " VALUES (?, ?, ?, ?)", (patient_name.strip(), notes.strip(), now, now))
            pid = int(cur.lastrowid)
            self._write_values(pid, values)
        return pid

    def save(self, project_id: int, patient_name: str, notes: str, values: Dict[str, tuple]) -> None:
        with self._conn:
            cur = self._conn.execute(
                "UPDATE projects SET patient_name = ?, prosthesis_notes = ?, updated_at = ?"
                " WHERE id = ?", (patient_name.strip(), notes.strip(), _now(), project_id))
            if cur.rowcount == 0:
                raise LookupError(f"Проект {project_id} не найден")
            self._write_values(project_id, values)

    def _write_values(self, project_id: int, values: Dict[str, tuple]) -> None:
        self._conn.executemany(
            "INSERT INTO param_values (project_id, param_id, value, confirmed) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(project_id, param_id) DO UPDATE SET value = excluded.value,"
            " confirmed = excluded.confirmed",
            [(project_id, pid, float(v), int(bool(c))) for pid, (v, c) in values.items()])

    def list(self, search: str = "") -> List[ProjectRecord]:
        rows = self._conn.execute(
            "SELECT * FROM projects ORDER BY created_at DESC, id DESC").fetchall()
        records = [self._record(r) for r in rows]
        needle = search.strip().casefold()
        if needle:
            # Поиск в Python: sqlite LIKE не учитывает регистр кириллицы
            records = [r for r in records if needle in r.patient_name.casefold()]
        return records

    def get(self, project_id: int) -> Optional[ProjectRecord]:
        row = self._conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return self._record(row) if row else None

    def values(self, project_id: int) -> Dict[str, tuple]:
        rows = self._conn.execute(
            "SELECT param_id, value, confirmed FROM param_values WHERE project_id = ?",
            (project_id,)).fetchall()
        return {r["param_id"]: (r["value"], bool(r["confirmed"])) for r in rows}

    def delete(self, project_id: int) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    @staticmethod
    def _record(row: sqlite3.Row) -> ProjectRecord:
        return ProjectRecord(
            id=row["id"], patient_name=row["patient_name"], notes=row["prosthesis_notes"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]))


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")
