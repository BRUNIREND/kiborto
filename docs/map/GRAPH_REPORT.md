# Обзор карты проекта Kiborto

Ветка `feature/animations`, коммит `3666820`, 2026-12-25. 37 модулей Python, 6877 строк, 54 узлов, 148 связей. Подробно — `CODEMAP.md`, интерактивно — `graph.html`.

## Слои

| Слой | Узлов | Строк |
|---|---|---|
| Запуск | 1 | 113 |
| Интерфейс | 13 | 3285 |
| Ядро | 7 | 655 |
| Движок | 5 | 1099 |
| Выгрузка | 2 | 374 |
| Инструменты | 6 | 740 |
| Тесты | 5 | 611 |
| Данные | 6 | — |
| Внешнее | 3 | — |
| Сборка | 6 | — |

## Больше всего связей

| Узел | Связей | Что это |
|---|---|---|
| `ui.main_window` | 16 | Главное окно: стартовый экран ↔ редактор; поднимает модуль расчёта и базу. |
| `core.params` | 15 | Каталог параметров из params.json: разбор ввода, диапазоны, правила, перевод мм → входы модели. |
| `tests.test_core` | 14 | Тесты: каталог, сессия, база, STL, протокол, воркер на поддельном bpy, проверка крепления. |
| `engine.worker` | 13 | Воркер внутри Blender: ставит входы модели, считает оболочку и крепление, fit_check, отдаёт треугольники. |
| `paths` | 13 | Пути к ресурсам (в сборке и из исходников) и к папке данных пользователя. |
| `ui.editor_screen` | 13 | Редактор: панель параметров + 3D. Превью сразу, полное качество через 0,9 с, проверка крепления, выгрузка. |
| `ui.dialogs` | 12 | Модальные окна: новый/открыть проект, подсказка замера, обучение, настройки. |
| `ui.widgets` | 11 | Общие элементы: карточки, поля, модальные окна, тосты, переключатель. |

## Самые большие модули

- `app/ui/viewport.py` — 585 строк
- `app/ui/widgets.py` — 534 строк
- `app/engine/worker.py` — 531 строк
- `app/devtools/screenshot_tour.py` — 367 строк
- `tests/test_core.py` — 358 строк

## Потоки

- **Ввод замера → модель:** `ui.params_panel` → `ui.editor_screen` → `core.session` → `core.params` → `engine.client` → `engine.protocol` → `engine.worker` → `shell.blend` → `engine.protocol` → `ui.viewport` → `core.fit` → `ui.params_panel` → `ui.viewport`
- **Выгрузка:** `ui.params_panel` → `ui.editor_screen` → `ui.export_dialog` → `export.print_profiles` → `engine.client` → `engine.worker` → `export.threemf` → `Файл 3MF`
- **Запуск программы:** `main.py` → `paths` → `ui.main_window` → `engine.locate` → `engine.client` → `engine.worker` → `ui.start_screen`
- **Сборка:** `build.yml` → `build_win.bat` → `pyproject + uv.lock` → `tests.test_core` → `kiborto.spec` → `main.py`

## Связи против слоёв

- `engine.fake_worker` импортирует настоящий `engine.worker` — демо-режим тянет код Blender-воркера
