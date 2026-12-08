# Implementation Plan: Конвертация валют по курсам BNM

**Branch**: `001-bnm-currency-converter` | **Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-bnm-currency-converter/spec.md`

## Summary

CurrencyFlow — desktop-приложение на Python 3.11 и PySide6 для точной конвертации сумм по
официальным XML-курсам Национального банка Молдовы. Приложение разделяется на Domain,
Application, Infrastructure и Presentation слои. Сетевые операции выполняются асинхронно,
денежные расчёты используют Decimal, а корректный последний ответ сохраняется атомарно в JSON-кэш.

План охватывает архитектуру, UI-дизайн, получение и проверку курсов, кэширование,
тестирование и контроль качества для Windows 10/11.

## Technical Context

**Language/Version**: Python 3.11

**Primary Dependencies**: PySide6, requests, xml.etree.ElementTree, Decimal, pytest,
pytest-qt, pytest-cov, mutmut, Ruff

**Storage**: Локальный JSON-файл с атомарной записью

**Testing**: pytest, pytest-qt, pytest-cov и mutmut

**Target Platform**: Desktop, Windows 10 и Windows 11

**Project Type**: Desktop application

**Performance Goals**: Основная конвертация завершается менее чем за 30 секунд;
UI остаётся отзывчивым при сетевой операции

**Constraints**: Оффлайн-кэш не должен представляться как актуальный; отображение округляется только до 2 знаков
методом `ROUND_HALF_UP`; сетевые запросы используют таймаут подключения 3 секунды,
таймаут чтения 5 секунд и общий бюджет операции 30 секунд;
поиск предыдущих публикаций ограничен 14 календарными днями

**Scale/Scope**: Один пользовательский рабочий стол, набор валют BNM,
один локальный кэш-контейнер и один главный экран

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- Architecture gate: проходит; Domain не зависит от PySide6, HTTP или файловой системы.
- UI gate: проходит; планирует отдельную дизайн-систему и agent-assisted визуальную проверку.
- Reliability gate: проходит; сетевые и кэш-сценарии являются явными контрактами.
- Precision gate: проходит; Decimal и формула с нормализованным курсом определены.
- Testing gate: проходит; планирует unit, integration, UI, mutation и quality commands.
- Spec gate: проходит; реализация начинается только после утверждённых specification artifacts.
- Version-control gate: проходит; implementation, tests и report планируются в отдельных ветках.
- Documentation gate: проходит; отклонения и результаты фиксируются в REPORT.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-bnm-currency-converter/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── bnm-rates.md
└── tasks.md                         # создаётся позже командой /speckit-tasks
```

### Source Code (repository root)

```text
src/
├── domain/
│   ├── models.py
│   ├── conversion.py
│   ├── validation.py
│   └── protocols.py
├── application/
│   ├── convert_currency.py
│   ├── refresh_rates.py
│   ├── load_cached_rates.py
│   └── dtos.py
├── infrastructure/
│   ├── bnm_http_client.py
│   ├── bnm_xml_parser.py
│   ├── json_rate_cache.py
│   └── clock.py
└── presentation/
    ├── main_window.py
    ├── widgets/
    ├── view_models/
    ├── workers/
    ├── resources/
    │   └── icons/
    └── styles/
        ├── app.qss
        └── tokens.py

tests/
├── unit/
├── integration/
├── ui/
└── fixtures/
    └── bnm/
```

**Structure Decision**: Выбрана модульная desktop-структура с четырьмя логическими слоями.
Presentation зависит от Application через данные и callbacks, Application зависит только от Domain
протоколов и моделей, Infrastructure реализует эти протоколы. Сетевая работа запускается фоновым worker,
результат передаётся в Qt UI через сигналы.

## Architecture

### Domain

- Содержит неизменяемые модели валюты, курса, пары конвертации и кэша.
- Реализует валидацию положительной денежной суммы.
- Реализует нормализованный курс как `Value / Nominal`.
- Реализует `amount × source_rate / target_rate`.
- Использует внутренний контекст `Decimal` с точностью 50 значащих цифр.
- Преобразует числовые значения из строк непосредственно в `Decimal`, не используя float.
- Не округляет нормализованные курсы и промежуточные результаты; применяет `ROUND_HALF_UP`
  только к итоговому отображению до двух знаков.
- При одинаковых валютах возвращает исходную сумму без пересчёта.
- Не зависит от PySide6, requests, XML или файловой системы.

### Application

- Координирует сценарии конвертации, обновления курсов и загрузки кэша.
- Определяет сценарии ошибки и состояния актуальности.
- Использует Protocol-интерфейсы для HTTP-источника, XML-парсера, часов и кэша.
- Возвращает DTO для Presentation и не зависит от Qt-компонентов.

### Infrastructure

- requests получает XML по официальному эндпоинту BNM с ограниченным таймаутом.
- xml.etree.ElementTree разбирает Currency, CharCode, Nominal и Value.
- JSON-хранилище валидирует и атомарно записывает проверенный набор курсов.
- Кэш восстанавливается после перезапуска и считается неактуальным при повреждении.

### Presentation

- PySide6 содержит главное окно, виджеты, view-models и фоновые Qt workers.
- QSS и токены стилей задают палитру и типографику.
- SVG-файлы размещаются отдельно.
- UI не содержит правил конвертации или XML-кэша.
- Специализированные UI/UX Agent Skills применяются на этапе реализации и отдельной визуальной проверки.

## UI Design Plan

- Основной фон: `#101620`; фон карточек: `#1C2533`.
- Акцент: `#5EEAD4`; основной текст: `#F1F5F9`; вторичный текст: `#94A3B8`.
- Компоненты используют единые радиусы, отступы, размеры шрифта и длительности анимаций.
- Денежная сумма и результат имеют крупнейшую и контрастную типографику.
- Выпадающие списки поддерживают поиск по коду и русскому названию.
- Флаги используются только при однозначном сопоставлении.
- Hover, focus, pressed и disabled имеют явные различимые состояния.
- Loading, connection и freshness отображаются отдельными индикаторами.
- Ошибки показываются встроенным информационным баннером или карточкой.
- Размеры окна адаптируются минимальной шириной и перестраиваемыми блоками.
- Масштабирование Windows учитывается типографикой и DPI-aware виджетами.

## Rate Refresh Plan

- Для запрошенного дня выполнить официальный XML-запрос BNM с таймаутом подключения 3 секунды
  и таймаутом чтения 5 секунд.
- Проверить HTTP-код, непустой ответ, корректный XML, дату и числовые значения.
- Нормализовать курс как `Value / Nominal`; MDL всегда использовать курс `1`.
- При сетевой ошибке не выполнять запросы за все предыдущие даты; предложить доступный кэш.
- При отсутствии опубликованного курса последовательно проверить не более 14 предшествующих календарных дней.
- Общий бюджет одной операции получения курсов составляет 30 секунд.
- Различать отсутствие курса, сетевую ошибку и повреждённый ответ.
- Сохранить рабочий кэш только после успешной полной или допустимой проверки набора.

## Cache Plan

- Кэш хранит schema version, фактическую дату курса, источник, дату получения и нормализованные валюты.
- Запись выполняется через временный файл и атомарную замену целевого файла.
- Чтение проверяет версию, обязательные поля, Decimal-значения, дату и целостность набора.
- Повреждённый кэш возвращает явное состояние отсутствия рабочей записи.
- Ошибка сети не заменяет рабочий кэш.

## Testing Plan

- Unit: Domain-модели, валидация, Decimal-конвертация, нормализация номинала, состояния курсов.
- Integration: HTTP-заглушки с parser и cache, поиск предыдущих дат, восстановление кэша.
- UI: pytest-qt проверяет ввод, disabled-состояния, swap, поиск, loading и ошибки.
- Mutation: mutmut покрывает конвертацию, валидацию, разбор курса и кэш-критические ветви.
- Coverage: pytest-cov измеряет Domain и Application с line и branch report.
- Static: Ruff проверяет исходный код и тесты.
- Fixtures: фиксированные XML-файлы и JSON-кэш обеспечивают независимость от внешнего API.

Целевые gates:

- pytest проходит без отказов.
- покрытие строк и ветвей бизнес-логики — не ниже 90% и 85%.
- Mutation Score — не ниже 80%.
- Ruff завершает анализ без ошибок.

## Delivery Stages

1. Preparation: specification and research branch/phase complete.
2. Implementation: application branch with modular source implementation.
3. Testing: dedicated testing branch with UI and mutation test runs.
4. Reporting: separate report phase updates `REPORT.md` with runs, mutations and deviations.
5. Integration: merges into main occur only through Pull Request after all gates.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None identified | — | Четыре слоя необходимы для разделения UI, application, infrastructure и domain |

## Post-Design Constitution Re-check

*GATE: Must pass after Phase 1 design.*

- SOLID и Dependency Injection сохранены через Domain Protocols и составные Application-сценарии.
- Бизнес-логика не получена из Qt или инфраструктурных типов.
- UI-дизайн имеет централизованную палитру, QSS-токены и отдельную визуальную проверку.
- Надёжность охватывает сеть, пустые ответы, XML-ошибки, fallback, повреждённый кэш и восстановление.
- Денежные расчёты используют Decimal и округление только в представлении.
- Unit, integration, UI, coverage, mutation и Ruff входят в план quality gates.
- Markdown-спецификации остаются источником решений до наступления implementation tasks.
