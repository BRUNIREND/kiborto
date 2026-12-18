# Kiborto — заметки для Claude

## Сначала карта, потом код

`docs/map/CODEMAP.md` — карта проекта: каждый модуль с назначением, классами и функциями (с номерами строк), импортами в обе стороны, связями при работе и сборке и ключевыми потоками (ввод замера → модель, выгрузка, запуск, сборка).

1. В начале работы обнови карту: `python scripts/dev/build_map.py` (stdlib, секунда) — она могла отстать от кода.
2. Прочитай `docs/map/CODEMAP.md` целиком. Не ищи зависимости grep'ом и не открывай модули «на всякий случай»: нужный файл и строку бери из карты и читай только этот кусок.
3. Поменял архитектуру (новый модуль, связь при работе, поток) — поправь описания в `scripts/dev/map_extras.json`, перезапусти скрипт и закоммить `docs/map/` вместе с правкой. Если скрипт пишет «устарело в map_extras.json» — исправь.

## Коротко о проекте

- Интерфейс PySide6 + PyVista, расчёт формы — Blender 5.2 (bpy) в отдельном процессе-воркере, протокол — бинарные кадры через stdin/stdout.
- Всё, что связывает поля врача с моделью Кости (`assets/shell.blend`), — в `app/config/params.json`, не в коде.
- Зависимости — uv (`pyproject.toml`, `uv.lock`). Тесты: `python -m pytest tests` (воркер тестируется на поддельном bpy).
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
