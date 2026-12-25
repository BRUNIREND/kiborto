# -*- coding: utf-8 -*-
"""Инструкция по сборке из app/config/assembly.json. Нет шагов — кнопки «Как собрать» не показываем."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from app.paths import resource

log = logging.getLogger("assembly")


@dataclass(frozen=True)
class Picture:
    file: str
    caption: str = ""


@dataclass(frozen=True)
class AssemblyStep:
    title: str
    text: str = ""
    images: List[Picture] = field(default_factory=list)


@dataclass(frozen=True)
class Assembly:
    subtitle: str = ""
    steps: List[AssemblyStep] = field(default_factory=list)


def load(path: Optional[Path] = None) -> Assembly:
    try:
        d = json.loads(Path(path or resource("app", "config", "assembly.json")).read_text(encoding="utf-8"))
        return Assembly(d.get("subtitle", ""), [
            AssemblyStep(s["title"], s.get("text", ""), [Picture(**p) for p in s.get("images", [])])
            for s in d.get("steps", [])])
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        log.exception("Инструкция по сборке не прочитана")
        return Assembly()
