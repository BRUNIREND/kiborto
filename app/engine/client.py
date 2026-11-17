# -*- coding: utf-8 -*-
"""Клиент геометрического воркера (без Qt).

• запускает воркер отдельным процессом без окна;
• для просмотра действует правило «выполняется последний запрос»: пока идёт
  расчёт, новые значения не копятся в очередь, а заменяют друг друга;
• запросы на выгрузку не теряются и идут первыми;
• события отдаются колбэком on_event(kind, data) из фоновых потоков.
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import threading
from collections import deque
from typing import Callable, Deque, Optional, Tuple

from app.engine import protocol as P
from app.engine.locate import EngineLaunch

log = logging.getLogger("engine")

EventHandler = Callable[[str, dict], None]

# состояния
STARTING, READY, BUSY, FAILED, STOPPED = "starting", "ready", "busy", "failed", "stopped"


class GeometryEngine:
    def __init__(self, launch: EngineLaunch, on_event: EventHandler):
        self.launch = launch
        self.on_event = on_event
        self.info: dict = {}
        self.state = STOPPED
        self._proc: Optional[subprocess.Popen] = None
        self._lock = threading.RLock()
        self._seq = 0
        self._inflight: Optional[Tuple[int, str]] = None
        self._pending_view: Optional[Tuple[int, dict, str]] = None
        self._exports: Deque[Tuple[int, dict, str]] = deque()

    # ── жизненный цикл ────────────────────────────────────────────────
    def start(self) -> None:
        with self._lock:
            if self._proc and self._proc.poll() is None:
                return
            self._set_state(STARTING)
            env = dict(os.environ)
            env.update(self.launch.env)
            flags = 0x08000000 if sys.platform == "win32" else 0   # CREATE_NO_WINDOW
            log.info("Запуск воркера: %s", " ".join(self.launch.command))
            try:
                self._proc = subprocess.Popen(
                    self.launch.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, cwd=self.launch.cwd, env=env, creationflags=flags)
            except OSError as exc:
                self._fatal(f"Не удалось запустить модуль расчёта: {exc}")
                return
            self._inflight = None
        threading.Thread(target=self._read_stdout, name="engine-stdout", daemon=True).start()
        threading.Thread(target=self._read_stderr, name="engine-stderr", daemon=True).start()

    def stop(self, timeout: float = 3.0) -> None:
        with self._lock:
            proc, self._proc = self._proc, None
            self._pending_view = None
            self._exports.clear()
            self._inflight = None
        if not proc:
            return
        try:
            if proc.poll() is None:
                P.write_frame(proc.stdin, P.QUIT)
                proc.stdin.close()
                proc.wait(timeout=timeout)
        except Exception:
            pass
        if proc.poll() is None:
            proc.kill()
        self._set_state(STOPPED)

    def restart(self) -> None:
        self.stop()
        self.start()

    # ── запросы ───────────────────────────────────────────────────────
    def request_view(self, inputs: dict, quality: str = "preview") -> int:
        """Модель для просмотра: заменяет ещё не отправленный запрос."""
        with self._lock:
            self._seq += 1
            self._pending_view = (self._seq, inputs, quality)
            self._pump()
            return self._seq

    def request_export(self, inputs: dict) -> int:
        """Финальная модель для выгрузки: не отбрасывается."""
        with self._lock:
            self._seq += 1
            self._exports.append((self._seq, inputs, "final"))
            self._pump()
            return self._seq

    @property
    def busy(self) -> bool:
        return self._inflight is not None

    def _pump(self) -> None:
        if self.state not in (READY, BUSY) or self._inflight is not None or not self._proc:
            return
        if self._exports:
            seq, inputs, quality = self._exports.popleft()
            tag = "export"
        elif self._pending_view:
            (seq, inputs, quality), self._pending_view = self._pending_view, None
            tag = "view"
        else:
            if self.state == BUSY:
                self._set_state(READY)
            return
        try:
            P.write_json(self._proc.stdin, P.BULD, {"seq": seq, "inputs": inputs, "quality": quality})
        except (OSError, ValueError) as exc:
            self._fatal(f"Связь с модулем расчёта потеряна: {exc}")
            return
        self._inflight = (seq, tag)
        self._set_state(BUSY)

    # ── потоки чтения ─────────────────────────────────────────────────
    def _read_stdout(self) -> None:
        proc = self._proc
        if proc is None:
            return
        out = proc.stdout
        try:
            P.wait_ready(out, log=lambda line: log.debug("[engine] %s", line))
            kind, payload = P.read_frame(out)
            if kind == P.FAIL:
                data = json.loads(payload.decode("utf-8"))
                self._fatal(data.get("message", "Ошибка модуля расчёта"), data.get("details", ""))
                return
            if kind != P.HELO:
                raise P.ProtocolError(f"Ожидался HELO, получен {kind!r}")
            self.info = json.loads(payload.decode("utf-8"))
            log.info("Воркер готов: %s", self.info)
            with self._lock:
                self._set_state(READY)
                self._emit("ready", dict(self.info))
                self._pump()
            while True:
                kind, payload = P.read_frame(out)
                self._handle(kind, payload)
        except EOFError:
            if self._proc is proc:          # не наша остановка
                code = proc.poll()
                self._fatal(f"Модуль расчёта неожиданно завершился (код {code})")
        except Exception as exc:
            log.exception("Ошибка чтения воркера")
            if self._proc is proc:
                self._fatal(f"Ошибка связи с модулем расчёта: {exc}")

    def _handle(self, kind: bytes, payload: bytes) -> None:
        with self._lock:
            inflight, self._inflight = self._inflight, None
            tag = inflight[1] if inflight else "view"
            if kind == P.MESH:
                head, verts, tris = P.unpack_mesh(payload)
                self._emit("mesh", {"seq": head["seq"], "tag": tag, "vertices": verts,
                                    "triangles": tris, "meta": head})
            elif kind == P.FAIL:
                data = json.loads(payload.decode("utf-8"))
                log.error("Ошибка расчёта: %s\n%s", data.get("message"), data.get("details"))
                self._emit("error", {"seq": data.get("seq"), "tag": tag, "fatal": False,
                                     "message": data.get("message", ""), "details": data.get("details", "")})
            self._pump()

    def _read_stderr(self) -> None:
        proc = self._proc
        if proc is None:
            return
        for raw in iter(proc.stderr.readline, b""):
            log.debug("[engine:stderr] %s", raw.decode("utf-8", "replace").rstrip())

    # ── служебное ─────────────────────────────────────────────────────
    def _set_state(self, state: str) -> None:
        if state != self.state:
            self.state = state
            self._emit("state", {"state": state})

    def _fatal(self, message: str, details: str = "") -> None:
        log.error("%s\n%s", message, details)
        with self._lock:
            self._inflight = None
            self._exports.clear()
            self._set_state(FAILED)
            self._emit("error", {"seq": -1, "tag": "engine", "fatal": True,
                                 "message": message, "details": details})

    def _emit(self, kind: str, data: dict) -> None:
        try:
            self.on_event(kind, data)
        except Exception:
            log.exception("Ошибка в обработчике события %s", kind)
