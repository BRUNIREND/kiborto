# Обзор карты проекта Kiborto

Ветка `feature/blender-engine-ui`, коммит `1e44fb2`, 2026-12-24. 32 модулей Python, 5868 строк, 49 узлов, 127 связей. Подробно — `CODEMAP.md`, интерактивно — `graph.html`.

## Слои

| Слой | Узлов | Строк |
|---|---|---|
| Запуск | 1 | 113 |
| Интерфейс | 12 | 2598 |
| Ядро | 6 | 611 |
| Движок | 5 | 1072 |
| Выгрузка | 2 | 365 |
| Инструменты | 5 | 641 |
| Тесты | 3 | 468 |
| Данные | 6 | — |
| Внешнее | 3 | — |
| Сборка | 6 | — |

## Больше всего связей

| Узел | Связей | Что это |
|---|---|---|
| `ui.main_window` | 14 | Главное окно: стартовый экран ↔ редактор; поднимает модуль расчёта и базу. |
| `core.params` | 13 | Каталог параметров из params.json: разбор ввода, диапазоны, правила, перевод мм → входы модели. |
| `ui.editor_screen` | 13 | Редактор: панель параметров + 3D. Превью сразу, полное качество через 0,9 с, проверка крепления, выгрузка. |
| `tests.test_core` | 13 | Тесты: каталог, сессия, база, STL, протокол, воркер на поддельном bpy, проверка крепления. |
| `engine.worker` | 12 | Воркер внутри Blender: ставит входы модели, считает оболочку и крепление, fit_check, отдаёт треугольники. |
| `paths` | 11 | Пути к ресурсам (в сборке и из исходников) и к папке данных пользователя. |
| `ui.dialogs` | 10 | Модальные окна: новый/открыть проект, подсказка замера, обучение, настройки. |
| `ui.widgets` | 10 | Общие элементы: карточки, поля, модальные окна, тосты, переключатель. |

## Самые большие модули

- `app/engine/worker.py` — 506 строк
- `app/ui/viewport.py` — 419 строк
- `app/ui/widgets.py` — 382 строк
- `app/devtools/screenshot_tour.py` — 337 строк
- `tests/test_core.py` — 319 строк

## Потоки

- **Ввод замера → модель:** `ui.params_panel` → `ui.editor_screen` → `core.session` → `core.params` → `engine.client` → `engine.protocol` → `engine.worker` → `shell.blend` → `engine.protocol` → `ui.viewport` → `core.fit` → `ui.params_panel` → `ui.viewport`
- **Выгрузка:** `ui.params_panel` → `ui.editor_screen` → `ui.export_dialog` → `export.print_profiles` → `engine.client` → `engine.worker` → `export.threemf` → `Файл 3MF`
- **Запуск программы:** `main.py` → `paths` → `ui.main_window` → `engine.locate` → `engine.client` → `engine.worker` → `ui.start_screen`
- **Сборка:** `build.yml` → `build_win.bat` → `pyproject + uv.lock` → `tests.test_core` → `kiborto.spec` → `main.py`

## Связи против слоёв

- `engine.fake_worker` импортирует настоящий `engine.worker` — демо-режим тянет код Blender-воркера
