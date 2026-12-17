# Бронирование номеров мини-отеля: рефакторинг легаси-сервиса (v1 → v2)

Экзаменационный проект по курсу «Качество кода и рефакторинг: стартовый уровень».
Сначала в репозиторий залита рабочая, но специально «грязная» версия v1 (один файл `app.py`),
потом она по шагам переделана в пакет `hotel_booking/` (v2) с сохранением поведения,
тестами и автоматической проверкой качества перед каждым коммитом.

## Что делает сервис

Веб-сервис на стандартной библиотеке Python (`http.server`) для мини-отеля «Тихая гавань»:

- форма брони: имя гостя, тип номера, дата заезда и выезда, завтрак, уровень лояльности, промокод;
- список броней с суммой, статусом и кнопкой «Отменить», выручка по активным броням;
- проверка занятости: у каждого типа номеров своё количество (стандарт — 3, комфорт — 2, люкс — 1, семейный — 1), брони пересекаются по датам, день выезда одного гостя может быть днём заезда другого;
- хранение в JSON-файле `bookings.json`;
- JSON API: `GET /api/bookings` и `GET /api/quote?...` (расчёт стоимости без создания брони).

![Страница сервиса после брони](docs/screenshots/booking_page.png)

Правила цены:

| Правило | Значение |
|---|---|
| Тариф за ночь | стандарт 15 000 ₸, комфорт 22 000 ₸, люкс 35 000 ₸, семейный 28 000 ₸ |
| Высокий сезон (июнь — август) | × 1.25 |
| Ночь с пятницы и субботы | × 1.15 |
| Долгое проживание | от 7 ночей −10%, от 14 ночей −15% (только на проживание) |
| Завтрак | 3 500 ₸ за ночь |
| Лояльность | серебро −5%, золото −10%, платина −15% |
| Промокоды | `WELCOME10` −10%, `WINTER5000` −5 000 ₸ при сумме от 30 000 ₸, `FREEBREAKFAST` — завтрак бесплатно |
| Ограничения | имя 2–60 символов, от 1 до 30 ночей |

## Версия v1 и её проблемы

v1 — первый коммит [`159f055`](https://github.com/AJKSLEGION123/hotel-booking-refactoring/commit/159f055a871792dbb9004ce5d2c631f65e6ac794),
тег [`v1`](https://github.com/AJKSLEGION123/hotel-booking-refactoring/tree/v1),
файл [`app.py`](https://github.com/AJKSLEGION123/hotel-booking-refactoring/blob/v1/app.py) (348 строк). Сервис работает, но в нём есть все 7 классических проблем:

| № | Проблема | Где в `app.py` (тег v1) |
|---|---|---|
| 1 | God-модуль и God-функции | весь сервис в одном файле на 348 строк; `quote` — строки 49–121 (73 строки), `make_booking` — 124–212 (89 строк) |
| 2 | Сложные ветвления `if/elif` | тип номера (58–68, 134–144), лояльность (110–115, 195–200), промокоды (116–119, 201–204); сложность radon 32 и 38 |
| 3 | Магические числа и строки | `15000`, `22000`, `35000`, `28000`, `1.25`, `1.15`, `0.85`, `0.9`, `3500`, `30000`, `{"standard": 3, ...}`, `"active"`, `"cancelled"` |
| 4 | Дублирование | из `quote` в `make_booking` скопированы проверка формы (строки 50–91 и 126–167) и расчёт цены (92–119 и 177–204) — 70 одинаковых строк |
| 5 | Опасные конструкции | `log_event(text, journal=[])` (16), `render_page(message, errors=[])` (215); голые `except:` (27, 71, 76, 147, 152, 325); `open()` без `with` (24, 36) |
| 6 | Нет типизации, старый синтаксис | ни одной аннотации; `%`-форматирование и `.format()`; неиспользуемые импорты `os`, `re`, `math` (2, 3, 5) и переменная `tmp` (331) |
| 7 | Нулевая тестируемость | глобальные `BOOKINGS` и `NEXT_ID`, логика внутри HTTP-обработчика, `print` вместо логов |

## Структура v2

```
hotel_booking/
├── __main__.py     точка входа: python -m hotel_booking --host --port --data
├── constants.py    RoomType, LoyaltyLevel, BookingStatus (StrEnum), тарифы, коэффициенты, лимиты
├── models.py       dataclass BookingRequest, PriceQuote, Booking
├── pricing.py      Стратегия для промокодов, словари вместо if/elif, расчёт цены
├── validation.py   разбор и проверка формы, ValidationError
├── repository.py   BookingRepository (Protocol) и JsonBookingRepository (with open)
├── service.py      BookingService: занятость, бронь, отмена, выручка — без HTTP и print
├── views.py        HTML-страница, экранирование ввода
└── web.py          тонкий HTTP-слой: маршруты через словарь
scripts/install_hooks.py   установка pre-commit хука
.github/workflows/ci-cd.yml   CI/CD в GitHub Actions
Dockerfile                 образ сервиса для запуска в контейнере
tests/                     характеризационные, E2E и модульные тесты
docs/metrics/              сырые выводы Ruff, Pylint, radon, mypy для v1 и v2
docs/quality_gate_demo.txt настоящий вывод хука, который блокирует грязные коммиты
```

Главные решения:

- **Стратегия (Strategy).** Каждый промокод — объект с методами `adjust_breakfast()` и `apply()`:
  `PercentDiscountPromo`, `FixedDiscountPromo`, `FreeBreakfastPromo`. Новый промокод — одна строка в словаре `PROMO_CODES`, `if/elif` не растёт.
- **Диспетчеризация через словарь.** Тариф (`NIGHTLY_RATES`), число номеров (`ROOMS_AVAILABLE`), скидка лояльности (`LOYALTY_DISCOUNTS`), надбавки за сезон и выходные (`NIGHT_SURCHARGES`), маршруты HTTP (`GET_ROUTES`, `POST_ROUTES`).
- **Слои.** `web.py` только разбирает запрос и вызывает `BookingService`; сервис получает хранилище через конструктор, поэтому в модульных тестах его заменяет хранилище в памяти.
- **Поведение сохранено.** Суммы считаются в том же порядке, что и в v1, вплоть до округления (`round()` по банковскому правилу: 50 312,5 → 50 312).
  Отличия от v1 только там, где v1 был ошибочным: имя гостя и параметры страницы экранируются (в v1 можно было вставить HTML),
  а повреждённый `bookings.json` вызывает `StorageError`, а не превращается молча в пустой список.

## Запуск

Нужен Python 3.12 или новее, сам сервис работает только на стандартной библиотеке.

```bash
python -m hotel_booking
python -m hotel_booking --port 8080 --data data/bookings.json
```

После запуска страница открывается по адресу http://127.0.0.1:8000.

В Docker (образ собирается из `Dockerfile`, брони хранятся в томе `/data`):

```bash
docker build -t hotel-booking .
docker run -d -p 8000:8000 -v hotel-data:/data hotel-booking
```

## Тесты

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest -q
```

149 тестов:

- **50 характеризационных** (`tests/test_characterization_*.py`) — написаны до рефакторинга против v1 через HTTP, сервер стартует отдельным процессом на свободном порту с временным `bookings.json`. После рефакторинга прошли без изменения ожиданий;
- **3 E2E на Playwright** (`tests/e2e/`) — бронь через форму, отмена кнопкой, ошибки формы;
- **96 модульных** (`tests/unit/`) — цены и граничные значения (6/7 и 13/14 ночей, порог 30 000 ₸, имя 2/60 символов, 30/31 ночь), некорректные данные через `pytest.raises`, сервис, хранилище, HTML, установщик хука.

## Проверки качества

```bash
python -m ruff check .
python -m ruff format --check .
python -m pylint hotel_booking scripts
python -m radon cc -s -a hotel_booking
python -m mypy hotel_booking tests scripts
```

Настройки — в `pyproject.toml`: Ruff с `target-version = "py312"`, правила `E, W, F, I, UP, B, SIM, C90, ANN`,
`max-complexity = 8`; Pylint (длина строки 100, имена `do_GET`/`do_POST` разрешены, docstring не требуются); mypy в режиме `strict`.

## Quality Gate: pre-commit хук

```bash
python scripts/install_hooks.py
```

Скрипт записывает `.git/hooks/pre-commit` (обычный `sh`-скрипт, его запускает и Git for Windows) и вставляет в него путь к текущему интерпретатору.
Хук по очереди запускает `python -m ruff check .`, `python -m ruff format --check .` и `python -m pytest -q`; если хоть одна команда упала, коммит отменяется.

Проверить вручную:

```bash
# 1. добавить в начало hotel_booking/pricing.py строку: import os
git add hotel_booking/pricing.py
git commit -m "test: dirty commit"        # хук остановит коммит на ruff check (F401)
git restore --staged --worktree hotel_booking/pricing.py
```

Настоящий вывод трёх заблокированных коммитов (лишний импорт, плохое форматирование, сломанная граница скидки) — в [`docs/quality_gate_demo.txt`](docs/quality_gate_demo.txt).

## CI/CD: GitHub Actions

Хук pre-commit работает только на компьютере, где его поставили, и обходится через `git commit --no-verify`.
Поэтому те же проверки повторяются на стороне GitHub в [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml).
Workflow запускается на каждый push и Pull Request в `main`, на теги `v*` и вручную (`workflow_dispatch`).

| Job | Что делает | Когда |
|---|---|---|
| `quality` (CI) | `ruff check`, `ruff format --check`, `mypy --strict`, `pylint`, отчёт сложности `radon` | всегда |
| `tests` (CI) | все 149 тестов pytest, включая E2E на Playwright в Chromium; отчёт JUnit сохраняется как артефакт | после `quality` |
| `docker` (CD) | собирает образ из `Dockerfile`, запускает контейнер и проверяет `GET /api/bookings` → 200; при push публикует образ в GitHub Container Registry (`ghcr.io/ajkslegion123/hotel-booking-refactoring`, теги `latest` и `sha-…`) | после `tests` |
| `release` (CD) | по тегу `vX.Y.Z` создаёт GitHub Release с архивом исходников и списком изменений | после `docker`, только для тега |

Каждый следующий job стартует только после успешного предыдущего (`needs`), поэтому образ не соберётся из кода, который не прошёл линтер или тесты.
В Pull Request образ собирается и проверяется, но не публикуется. Права токена минимальные: по умолчанию только чтение,
`packages: write` есть только у job `docker`, `contents: write` — только у `release`.

Образ: `python:3.12-slim`, внутрь копируется только пакет `hotel_booking` (тесты и документация отсекаются `.dockerignore`),
сервис работает не от root, а от пользователя `hotel`, у контейнера есть `HEALTHCHECK`.

Все шаги workflow проверены локально на Python 3.12: `actionlint` без замечаний, `ruff` и `mypy` — 0 ошибок,
Pylint 10.00/10, 149 тестов прошли, образ собирается (177 МБ), контейнер отвечает на `/api/bookings`, бронь создаётся через форму и сохраняется в томе после перезапуска.

## Метрики «Было (v1) / Стало (v2)»

Обе версии измерены одними и теми же настройками из `pyproject.toml`. v1 измерена до начала рефакторинга (PR #5), сырые выводы — в [`docs/metrics/`](docs/metrics).

| Метрика | Было (v1) | Стало (v2) |
|---|---|---|
| Замечания Ruff (`ruff check`) | 81 | 0 |
| `ruff format --check` | 1 файл нужно переформатировать | 28 файлов отформатированы |
| Предупреждения Pylint (все сообщения) | 58 (14 W, 8 R, 36 C) | 0 |
| Оценка Pylint | 8.12 / 10 | 10.00 / 10 |
| Максимальная цикломатическая сложность (radon cc) | 38, ранг E (`make_booking`) | 7, ранг B (`parse_booking_form`) |
| Средняя сложность (radon cc) | 8.0, ранг B | 1.91, ранг A |
| Индекс поддерживаемости (radon mi) | 6.26, ранг C | от 40.92 до 100, ранг A у всех модулей |
| Количество модулей | 1 | 10 (пакет `hotel_booking`) |
| Самая длинная функция | 89 строк (`make_booking`) | 24 строки (`booking_form`) |
| Количество тестов | 0 | 149 (96 модульных, 50 характеризационных, 3 E2E) |
| Аннотации типов | нет | везде, `mypy --strict`: 0 ошибок в 28 файлах |

## Процесс в GitHub

| Issue | Ветка | Pull Request |
|---|---|---|
| [#1 Страховочная сетка: характеризационные тесты v1 и E2E](https://github.com/AJKSLEGION123/hotel-booking-refactoring/issues/1) | `1-characterization-tests` | [#5](https://github.com/AJKSLEGION123/hotel-booking-refactoring/pull/5) |
| [#2 Разбить God-файл app.py](https://github.com/AJKSLEGION123/hotel-booking-refactoring/issues/2) | `2-decompose-god-module` | [#6](https://github.com/AJKSLEGION123/hotel-booking-refactoring/pull/6) |
| [#3 Модульные тесты pytest](https://github.com/AJKSLEGION123/hotel-booking-refactoring/issues/3) | `3-unit-tests` | [#7](https://github.com/AJKSLEGION123/hotel-booking-refactoring/pull/7) |
| [#4 Ruff, типы, pre-commit хук, метрики](https://github.com/AJKSLEGION123/hotel-booking-refactoring/issues/4) | `4-ruff-types-pre-commit` | [#8](https://github.com/AJKSLEGION123/hotel-booking-refactoring/pull/8) |
| [#9 CI/CD: GitHub Actions, Docker-образ и релиз](https://github.com/AJKSLEGION123/hotel-booking-refactoring/issues/9) | `9-ci-cd` | [#10](https://github.com/AJKSLEGION123/hotel-booking-refactoring/pull/10) |

Каждая задача сделана в своей ветке несколькими коммитами и влита в `main` через Pull Request с merge-коммитом.
