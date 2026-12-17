# Сервис расчёта стоимости доставки — Рефакторинг легаси-сервиса

Экзаменационный проект по курсу «Рефакторинг легаси-сервиса» (Python, Ruff, pytest, Git / GitHub).

- **Исходная версия `v1`** зафиксирована в первом коммите ветки `main` и помечена тегом `v1.0` (`delivery_service.py`).
- **Финальная версия `v2`** декомпозирована на чистые модули в `src/delivery/`, покрыта модульными тестами (`tests/test_delivery.py`) и защищена Quality Gate (`pyproject.toml` + `.git/hooks/pre-commit`).

## Что было исправлено (проблемы v1 → решения v2)

1. **God-модуль и God-функция:** `delivery_service.py` (235 строк, `process_delivery_order` — 128 строк) разделён на 6 модулей: `models.py`, `strategies.py`, `storage.py`, `service.py`, `cli.py`, `__init__.py`.
2. **Сложные ветвления `if/elif/else`:** цепочка из 5 типов доставки и зон заменена на паттерн **Стратегия (Strategy)** с диспетчеризацией через словарь `STRATEGY_REGISTRY`.
3. **Магические числа и строки:** вынесены в типизированные константы (`VAT_RATE`, `URGENT_MULTIPLIER`, `MAX_WEIGHT_KG`) и `StrEnum` (`DeliveryType`, `DeliveryZone`, `OrderStatus`).
4. **Дублирование кода (DRY):** повторяющиеся блоки расчёта тарифов, страховки и скидок в `process_delivery_order` и `estimate_quick_price` объединены в `DeliveryService.calculate_price`.
5. **Опасные конструкции Python:** убраны изменяемый аргумент по умолчанию `items=[]`, голый `except:` и работа с файлами без `with`. Добавлен `JsonOrderStorage` с `with self.path.open(...)` и явной обработкой `json.JSONDecodeError`.
6. **Отсутствие типизации и устаревший синтаксис:** добавлены полные type hints, `dataclass(frozen=True, slots=True)`, f-строки вместо `%`/`.format()`, удалены неиспользуемые импорты и переменные.
7. **Нулевая тестируемость:** бизнес-логика полностью изолирована от `input()`, `print()` и глобальных переменных `ORDERS_DB`/`LAST_TOTAL`; хранилище передаётся через инъекцию зависимостей (`OrderStorage`).

## Метрики качества: Было (v1) / Стало (v2)

| Метрика | Было (`v1`) | Стало (`v2`) |
| :--- | :---: | :---: |
| Количество модулей (`src/`) | 1 (`delivery_service.py`) | 6 (`src/delivery/*.py`) |
| Максимальная цикломатическая сложность (McCabe / `radon`) | **E (32)** (`process_delivery_order`) | **A (5)** (`validate`, `list_all`) |
| Максимальная длина функции (строк) | 128 | 24 |
| Аннотации типов (type hints) | Нет (0%) | Полные |
| Предупреждения Ruff (`E, F, I, UP, B, SIM, C90`) | Проверьте локально командой ниже | 0 (ожидается после `ruff check .`) |
| Модульные тесты (`pytest`) | 0 | 12 тестовых функций (27 кейсов) |
| Поведение `v1` vs `v2` (паритет на 5 сценариях) | Базовый расчёт | 100% совпадение `total` и `eta_days` |

> Примечание: чтобы обновить точное число предупреждений `ruff` и рейтинг `radon` на своей машине:
> ```bash
> git checkout v1.0
> ruff check --config pyproject.toml delivery_service.py --statistics
> radon cc delivery_service.py -s
> git checkout main
> ruff check .
> radon cc src/ -s
> ```

## Структура проекта

```text
src/delivery/
  __init__.py      # Публичный интерфейс пакета
  models.py        # dataclass-модели, StrEnum, константы и валидация
  strategies.py    # Паттерн Strategy и словарь STRATEGY_REGISTRY
  storage.py       # OrderStorage Protocol, InMemoryOrderStorage, JsonOrderStorage
  service.py       # DeliveryService (чистая бизнес-логика без I/O)
  cli.py           # Точка входа CLI (input/print)
tests/
  test_delivery.py # 12 unit-тестов pytest (27 кейсов с parametrize)
scripts/
  pre-commit       # Хук Quality Gate (ruff check, ruff format --check, pytest)
  install_hooks.sh # Установка хука (Linux / macOS / Git Bash)
  install_hooks.ps1# Установка хука (Windows PowerShell)
pyproject.toml     # Конфигурация Ruff (E, F, I, UP, B, SIM, C90) и pytest
GITHUB_GUIDE.md    # Шпаргалка по GitHub Issues, PR и защите
```

## Установка и запуск

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install pytest ruff radon
```

Запуск сервиса:

```bash
PYTHONPATH=src python3 -m delivery.cli
```

Запуск проверок:

```bash
ruff check .
ruff format --check .
pytest
```

## Установка Quality Gate (`pre-commit` хук)

Linux / macOS / Git Bash:

```bash
bash scripts/install_hooks.sh
```

Windows PowerShell:

```powershell
.\scripts\install_hooks.ps1
```

## Проверка демонстрации блокировки «грязного» коммита (для защиты)

1. Добавьте в любой `.py` файл неиспользуемый импорт, например `import os`, и сдвиньте форматирование.
2. Выполните:
   ```bash
   git add src/delivery/service.py
   git commit -m "test: dirty commit"
   ```
3. Хук `.git/hooks/pre-commit` запустит `ruff check .` и **заблокирует коммит** с ошибкой `F401`.
4. Откатите изменение (`git checkout -- src/delivery/service.py`) и повторите проверку — коммит пройдёт.

## Issues
- Issues #1, #2, #3 completed via feature branches and merged into `main`.
