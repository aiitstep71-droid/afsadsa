# Шпаргалка по GitHub Issues, Pull Requests и защите

В локальном Git-репозитории уже создана история переходов от `v1` к `v2` через ветки и merge-коммиты:

- `main` (первый коммит, тег `v1.0`): исходный монолит `delivery_service.py` со всеми 7 проблемами.
- `feat/issue-1-architecture-v2` → PR #1: декомпозиция на модули, `dataclass`, паттерн Strategy, слой хранения.
- `feat/issue-2-tests` → PR #2: 12 модульных тестов `pytest` (27 кейсов).
- `feat/issue-3-quality-gate` → PR #3: `pyproject.toml`, `pre-commit` хук, `README.md`.

## Как залить в GitHub и оформить 3 Issues

1. Создайте пустой репозиторий на GitHub (например, `delivery-refactoring-service`).
2. Создайте 3 Issues с такими названиями:
   - **Issue #1:** `Refactor legacy monolith into clean modules with Strategy pattern`
   - **Issue #2:** `Add pytest unit tests covering boundaries, errors, and storage`
   - **Issue #3:** `Configure Ruff, pyproject.toml, pre-commit hook, and README metrics`
3. Отправьте ветки и тег `v1.0`:
   ```bash
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main --tags
   git push origin feat/issue-1-architecture-v2 feat/issue-2-tests feat/issue-3-quality-gate
   ```
4. При желании преподавателя видеть открытые/смерженные PR на самом GitHub можно заново открыть PR из веток или показать граф коммитов `git log --oneline --graph --decorate --all`.

## Короткие ответы для устной защиты (2 балла)

- **Почему Strategy, а не `if/elif`?** В `v1` добавление нового типа доставки требовало править гигантскую функцию на 128 строк с цикломатической сложностью 32 (и дубль в `estimate_quick_price`). В `v2` достаточно добавить класс-стратегию и одну строку в `STRATEGY_REGISTRY` — соблюдается Open/Closed Principle, максимальная сложность снизилась до 5.
- **Почему `InMemoryOrderStorage` и `JsonOrderStorage`?** Бизнес-логика (`DeliveryService`) не знает, где хранятся заказы (используется `Protocol`). В продакшене/CLI используется JSON с `with open`, а в тестах — память или `tmp_path`, без глобальных переменных.
- **Как гарантируется сохранение поведения?** Расчёт на 5 комбинациях (standard, express+urgent, courier+FIRST500, pickup, international>20kg+VIP20) дал одинаковые `total` и `eta_days` на `v1` и `v2`.
- **Как показать Quality Gate:** запустите `bash scripts/install_hooks.sh`, внесите `import os` (неиспользуемый импорт) в любой модуль в `src/delivery/`, сделайте `git add` + `git commit` и покажите, что хук прерывает коммит.
