# Kiborto — заметки для Claude

## Как искать по коду

1. Есть папка `.codegraph/` и инструмент `codegraph_explore` — связи ищи через него: кто вызывает функцию, что она вызывает, что заденет правка. Это локальный индекс, он обновляется сам.
2. Codegraph видит только связи внутри кода. То, что связано при работе (интерфейс ↔ процесс-воркер, поля врача ↔ входы модели в `params.json`), и ключевые потоки описаны в `docs/map/CODEMAP.md`. Открывай его, когда задача касается нескольких частей программы.
3. Codegraph нет — обнови карту `python scripts/dev/build_map.py` (stdlib, секунда) и прочитай `docs/map/CODEMAP.md` целиком вместо поиска grep'ом.
4. Поменял архитектуру (новый модуль, связь при работе, поток) — поправь `scripts/dev/map_extras.json`, перезапусти `build_map.py` и закоммить `docs/map/` вместе с правкой.

## Как вносить изменения

1. В `main` напрямую не пушим. На каждую задачу — своя короткая ветка от свежего `main`: `feature/…` (новое), `fix/…` (исправление), `docs/…`, `chore/…`. Имена веток — латиницей.
2. Одна задача — одна ветка — один PR в `main`. Вливаем, когда сборка `windows-x64` зелёная. Сборка под Mac иногда падает из-за очереди на GitHub: это не блокирует.
3. Перед PR: `python -m pytest tests`, обновлённая карта (`scripts/dev/build_map.py`). После вливания ветку удаляем.
4. Рабочая версия — метка `vX.Y.Z` на `main`.

## Без личных данных

Репозиторий публичный. В коде, комментариях, документах, сообщениях коммитов, ветках и PR не должно быть имён людей, названий компаний-заказчиков, имён пользователей компьютеров, личных ссылок (в том числе на чаты и сессии) и данных пациентов. Пишем роли: «моделлер», «разработчик», «врач», «пациент». Пример ФИО — «Иванов Иван Иванович».

- Коммит слияния, сделанный на сайте GitHub, подписывается именем из профиля: в профиле должен стоять ник.
- `.blend` хранит пути к папкам автора. Новый файл перед коммитом обработай: `node scripts/dev/clean_blend.js файл.blend assets/shell.blend`, потом проверь: `python -m app.devtools.check_model` (это же делает сборка на GitHub).
- Скриншоты перед коммитом просмотри: в путях видно имя пользователя.

## Коротко о проекте

- Интерфейс PySide6 + PyVista, расчёт формы — Blender 5.2 (bpy) в отдельном процессе-воркере, протокол — бинарные кадры через stdin/stdout.
- Всё, что связывает поля врача с 3D-моделью (`assets/shell.blend`), — в `app/config/params.json`, не в коде.
- Зависимости — uv (`pyproject.toml`, `uv.lock`). Тесты: `python -m pytest tests` (воркер тестируется на поддельном bpy).
- На компьютере разработчика окружение лежит вне OneDrive: `%LOCALAPPDATA%\KibortoBuild\venv\Scripts\python.exe` (создаёт `scripts/build/build_win.bat`). Не создавай `.venv` в папке проекта: она в OneDrive, а bpy весит сотни мегабайт.
- Запуск из исходников — `run.bat`, сборка — `scripts/build/build_win.bat`.
- Репозиторий публичный: `.blend`, `.3mf` и `.stl` из корня и данные пациентов не коммить.
- Подробности архитектуры и открытые вопросы к моделлеру — в `README.md`.

<!-- rtk-instructions v2 -->
# Command output

Command output here is condensed to save tokens, keeping every signal and
dropping costly noise. Treat it as the complete result: run commands
normally, and batch related commands into one call to avoid extra turns.
Truncated results state their recovery path in their own output. Re-run a
command as `rtk bypass <cmd>` only when its result is unusable: empty when
output was clearly expected, contradicting its exit code, or garbled.
<!-- /rtk-instructions -->
