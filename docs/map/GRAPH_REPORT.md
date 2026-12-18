# Обзор карты проекта Kiborto

Ветка `feature/blender-engine-ui`, коммит `6aa55b1`, 2026-12-18. 29 модулей Python, 4833 строк, 46 узлов, 111 связей. Подробно — `CODEMAP.md`, интерактивно — `graph.html`.

## Слои

| Слой | Узлов | Строк |
|---|---|---|
| Запуск | 1 | 113 |
| Интерфейс | 11 | 2286 |
| Ядро | 7 | 587 |
| Движок | 5 | 1067 |
| Выгрузка | 1 | 40 |
| Инструменты | 4 | 409 |
| Тесты | 2 | 331 |
| Данные | 5 | — |
| Внешнее | 4 | — |
| Сборка | 6 | — |

## Больше всего связей

| Узел | Связей | Что это |
|---|---|---|
| `ui.main_window` | 14 | Главное окно: стартовый экран ↔ редактор; поднимает модуль расчёта и базу. |
| `ui.editor_screen` | 13 | Редактор: панель параметров + 3D. Превью сразу, полное качество через 0,9 с, проверка крепления, выгрузка. |
| `core.params` | 11 | Каталог параметров из params.json: разбор ввода, диапазоны, правила, перевод мм → входы модели. |
| `engine.worker` | 11 | Воркер внутри Blender: ставит входы модели, считает оболочку и крепление, fit_check, отдаёт треугольники. |
| `tests.test_core` | 11 | Тесты: каталог, сессия, база, STL, протокол, воркер на поддельном bpy, проверка крепления. |
| `ui.widgets` | 10 | Общие элементы: карточки, поля, модальные окна, тосты, переключатель. |
| `main.py` | 9 | Точка входа: окно, режимы --geometry-worker / --demo-worker / --screenshot-tour. |
| `paths` | 9 | Пути к ресурсам (в сборке и из исходников) и к папке данных пользователя. |

## Самые большие модули

- `app/engine/worker.py` — 503 строк
- `app/ui/viewport.py` — 334 строк
- `app/devtools/screenshot_tour.py` — 315 строк
- `app/ui/widgets.py` — 304 строк
- `app/ui/editor_screen.py` — 292 строк

## Потоки

- **Ввод замера → модель:** `ui.params_panel` → `ui.editor_screen` → `core.session` → `core.params` → `engine.client` → `engine.protocol` → `engine.worker` → `shell.blend` → `engine.protocol` → `ui.viewport` → `core.fit` → `ui.params_panel`
- **Выгрузка:** `ui.params_panel` → `ui.editor_screen` → `ui.export_dialog` → `engine.client` → `engine.worker` → `core.mesh_io` → `export.slicer` → `STL / G-code`
- **Запуск программы:** `main.py` → `paths` → `ui.main_window` → `engine.locate` → `engine.client` → `engine.worker` → `ui.start_screen`
- **Сборка:** `build.yml` → `build_win.bat` → `pyproject + uv.lock` → `tests.test_core` → `kiborto.spec` → `main.py`

## Связи против слоёв

- `engine.fake_worker` импортирует настоящий `engine.worker` — демо-режим тянет код Blender-воркера
