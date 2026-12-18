# CODEMAP — Kiborto

Сгенерировано `scripts/dev/build_map.py` — ветка `feature/blender-engine-ui`, коммит `1c3030c`, 2026-12-18. 31 модулей, 5158 строк. Не править руками: поправь код или `scripts/dev/map_extras.json` и перезапусти.

Окно (PySide6) и расчёт формы — разные процессы: `engine/client` запускает `engine/worker` (в сборке это тот же `main.py --geometry-worker`) и обменивается кадрами через stdin/stdout. Воркер открывает `assets/shell.blend` и отдаёт треугольники и результат проверки крепления. Поля врача, входы модели и проверка крепления описаны в `app/config/params.json`.

## Запуск

### `main.py` — 113 стр.
Точка входа: окно, режимы --geometry-worker / --demo-worker / --screenshot-tour.
- `_run_worker()` :16
- `_setup_logging()` :25
- `_windows_console_utf8()` :47
- `main()` :66
- импортирует: engine.fake_worker, paths, ui.main_window, ui.theme, engine.worker, devtools.screenshot_tour
- при работе/сборке: → engine.worker (режим --geometry-worker в сборке); ← kiborto.spec (Kiborto.exe и KibortoEngine.exe); ← screenshot_tour.bat (--screenshot-tour)

## Интерфейс

### `app/ui/dialogs.py` — 252 стр.
Модальные окна: новый/открыть проект, подсказка замера, обучение, настройки.
- class `NewProjectDialog` :24  
  методы: __init__, _error, _create, values
- class `OpenProjectDialog` :67  
  методы: __init__, _reload, _update_status, selected
- class `HintDialog` :141  
  методы: __init__
- class `GuideDialog` :169 — Короткая инструкция по работе с программой.  
  методы: __init__
- class `SettingsDialog` :210 — Технические настройки: путь к Blender, слайсер, где лежат данные.  
  методы: __init__, _path_row
- импортирует: core.params, core.repository, paths, ui.icons, ui.measure_diagram, ui.palette, ui.widgets
- импортируют: devtools.screenshot_tour, ui.editor_screen, ui.main_window

### `app/ui/editor_screen.py` — 312 стр.
Редактор: панель параметров + 3D. Превью сразу, полное качество через 0,9 с, проверка крепления, выгрузка.
- class `TopBar` :31  
  методы: __init__
- class `EditorScreen` :56  
  методы: __init__, _save_advanced, open_session, _on_edit, _on_commit, show_hint, _request_model, _request_refine, on_engine_event, show_fit_problem, engine_replaced, show_engine_unavailable, _restart_engine, save, export
- импортирует: core.settings, core.fit, core.params, core.repository, core.session, engine.client, ui.icons, ui.dialogs, ui.export_dialog, ui.params_panel, ui.viewport, ui.widgets
- импортируют: ui.main_window

### `app/ui/export_dialog.py` — 174 стр.
Окно выгрузки: подготовка модели → слайсер → сохранение.
- class `StageRow` :28  
  методы: __init__, set
- class `_Relay` :63
- class `ExportDialog` :67 — Управляется редактором: start() → on_mesh()/on_error() от движка.  
  методы: __init__, begin, on_mesh, on_error, _run_slicer, _on_sliced, _save, _fail, _finish, _cancel, done
- импортирует: core.mesh_io, export.slicer, ui.icons, ui.theme, ui.widgets
- импортируют: devtools.screenshot_tour, ui.editor_screen

### `app/ui/icons.py` — 118 стр.
SVG-иконки и логотип.
- `_stroke()` :64
- `render()` :90
- `asset_or_svg()` :102 — Иллюстрация от дизайнера из assets/ui/<name>.png|svg или встроенная заглушка.
- `icon()` :117
- импортирует: paths
- импортируют: ui.dialogs, ui.editor_screen, ui.export_dialog, ui.main_window, ui.params_panel, ui.start_screen, ui.viewport, ui.widgets

### `app/ui/main_window.py` — 185 стр.
Главное окно: стартовый экран ↔ редактор; поднимает модуль расчёта и базу.
- class `EngineBridge` :28 — Переносит события движка из фоновых потоков в поток интерфейса.
- class `MainWindow` :33  
  методы: __init__, _start_engine, _on_engine_event, engine_status, new_project, open_project, _open_editor, back_to_start, show_guide, show_settings, _modal, _confirm_leave, closeEvent
- импортирует: core.settings, core.params, core.repository, core.session, engine.client, engine.locate, paths, ui.icons, ui.dialogs, ui.editor_screen, ui.start_screen, ui.widgets
- импортируют: main.py
- при работе/сборке: → PySide6 (окно)

### `app/ui/measure_diagram.py` — 137 стр.
Схема голени с отмеченным местом замера для подсказки.
- `_leg_path()` :25
- class `MeasureDiagram` :39  
  методы: __init__, paintEvent, _ring, _dimension
- импортирует: core.params, paths, ui.theme
- импортируют: ui.dialogs

### `app/ui/palette.py` — 83 стр.
Палитра по ролям без Qt (редизайн v2) и пары для проверки контраста WCAG.
- class `C` :13 — Палитра, снята с макетов.
- `contrast()` :75 — Контраст по WCAG для двух цветов #RRGGBB.
- импортируют: ui.dialogs, ui.params_panel, ui.theme, tests.test_contrast

### `app/ui/params_panel.py` — 204 стр.
Поля параметров (диапазон, «не подтверждено», ошибка с иконкой), «Расширенный», плашка проверки крепления с «Показать место».
- class `ParamRow` :17  
  методы: __init__, set_visible
- class `ParamsPanel` :76  
  методы: __init__, _on_advanced, _apply_advanced, show_advanced, set_fit, load, refresh, set_help_active
- импортирует: core.params, core.session, ui.icons, ui.palette, ui.widgets
- импортируют: ui.editor_screen

### `app/ui/start_screen.py` — 114 стр.
Стартовый экран: три карточки-действия.
- class `StartCard` :13  
  методы: __init__, keyPressEvent, mouseReleaseEvent
- class `StartScreen` :48  
  методы: __init__, set_blurred, paintEvent
- импортирует: ui.icons, ui.widgets
- импортируют: ui.main_window

### `app/ui/theme.py` — 202 стр.
Цвета, шрифт Manrope, таблица стилей по макетам.
- `load_fonts()` :30 — Подхватывает шрифты из assets/fonts (если дизайнер их положит).
- `font_stack()` :49
- `apply_theme()` :183
- импортирует: paths, ui.palette
- импортируют: main.py, ui.export_dialog, ui.measure_diagram, ui.viewport, ui.widgets

### `app/ui/viewport.py` — 416 стр.
3D на PyVista/VTK: оболочка и крепление, легенда, индикатор расчёта, подсветка проблемного сечения.
- `_rgb()` :32
- class `ViewportCard` :37  
  методы: __init__, _init_plotter, _add_orientation_cube, _update_shadow, set_mesh, set_xray, show_section, clear_section, _poly, _update_floor, reset_view, zoom, set_busy, set_quality, _set_status, set_status_error, is_busy, set_demo, show_message, has_model, close_plotter
- импортирует: ui.icons, ui.theme, ui.widgets
- импортируют: ui.editor_screen
- при работе/сборке: → PyVista / VTK (рендер)

### `app/ui/widgets.py` — 364 стр.
Общие элементы: карточки, поля, модальные окна, тосты, переключатель.
- `label()` :18
- `separator()` :26
- `button()` :32
- `icon_button()` :41
- `set_prop()` :54 — Динамическое свойство для QSS + перерисовка стиля.
- `add_shadow()` :64 — Мягкая тень. Не применять к виджетам, внутри которых есть 3D-вьюпорт.
- class `Card` :73  
  методы: __init__
- class `NumberField` :81 — Поле ввода числа с единицей измерения внутри рамки, как на макете.  
  методы: __init__, eventFilter, set_text, set_state
- class `Spinner` :117 — Маленький вращающийся индикатор загрузки.  
  методы: __init__, _tick, paintEvent
- class `OverlayDialog` :144 — Модальное окно поверх главного: затемнённая подложка во всё окно  
  методы: __init__, showEvent, paintEvent, keyPressEvent, reject, force_close
- class `MessageDialog` :220 — Сообщение или вопрос с набором кнопок. exec() возвращает индекс кнопки (или -1).  
  методы: __init__, _pick, ask, info
- class `Toast` :258 — Короткое уведомление («Проект сохранён»): плашка с галочкой по центру верхней панели, исчезает сама.  
  методы: __init__, show_text
- class `Toggle` :287 — Переключатель-«таблетка», как «Расширенный» в слайсерах.  
  методы: __init__, paintEvent
- `fade_in()` :316 — Мягкое появление при смене состояния (v2: движение только на смене состояний, 150–200 мс).
- class `FitBanner` :330 — Плашка «Крепление не помещается»: иконка, заголовок, текст и «Показать место».  
  методы: __init__, set_fit
- импортирует: ui.icons, ui.theme
- импортируют: devtools.screenshot_tour, ui.dialogs, ui.editor_screen, ui.export_dialog, ui.main_window, ui.params_panel, ui.start_screen, ui.viewport

## Ядро

### `app/core/fit.py` — 73 стр.
Текст для врача по проверке «крепление помещается».
- `nearest_levels()` :16 — Какие уровни обхвата влияют на это сечение: «на уровне 0,42» или «между уровнями 0 и 0,42».
- `describe()` :29 — Пустая строка — всё помещается (или проверка не выполнялась).
- `headline()` :55 — Заголовок плашки; пустая строка — всё помещается.
- `problem_span_mm()` :62 — Высоты (мм, в координатах модели), которые надо показать врачу; None — показывать нечего.
- импортирует: core.params
- импортируют: devtools.probe_quality, ui.editor_screen, tests.test_contrast, tests.test_core

### `app/core/mesh_io.py` — 28 стр.
Запись STL.
- `write_stl()` :10 — vertices: (N, 3) float, triangles: (M, 3) int. scale — множитель координат.
- импортируют: ui.export_dialog, tests.test_core
- при работе/сборке: → STL / G-code (STL)

### `app/core/params.py` — 178 стр.
Каталог параметров из params.json: разбор ввода, диапазоны, правила, перевод мм → входы модели.
- class `Hint` :18
- class `ParamDef` :26
- class `Rule` :42
- class `EngineConfig` :50  
  методы: blend_path
- class `ParamCatalog` :63 — Загруженное описание параметров.  
  методы: __init__, load, get, ids, basic, advanced, defaults, parse, check_value, check_rules, engine_inputs
- `fmt()` :174 — Число без лишних нулей: 360 → '360', 12.5 → '12,5'.
- импортирует: paths
- импортируют: core.fit, core.session, devtools.probe_quality, ui.dialogs, ui.editor_screen, ui.main_window, ui.measure_diagram, ui.params_panel, tests.test_core
- при работе/сборке: → params.json (каталог параметров)

### `app/core/repository.py` — 120 стр.
Проекты пациентов в SQLite.
- class `ProjectRecord` :33
- class `ProjectRepository` :41  
  методы: __init__, close, _migrate, create, save, _write_values, list, get, values, delete, _record
- `_now()` :119
- импортируют: ui.dialogs, ui.editor_screen, ui.main_window, tests.test_core
- при работе/сборке: → projects.db (проекты)

### `app/core/session.py` — 122 стр.
Сессия проекта: значения, подтверждённость, ошибки полей.
- class `ParamState` :18
- class `ProjectSession` :25  
  методы: new, restore, set_text, confirm, set_info, _revalidate, has_errors, errors, unconfirmed, engine_inputs, snapshot, mark_saved
- импортирует: core.params
- импортируют: devtools.screenshot_tour, ui.editor_screen, ui.main_window, ui.params_panel, tests.test_core

### `app/core/settings.py` — 32 стр.
Настройки пользователя (JSON).
- `load()` :20
- `save()` :31
- импортирует: paths
- импортируют: ui.editor_screen, ui.main_window
- при работе/сборке: → settings.json (настройки)

### `app/paths.py` — 59 стр.
Пути к ресурсам (в сборке и из исходников) и к папке данных пользователя.
- `is_frozen()` :16
- `resource_root()` :20 — Корень, относительно которого лежат app/ и assets/.
- `resource()` :27
- `user_data_dir()` :31 — Папка для базы проектов, логов и настроек пользователя.
- `logs_dir()` :48
- `database_path()` :54
- `settings_path()` :58
- импортируют: main.py, core.params, core.settings, engine.locate, ui.dialogs, ui.icons, ui.main_window, ui.measure_diagram, ui.theme

## Движок

### `app/engine/client.py` — 205 стр.
Клиент воркера: запускает процесс, шлёт запросы, последний запрос выигрывает.
- class `GeometryEngine` :32  
  методы: __init__, start, stop, restart, request_view, request_export, busy, _pump, _read_stdout, _handle, _read_stderr, _set_state, _fatal, _emit
- импортирует: engine.protocol, engine.locate
- импортируют: ui.editor_screen, ui.main_window, tests.test_core
- при работе/сборке: → engine.worker (запускает процессом, кадры через stdin/stdout)

### `app/engine/fake_worker.py` — 144 стр.
Демо-воркер без Blender: упрощённая оболочка и кольцо (для тестов и интерфейса).
- `build_demo()` :25
- `build_mount()` :83 — Упрощённое кольцо крепления: внутренний Ø из входа, стенка 4,7 мм, высота 20 мм.
- `main()` :104
- импортирует: engine.protocol, engine.worker
- импортируют: main.py, tests.test_core

### `app/engine/locate.py` — 116 стр.
Как запускать воркер: сборка, bpy, установленный Blender или демо.
- class `EngineLaunch` :28
- class `EngineNotFound` :36
- `_config_path()` :40
- `_python_worker()` :44
- `engine_executable()` :55 — В сборке воркер — отдельный консольный exe рядом с приложением (KibortoEngine):
- `blender_command()` :63
- `_version_of()` :71
- `find_installed_blender()` :76
- `locate()` :95
- импортирует: paths
- импортируют: devtools.probe_quality, engine.client, ui.main_window, tests.test_core
- при работе/сборке: → engine.worker (выбирает способ запуска)

### `app/engine/protocol.py` — 99 стр.
Бинарные кадры через stdin/stdout: HELO/BULD/MESH/FAIL/QUIT.
- class `ProtocolError` :32
- `write_frame()` :36
- `write_json()` :43
- `_read_exact()` :47
- `read_frame()` :58
- `wait_ready()` :65 — Пропускает всё, что Blender напечатал до маркера готовности.
- `pack_mesh()` :82
- `unpack_mesh()` :91
- импортируют: engine.client, engine.fake_worker, engine.worker, tests.test_core

### `app/engine/worker.py` — 503 стр.
Воркер внутри Blender: ставит входы модели, считает оболочку и крепление, fit_check, отдаёт треугольники.
- `_args()` :22
- `main()` :34
- `_coerce()` :100
- `set_modifier_input()` :108 — Записывает вход Geometry Nodes. Возвращает False, если такого входа нет.
- `get_modifier_input()` :130
- class `BlenderShell` :142 — Обёртка над объектом с модификатором Geometry Nodes.  
  методы: __init__, input_names, _apply_quality, build, _eval_parts, _set_input
- `_referenced_objects()` :372 — Имена объектов, без которых модель посчитается неправильно: резаки и опоры из узлов
- `section_points()` :403 — Точки пересечения сетки плоскостью Z = z (концы отрезков сечения).
- `fit_check()` :422 — Помещается ли крепление внутрь оболочки.
- импортирует: engine.protocol
- импортируют: main.py, devtools.probe_quality, engine.fake_worker, tests.test_core
- при работе/сборке: → shell.blend (открывает модель); → Blender bpy 5.2 (считает геометрию); → params.json (engine: объекты, входы, качество, fit_check); ← engine.client (запускает процессом, кадры через stdin/stdout); ← engine.locate (выбирает способ запуска); ← main.py (режим --geometry-worker в сборке)

## Выгрузка

### `app/export/slicer.py` — 40 стр.
Запуск PrusaSlicer/OrcaSlicer из командной строки.
- class `SlicerError` :17
- `is_configured()` :21
- `slice_to_gcode()` :27
- импортируют: ui.export_dialog
- при работе/сборке: → Слайсер CLI (subprocess); → STL / G-code (G-code)

## Инструменты

### `app/devtools/probe_quality.py` — 94 стр.
Пробник модели в Blender: время, треугольники, габарит, проверка крепления.
- `run_inside_blender()` :19
- `main()` :71
- импортирует: core.fit, core.params, engine.worker, engine.locate
- при работе/сборке: ← probe_quality.bat (запуск в Blender)

### `app/devtools/screenshot_tour.py` — 320 стр.
Фототур: приложение само проходит экраны и снимает скриншоты.
- `prepare_data_dir()` :30 — Временная папка данных — вызывать до создания главного окна.
- class `Tour` :37  
  методы: __init__, run, next, later, shot, seed, start, new_dialog, open_dialog, guide, settings_dialog, editor_loading, toast, editor, wait_model, editor_shot, live_edit, editor_live, hint, errors, advanced, fit_fail, fit_shot, fit_place, fit_restore, export_confirm, unsaved, export_run, wait_export, final_quality, wait_idle, finish
- импортирует: core.session, ui.dialogs, ui.widgets, ui.export_dialog
- импортируют: main.py

## Тесты

### `tests/fake_bpy/bpy.py` — 129 стр.
Поддельный bpy для тестов воркера без Blender.
- class `_App` :4
- class `_Ops` :8
- class `_Item` :15  
  методы: __init__
- class `_Iface` :19
- class `_Sock` :23  
  методы: __init__
- class `_Socks` :26 — node.inputs: по номеру и по имени, как в Blender.  
  методы: __init__, get
- class `_Node` :33  
  методы: __init__
- class `_Nodes` :37
- class `_Group` :40  
  методы: __init__, interface_update
- class `_Val` :49  
  методы: __init__
- class `_Inputs` :52
- class `_Props` :55  
  методы: __init__
- class `_Mod` :66 — Как в Blender 5.2: входы через properties.inputs, [] не поддерживается.  
  методы: __init__
- class `_Coll` :77  
  методы: __init__, foreach_get
- class `_Mesh` :82  
  методы: __init__, calc_loop_triangles
- class `_Mods` :88  
  методы: get
- class `_Obj` :97  
  методы: __init__, hide_set, update_tag, evaluated_get, to_mesh, to_mesh_clear
- class `_Objs` :112 — Как bpy.data.objects: по имени — объект, перебор — тоже объекты.
- class `_Data` :117
- class `_DG` :125  
  методы: update
- class `_Ctx` :127  
  методы: evaluated_depsgraph_get
- при работе/сборке: ← tests.test_core (подменяет bpy)

### `tests/test_contrast.py` — 20 стр.
Тест контраста цветов темы (WCAG) и заголовка/высот проверки крепления.
- `test_contrast()` :8
- `test_fit_headline_and_span()` :13
- импортирует: ui.palette, core.fit

### `tests/test_core.py` — 202 стр.
Тесты: каталог, сессия, база, STL, протокол, воркер на поддельном bpy, проверка крепления.
- `cat()` :22
- `test_catalog_loads()` :26
- `test_parse_and_check()` :34
- `test_engine_inputs()` :45
- `test_fit_check_and_text()` :57
- `test_session_flow()` :81
- `test_repository_roundtrip()` :100
- `test_stl()` :120
- `test_protocol_roundtrip()` :130
- `test_demo_engine_latest_wins()` :145
- `test_worker_with_fake_bpy()` :174 — worker.py по протоколу: HELO, расчёт, неизвестный вход → предупреждение.
- импортирует: core.params, core.session, core.repository, core.mesh_io, engine.protocol, engine.fake_worker, engine.worker, core.fit, engine.locate, engine.client
- при работе/сборке: → tests.fake_bpy.bpy (подменяет bpy)

## Файлы, программы и сборка вне кода

- **params.json** (`app/config/params.json`) — Все параметры: подписи, диапазоны, подсказки, входы модели, проверка крепления, режимы качества. Связи: ← engine.worker, ← core.params.
- **shell.blend** (`assets/shell.blend`) — Модель Кости v4: оболочка «Голень • новая • 4 сечения» + крепление на штангу. Связи: ← engine.worker, ← kiborto.spec.
- **projects.db** (`%APPDATA%/Kiborto/Shell/projects.db`) — SQLite с проектами пациентов. Связи: ← core.repository.
- **settings.json** (`%APPDATA%/Kiborto/Shell/settings.json`) — Настройки: слайсер, профиль, путь к Blender, расширенный режим. Связи: ← core.settings.
- **STL / G-code** (`файл, выбранный врачом`) — Результат выгрузки: оболочка без деталей крепления. Связи: ← core.mesh_io, ← export.slicer.
- **Blender bpy 5.2** (`pyproject.toml → группа engine`) — Blender как Python-модуль, внутри сборки (~350 МБ). Связи: ← engine.worker, ← kiborto.spec.
- **PySide6** (`pyproject.toml`) — Qt Widgets — весь интерфейс. Связи: ← ui.main_window.
- **PyVista / VTK** (`pyproject.toml`) — 3D-просмотр. Связи: ← ui.viewport.
- **Слайсер CLI** (`настройка пользователя`) — PrusaSlicer или OrcaSlicer, если указан в настройках. Связи: ← export.slicer.
- **kiborto.spec** (`scripts/build/kiborto.spec`) — PyInstaller: Kiborto.exe + KibortoEngine.exe, bpy и ресурсы внутрь, Info.plist для Mac. Связи: → main.py, → shell.blend, → Blender bpy 5.2, ← build_win.bat, ← build_mac.sh.
- **build_win.bat** (`scripts/build/build_win.bat`) — Сборка Windows: uv sync → тесты → PyInstaller → release/Kiborto-win-x64.zip. Связи: → kiborto.spec, → pyproject + uv.lock, ← build.yml.
- **build_mac.sh** (`scripts/build/build_mac.sh`) — Сборка macOS arm64: то же + ad-hoc подпись. Связи: → kiborto.spec, → pyproject + uv.lock, ← build.yml.
- **build.yml** (`.github/workflows/build.yml`) — GitHub Actions: обе сборки на каждый пуш, проверка Info.plist. Связи: → build_win.bat, → build_mac.sh.
- **lock.yml** (`.github/workflows/lock.yml`) — GitHub Actions: обновляет uv.lock при изменении pyproject.toml. Связи: → pyproject + uv.lock.
- **pyproject + uv.lock** (`pyproject.toml, uv.lock`) — Зависимости: основные + группы engine / dev / build. Связи: ← build_win.bat, ← build_mac.sh, ← lock.yml.
- **screenshot_tour.bat** (`scripts/dev/screenshot_tour.bat`) — Запуск фототура. Связи: → main.py.
- **probe_quality.bat** (`scripts/dev/probe_quality.bat`) — Запуск пробника модели. Связи: → devtools.probe_quality.

## Потоки

**Ввод замера → модель**
1. `ui.params_panel` — Врач вводит значение в поле
2. `ui.editor_screen` — _on_edit: обновить сессию, запросить превью (через 150 мс)
3. `core.session` — Разбор и проверка: диапазон, правила; ошибка остаётся у поля
4. `core.params` — engine_inputs: мм → входы модели (Socket_N, mount:…, node:…)
5. `engine.client` — request_view: последний запрос выигрывает
6. `engine.protocol` — Кадр BULD в stdin воркера
7. `engine.worker` — build: входы в Blender, depsgraph, оболочка + крепление, fit_check
8. `shell.blend` — Модель Кости считает геометрию
9. `engine.protocol` — Кадр MESH обратно: вершины, треугольники, meta.fit
10. `ui.viewport` — set_mesh: оболочка и крепление разными цветами
11. `core.fit` — describe: текст про помеху и минимальный обхват
12. `ui.params_panel` — set_fit: жёлтая плашка, если не помещается
13. `ui.viewport` — «Показать место»: show_section — полоса высот и камера на неё

**Выгрузка**
1. `ui.params_panel` — Кнопка «Выгрузить G-code»
2. `ui.editor_screen` — Проверка: неподтверждённые поля, помеха крепления — переспрос
3. `ui.export_dialog` — Окно этапов
4. `engine.client` — request_export: полное качество
5. `engine.worker` — Оболочка с гнёздами под магниты; крепление отбрасывается
6. `core.mesh_io` — write_stl в мм
7. `export.slicer` — Если слайсер задан — G-code
8. `STL / G-code` — Файл в выбранной папке

**Запуск программы**
1. `main.py` — Логи, тема, режимы запуска
2. `paths` — Где ресурсы и папка данных
3. `ui.main_window` — Окно, база проектов, настройки
4. `engine.locate` — Сборка / bpy / Blender 5.x / демо
5. `engine.client` — Запуск воркера, ждёт READY
6. `engine.worker` — Открывает shell.blend, скрывает лишние объекты
7. `ui.start_screen` — Стартовый экран

**Сборка**
1. `build.yml` — Пуш в GitHub — сборки Windows и macOS
2. `build_win.bat` — Или локально двойным щелчком
3. `pyproject + uv.lock` — uv sync --locked: точные версии
4. `tests.test_core` — Тесты
5. `kiborto.spec` — PyInstaller: два exe, bpy, модель, Info.plist
6. `main.py` — Внутри сборки: окно и воркер — один и тот же main.py

## Связи против слоёв

- `engine.fake_worker` импортирует настоящий `engine.worker` — демо-режим тянет код Blender-воркера
