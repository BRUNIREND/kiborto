# Обзор карты проекта Kiborto

Ветка `feature/blender-engine-ui`, коммит `e327db1`, 2026-12-18. 31 модулей Python, 5148 строк, 48 узлов, 117 связей. Подробно — `CODEMAP.md`, интерактивно — `graph.html`.

## Слои

| Слой | Узлов | Строк |
|---|---|---|
| Запуск | 1 | 113 |
| Интерфейс | 12 | 2555 |
| Ядро | 7 | 608 |
| Движок | 5 | 1067 |
| Выгрузка | 1 | 40 |
| Инструменты | 4 | 414 |
| Тесты | 3 | 351 |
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
| `ui.dialogs` | 10 | Модальные окна: новый/открыть проект, подсказка замера, обучение, настройки. |
| `ui.widgets` | 10 | Общие элементы: карточки, поля, модальные окна, тосты, переключатель. |
| `main.py` | 9 | Точка входа: окно, режимы --geometry-worker / --demo-worker / --screenshot-tour. |

## Самые большие модули

- `app/engine/worker.py` — 503 строк
- `app/ui/viewport.py` — 410 строк
- `app/ui/widgets.py` — 364 строк
- `app/devtools/screenshot_tour.py` — 320 строк
- `app/ui/editor_screen.py` — 312 строк

## Потоки

- **Ввод замера → модель:** `ui.params_panel` → `ui.editor_screen` → `core.session` → `core.params` → `engine.client` → `engine.protocol` → `engine.worker` → `shell.blend` → `engine.protocol` → `ui.viewport` → `core.fit` → `ui.params_panel` → `ui.viewport`
- **Выгрузка:** `ui.params_panel` → `ui.editor_screen` → `ui.export_dialog` → `engine.client` → `engine.worker` → `core.mesh_io` → `export.slicer` → `STL / G-code`
- **Запуск программы:** `main.py` → `paths` → `ui.main_window` → `engine.locate` → `engine.client` → `engine.worker` → `ui.start_screen`
- **Сборка:** `build.yml` → `build_win.bat` → `pyproject + uv.lock` → `tests.test_core` → `kiborto.spec` → `main.py`

## Связи против слоёв

- `engine.fake_worker` импортирует настоящий `engine.worker` — демо-режим тянет код Blender-воркера
