# Tasks: Конвертация валют по курсам BNM

**Input**: Design documents from `/specs/001-bnm-currency-converter/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/bnm-rates.md,
quickstart.md

**Organization**: Tasks are grouped by user story and implementation stage. Test tasks are
included because they are explicitly required by the specification and constitution.

**Git branch policy**:
- `specs/currencyflow-spec` — approved specification artifacts.
- `feature/currencyflow-app` — application implementation.
- `test/currencyflow-tests` — automated and mutation testing.
- `docs/currencyflow-report` — README, REPORT and final documentation.
- Merge to main only through Pull Request after all gates.

## Format: `[ID] [P?] [Story] Description`

- **[P]** means the task can run in parallel with other tasks in the same ready set.
- **[Story]** identifies tasks that implement a specific user story.
- Setup, foundation, validation, testing and documentation tasks without a story label are cross-cutting.
- Every task includes target path, dependencies and completion criteria in its description.

## Traceability

- US1: FR-001-FR-005, FR-008-FR-017, FR-027-FR-030, SC-001-SC-003
- US2: FR-005-FR-007, FR-027-FR-031
- US3: FR-018-FR-026, FR-032, SC-004-SC-006
- US4: FR-003-FR-004, FR-024-FR-025, FR-033
- US5: FR-028-FR-035, SC-008

## Этап 1: Подготовка проекта

**Purpose**: Prepare the repository and development environment before application work.

- [ ] T001 Create source and test directory structure from plan.md in `src/`, `tests/`,
  and `specs/001-bnm-currency-converter/`; dependency: none; completion: all planned
  directories and package entry points exist.
- [ ] T002 Create Python 3.11 project manifest and editable package configuration in
  `pyproject.toml`; dependency: T001; completion: package metadata and build/install
  configuration work on Windows.
- [ ] T003 Add runtime dependencies PySide6 and requests to `pyproject.toml`;
  dependencies: T002; completion: a clean Python 3.11 environment can install runtime dependencies.
- [ ] T004 Add pytest, pytest-qt, pytest-cov, mutmut and Ruff development dependencies
  to `pyproject.toml`; dependencies: T002; completion: all quality tools can be resolved
  and installed.
- [ ] T005 Configure pytest paths, options, coverage sources and Qt test settings in
  `pyproject.toml` and `pytest.ini`; dependency: T004; completion:
  `pytest --collect-only` discovers the intended test roots.
- [ ] T006 Configure Ruff rules and format settings in `pyproject.toml`;
  dependency: T004; completion: `ruff check` and `ruff format --check` accept the configured codebase.
- [ ] T007 Configure mutation scope and exclusions for mutmut in `pyproject.toml`
  or `mutmut_config.py`; dependencies: T004; completion: only Domain/Application critical
  business logic is in mutation scope.
- [ ] T008 [P] Prepare SVG resource placeholders and resource index for currency and action
  icons in `src/presentation/resources/icons/`; dependency: T001; completion: resource
  directory and an intentional icon manifest exist without application behavior.
- [ ] T009 [P] Prepare UI visual tokens for palette, spacing, typography and radii in
  `src/presentation/styles/tokens.py`; dependency: T001; completion: tokens include
  `#101620`, `#1C2533`, `#5EEAD4`, `#F1F5F9` and `#94A3B8`.
- [ ] T010 [P] Add the reusable base QSS stylesheet in
  `src/presentation/styles/app.qss`; dependencies: T001, T009; completion: stylesheet
  defines card, input, button, hover, focus, pressed and disabled surfaces.
- [ ] T011 Create documented environment setup commands in
  `specs/001-bnm-currency-converter/quickstart.md`; dependencies: T002-T007;
  completion: Windows and optional WSL2 commands are reproducible.

**Checkpoint**: Project structure, dependencies and quality-tool configuration are ready.

## Этап 2: Архитектура и бизнес-логика

**Purpose**: Implement framework-independent models and conversion rules.

- [ ] T012 [P] Implement `Currency.code`, `Currency.name_ru`, `Currency.nominal`,
  `Currency.is_mdl` and `Currency.flag_key` in `src/domain/models.py`;
  dependency: T001; data-model citation: `data-model.md Currency.code`,
  `data-model.md Currency.name_ru`, `data-model.md Currency.nominal`,
  `data-model.md Currency.is_mdl`, `data-model.md Currency.flag_key`;
  completion: all canonical fields are type-safe and validated.
- [ ] T013 [P] Implement `CurrencyRate.currency_code`, `CurrencyRate.nominal`,
  `CurrencyRate.normalized_rate` and `CurrencyRate.publication_date` in
  `src/domain/models.py`; dependency: T001; data-model citation:
  `data-model.md CurrencyRate.currency_code`, `data-model.md CurrencyRate.nominal`,
  `data-model.md CurrencyRate.normalized_rate`,
  `data-model.md CurrencyRate.publication_date`; completion: positive Decimal and valid date invariants hold.
- [ ] T014 [P] Implement `RateSnapshot`, `ConversionRequest` and `ConversionResult`
  in `src/domain/models.py`; dependencies: T012-T013; data-model citation:
  `data-model.md RateSnapshot.source`, `data-model.md RateSnapshot.fetched_at`,
  `data-model.md RateSnapshot.publication_date`, `data-model.md RateSnapshot.is_current`,
  `data-model.md RateSnapshot.currencies`, `data-model.md ConversionRequest.amount`,
  `data-model.md ConversionRequest.source_code`, `data-model.md ConversionRequest.target_code`,
  `data-model.md ConversionResult.exact_amount`, `data-model.md ConversionResult.display_amount`,
  `data-model.md ConversionResult.source_rate`, `data-model.md ConversionResult.target_rate`,
  `data-model.md ConversionResult.publication_date`, `data-model.md ConversionResult.is_current`;
  completion: fields enforce positive/finite/rate/date constraints.
- [ ] T015 [P] Implement `CacheEnvelope.schema_version`, `CacheEnvelope.source`,
  `CacheEnvelope.publication_date`, `CacheEnvelope.fetched_at` and `CacheEnvelope.rates`
  in `src/domain/models.py`; dependency: T013; data-model citation:
  `data-model.md CacheEnvelope.schema_version`, `data-model.md CacheEnvelope.source`,
  `data-model.md CacheEnvelope.publication_date`, `data-model.md CacheEnvelope.fetched_at`,
  `data-model.md CacheEnvelope.rates`; completion: cache envelope can represent only valid snapshots.
- [ ] T016 Define specialized Protocol abstractions for rates source, XML parser, cache,
  clock and logging in `src/domain/protocols.py`; dependencies: T012-T015;
  completion: Domain has no imports from PySide6, requests or the filesystem.
- [ ] T017 [US1] Implement positive Decimal amount parsing for 0.01-999999999.99 with at most
  2 fractional digits and support for `.` and `,`, while rejecting empty, zero, negative,
  Infinity, NaN, scientific notation and mixed formats in
  `src/domain/validation.py`; dependencies: T014; traceability: FR-001-FR-003,
  US1 acceptance 3; completion: a parameterized validation matrix is executable.
- [ ] T018 [US1] Implement normalized BNM rate calculation `Value / Nominal` and MDL rate `1`
  in `src/domain/conversion.py`; dependencies: T013, T016; traceability:
  FR-013, FR-018-FR-019; completion: nominals are applied consistently.
- [ ] T019 [US1] Implement direct foreign-to-MDL, reverse MDL-to-foreign and cross-foreign
  Decimal conversion in `src/domain/conversion.py`; dependencies: T017-T018;
  traceability: FR-014-FR-017, US1, SC-002; completion:
  `amount × source_rate / target_rate` produces exact Decimal results.
- [ ] T020 [US1] Implement display rounding to two decimal places only at presentation boundary
  in `src/domain/conversion.py`; dependencies: T019; traceability: FR-008,
  FR-017, SC-002; completion: exact calculation remains unchanged until display rounding.
- [ ] T021 [P] Implement error/result types and source-state transitions
  (`Idle`, `Loading`, `Ready`, `CacheAvailable`, `Error`) in
  `src/application/dtos.py`; dependencies: T014-T016; data-model citation:
  `data-model.md State transitions`; completion: all documented transitions are represented.
- [ ] T022 [US1] Implement application conversion use case through injected Domain and rate
  abstractions in `src/application/convert_currency.py`; dependencies:
  T016-T020, T021; traceability: US1, US4, FR-004-FR-005, FR-014-FR-017;
  completion: use case can run without Qt or infrastructure types.
- [ ] T023 Add Dependency Injection composition for application services and UI in
  `src/application/container.py` or an equivalent small composition module;
  dependencies: T022; NFR traceability: NFR-001-NFR-004;
  completion: concrete implementations are selected only at composition root.

**Checkpoint**: Domain and Application business logic are framework-independent and ready
for infrastructure implementations.

## Этап 3: Инфраструктура

**Purpose**: Integrate BNM HTTP/XML data and persistent cache.

- [x] T024 [P] [US3] Implement requests client with 3-second connect timeout,
  5-second read timeout and 30-second operation budget for the BNM XML endpoint contract
  in `src/infrastructure/bnm_http_client.py`; dependencies: T016, T023;
  contract citation: `contracts/bnm-rates.md Endpoint and Request behavior`;
  completion: request date format and typed failures are correct; configured connect/read timeout
  components stay within the remaining operation budget.
- [ ] T025 [P] [US3] Implement ElementTree parsing and validation for code, `Nominal`, `Value`
  and publication date in `src/infrastructure/bnm_xml_parser.py`;
  dependencies: T016, T024; contract citation:
  `contracts/bnm-rates.md XML validation contract`;
  completion: malformed, empty and partial XML fail explicitly.
- [ ] T026 [US3] Implement normalized rate extraction and duplicate/missing currency handling
  in `src/infrastructure/bnm_xml_parser.py`; dependencies: T018, T025;
  data-model/contract citation: `data-model.md CurrencyRate.currency_code`,
  `data-model.md CurrencyRate.nominal`, `data-model.md CurrencyRate.normalized_rate`,
  `data-model.md CurrencyRate.publication_date` and
  `contracts/bnm-rates.md Rate normalization contract`;
  completion: every returned foreign currency has positive Decimal normalized rate.
- [ ] T027 [US1] Implement MDL special rate in parsed snapshot generation in
  `src/infrastructure/bnm_xml_parser.py`; dependencies: T026;
  traceability: FR-013-FR-015; completion: MDL normalized rate equals Decimal("1").
- [ ] T028 [US3] Implement bounded sequential search across at most 14 previous calendar days in
  `src/application/refresh_rates.py`; dependencies: T024-T027;
  traceability: FR-020, US3, SC-006; completion: first valid prior publication is
  returned and fallback limit/freshness are exposed; network errors skip fallback and offer cache.
- [ ] T029 [US3] Implement distinction among no published course, network error and invalid response
  in `src/application/refresh_rates.py`; dependencies: T024-T028;
  traceability: US3, FR-022-FR-024; completion: each outcome maps to a distinct user state.
- [ ] T030 [US3] Implement validated JSON cache reader and restart restoration in
  `src/infrastructure/json_rate_cache.py`; dependencies: T015, T023;
  data-model citation: `data-model.md CacheEnvelope.schema_version`,
  `data-model.md CacheEnvelope.source`, `data-model.md CacheEnvelope.publication_date`,
  `data-model.md CacheEnvelope.fetched_at`, `data-model.md CacheEnvelope.rates`;
  completion: schema, source, date, Decimal rates and required values are validated.
- [ ] T031 [US3] Implement atomic JSON cache writer using temporary file plus replacement in
  `src/infrastructure/json_rate_cache.py`; dependencies: T030;
  traceability: FR-023-FR-025, US3; completion: interruption cannot leave a partial
  working cache.
- [ ] T032 [US4] Implement damaged-cache detection and explicit no-cache state in
  `src/infrastructure/json_rate_cache.py`; dependencies: T030-T031;
  traceability: FR-025, US4; completion: corrupt data is never used for conversion.
- [ ] T033 [US3] Implement cache-only fallback and stale-data confirmation flow in
  `src/application/load_cached_rates.py`; dependencies: T030-T032;
  traceability: FR-021-FR-023, US3 acceptance 3; completion:
  cache date is always shown and stale cache is never presented as current.
- [ ] T034 [US3] Implement rate refresh application use case coordinating source, fallback,
  cache and source-state DTO in `src/application/refresh_rates.py`;
  dependencies: T028-T033; traceability: US3, FR-018-FR-026;
  completion: successful validated response is the only data that overwrites cache.

**Checkpoint**: BNM retrieval, fallback and cache behavior are available behind Protocols.

## Этап 4: Графический интерфейс

**Purpose**: Create and visually verify the professional PySide6 interface.

- [ ] T035 On implementation branch `feature/currencyflow-app`, connect a compatible
  UI/UX Agent Skill for desktop finance visual planning and implementation;
  dependencies: T008-T010; completion: skill selection and constraints are recorded
  in implementation notes.
- [ ] T036 [P] [US2] Create reusable currency selector with code/name search in
  `src/presentation/widgets/currency_selector.py`; dependencies: T012, T022;
  traceability: FR-005-FR-006, US2; completion: code and Russian name search work independently.
- [ ] T037 [P] [US1] Create amount and result money display widgets in
  `src/presentation/widgets/money_display.py`; dependencies: T020, T022;
  traceability: FR-008, FR-030; completion: amount/result remain visually dominant and readable.
- [ ] T038 [P] [US2] Create swap, refresh and disabled-state action widgets in
  `src/presentation/widgets/actions.py`; dependencies: T022, T023;
  traceability: FR-007, FR-011, FR-029; completion: hover/focus/pressed/disabled states are distinct.
- [ ] T039 [P] [US3] Create loading, connection and freshness status indicators in
  `src/presentation/widgets/status_indicators.py`; dependencies: T021, T034;
  traceability: FR-012, FR-032; completion: loading and stale/current states are clearly visible.
- [ ] T040 [P] [US4] Create non-blocking notification components for invalid input, network,
  cache and XML errors in `src/presentation/widgets/notification.py`;
  dependencies: T021, T029, T032-T033; traceability: FR-033, US4;
  completion: errors use accessible in-app notification and do not terminate app.
- [ ] T041 Create view models for amount, currency pair, conversion result and source state
  in `src/presentation/view_models/`; dependencies: T022, T034;
  traceability: US1-US4; completion: UI depends on DTO/view models, not Domain protocols.
- [ ] T042 Implement Qt background worker for HTTP refresh and fallback lookup in
  `src/presentation/workers/rate_refresh_worker.py`; dependencies: T034;
  traceability: FR-026, US3, NFR; completion: network work never executes in GUI thread.
- [ ] T043 Wire worker completion and failure signals safely to GUI widgets in
  `src/presentation/main_window.py`; dependencies: T039-T042;
  traceability: FR-026, FR-032-FR-033; completion: UI updates occur on Qt main thread and remain responsive.
- [ ] T044 [US5] Build the main desktop window and layout with cards, spacing and responsive
  scaling in `src/presentation/main_window.py`; dependencies: T036-T043;
  traceability: FR-027-FR-030, FR-035, US5; completion: window meets professional design
  and no standard unstyled Qt appearance remains.
- [ ] T045 Apply centralized QSS, SVG resources and state styles in
  `src/presentation/styles/app.qss` and `src/presentation/resources/icons/`;
  dependencies: T008-T010, T044; traceability: FR-028-FR-029, FR-034-FR-035;
  completion: design tokens drive all core components.
- [x] T046 [US2] Implement swap-direction behavior preserving the amount, invalidating any
  previous result, and waiting for explicit conversion in
  `src/presentation/view_models/converter_view_model.py` and
  `src/presentation/main_window.py`; dependencies: T041-T044;
  traceability: FR-007, US2 acceptance 3; completion: source/target swap preserves the amount
  and correct pair, clears the previous result, and waits for the explicit Convert action.
- [x] T047 [US4] Implement disabled conversion state and inline validation feedback in
  `src/presentation/view_models/converter_view_model.py`,
  `src/presentation/main_window.py` and widgets; dependencies: T017, T041;
  traceability: FR-001-FR-004, FR-007, US1 acceptance 1, US4 acceptance 1; completion:
  invalid amounts keep Convert disabled, parameter changes update validation and availability
  without calculating, and any prior result is cleared until explicit conversion.
- [ ] T048 [US3] Implement stale/current cache confirmation and date/source presentation in
  `src/presentation/main_window.py`; dependencies: T033, T043;
  traceability: FR-010, FR-019-FR-021, US3; completion:
  stale cache data is visibly dated and requires no silent misrepresentation.
- [ ] T049 [US3] Implement fallback and explicit source/date status after refresh in
  `src/presentation/main_window.py`; dependencies: T028-T029, T043;
  traceability: FR-020, US3 acceptance 2, SC-006; completion:
  last published date and no-current-day status are visible.
- [ ] T050 Run the application, visually inspect normal, loading, error, stale and reduced
  window states, and fix defects in `src/presentation/`; dependencies: T035-T049;
  traceability: US5, FR-028-FR-035; completion: no clipping, overlap or standard
  unstyled Qt window remains and visual findings are recorded.

**Checkpoint**: Independent P1/P2 UI flows exist and are visually validated.

## Этап 5: Проверка реализации

**Purpose**: Perform manual and architecture compliance review before tests and mutation branches.

- [ ] T051 Perform manual FR/NFR acceptance walkthrough against spec.md and record
  pass/fail evidence in `REPORT.md`; dependencies: T050;
  traceability: FR-001-FR-036, NFR-001-NFR-012;
  completion: every requirement has an evidence item or assigned defect.
- [ ] T052 Review SOLID responsibilities and Dependency Injection across Domain,
  Application, Infrastructure and Presentation; dependencies: T050;
  traceability: NFR-001-NFR-004;
  completion: each layer boundary and abstraction is documented and no violation remains.
- [ ] T053 Review imports and runtime dependencies for layer inversion in `src/`;
  dependencies: T052; completion: Domain has no Presentation/Infrastructure imports
  and Infrastructure implements Domain Protocols.
- [ ] T054 Compare implementation behavior with spec acceptance scenarios and edge cases;
  dependencies: T051; completion: differences are fixed or added to REPORT.md
  with explicit disposition.
- [ ] T055 Fix defects found during manual/spec review in the implementation branch;
  dependencies: T051-T054; completion: re-run relevant manual checks and record exact fixes.

**Checkpoint**: Implementation branch passes manual and architecture compliance review.

## Этап 6: Автоматизированное тестирование

**Purpose**: Create independent unit, integration and UI test suites.
Implementation and tests remain on separate Git branches.

- [x] T056 [US3] Create on branch `feature/testing` deterministic XML fixtures for
  valid, empty, malformed and missing-currency responses in `tests/fixtures/bnm/`;
  dependencies: T025-T029; traceability: US3-US4, FR-018-FR-025;
  completion: fixtures are offline and cover positive and negative source cases.
- [x] T057 [P] [US2] Create parameterized unit tests for exact `data-model.md`
  fields `Currency.code`, `Currency.name_ru`, `Currency.nominal`, `Currency.is_mdl`
  and `Currency.flag_key` in `tests/unit/test_domain_models.py`;
  dependencies: T012-T017, T056; traceability: data-model.md Currency;
  completion: valid/invalid metadata constraints are exercised.
- [x] T058 [P] [US4] Create parameterized unit tests for
  `ConversionRequest.amount`, `ConversionRequest.source_code` and
  `ConversionRequest.target_code` in `tests/unit/test_domain_models.py` and
  `tests/unit/test_validation.py`; dependencies: T014, T017, T056;
  traceability: FR-001-FR-004, US4; completion: positive, invalid and boundary
  amount/code cases are exercised.
- [x] T059 [P] [US1] Create direct, reverse and cross-conversion unit tests in
  `tests/unit/test_conversion.py`; dependencies: T018-T020;
  traceability: FR-014-FR-017, US1, SC-002;
  completion: 50-significant-digit Decimal exact results, string-only parsing,
  no intermediate fixed-place rounding, ROUND_HALF_UP display round-offs and fixtures match;
  same-currency cases preserve the source amount.
- [x] T060 [P] [US1] Create normalized nominal and MDL unit tests in
  `tests/unit/test_conversion.py`; dependencies: T018-T020;
  traceability: FR-013-FR-015;
  completion: currencies with nominal values are normalized correctly.
- [x] T061 [P] [US3] Create JSON cache unit tests for
  `CacheEnvelope.schema_version`, `CacheEnvelope.source`,
  `CacheEnvelope.publication_date`, `CacheEnvelope.fetched_at` and
  `CacheEnvelope.rates` in `tests/unit/test_json_rate_cache.py`;
  dependencies: T030-T033; traceability: data-model.md CacheEnvelope;
  completion: exact Decimal round trips and damaged envelopes are distinguished.
- [x] T062 [P] [US3] Create HTTP mock and XML parser integration tests in
  `tests/integration/test_bnm_source.py`; dependencies: T024-T029, T056;
  contract citation: `contracts/bnm-rates.md`;
  completion: network, malformed XML and no-publication outcomes are isolated from real API.
- [x] T063 [P] [US3] Create cache integration tests for persistence, restart and corruption
  in `tests/integration/test_refresh_and_cache.py`; dependencies: T030-T034;
  completion: persisted rates survive a new cache instance and corrupted cache is rejected offline.
- [x] T064 [P] [US3] Create fallback integration tests for previous-calendar-day search
  in `tests/integration/test_refresh_and_cache.py` and
  `tests/unit/test_refresh_rates.py`; dependencies: T028-T029, T056;
  traceability: FR-020, US3, SC-006;
  completion: bounded first-valid fallback and exhausted fallback are covered.
- [x] T065 [P] [US4] Create pytest-qt tests for amount validation and disabled conversion
  in `tests/ui/test_converter_window.py`; dependencies: T047;
  traceability: FR-003-FR-004, US4; completion:
  UI rejects invalid values and exposes inline feedback.
- [x] T066 [P] [US2] Create pytest-qt tests for search, currency selection and swap behavior
  in `tests/ui/test_currency_selector.py` and
  `tests/ui/test_converter_window.py`; dependencies: T036-T038, T046;
  traceability: FR-005-FR-007, US2; completion:
  code/name search and direction swap pass isolated UI flows.
- [x] T067 [P] [US3] Create pytest-qt tests for loading, refresh, stale/current and offline states
  in `tests/ui/test_converter_window.py`; dependencies: T039-T043, T048-T049;
  traceability: FR-020-FR-026, FR-032-FR-033, US3;
  completion: SC-004 was exercised in 20 deterministic simulated-outage refreshes;
  every GUI response completed within 1 second and the event-loop timer remained responsive.
- [x] T068 [P] [US5] Create pytest-qt tests for responsive window, clipping and core control
  visibility in `tests/ui/test_converter_window.py`; dependencies: T044-T045;
  traceability: FR-035, US5, SC-008;
  completion: all 20 controlled primary-conversion cases succeeded on the first attempt;
  supported window sizes retain the primary controls.
- [x] T069 Run pytest unit and integration suite and fix failed tests in
  `tests/unit/` and `tests/integration/`; dependencies: T057-T064;
  completion: all 206 unit and integration tests passed.
- [x] T070 Run pytest-qt UI suite and fix failed tests in `tests/ui/`;
  dependencies: T065-T068; completion: all 40 automated UI tests passed on Windows.
- [x] T071 Measure line and branch coverage for Domain/Application in
  `tests/unit/`, `tests/integration/`; dependencies: T069-T070;
  traceability: NFR-007-NFR-008, SC-007;
  completion: 98.08% statement coverage (97.47% coverage.py total) and 95.00% branch
  coverage were measured, exceeding the 90%/85% thresholds.
- [x] T072 [P] Add edge-case tests for large/small amounts, same currencies and cache
  corruption in `tests/unit/` and `tests/integration/`; dependencies: T069-T071;
  traceability: Edge Cases, FR-017, FR-025;
  completion: named boundary scenarios have deterministic exact outcomes for
  0.01, 999999999.99, 2-fractional-digit limits, ROUND_HALF_UP ties and same-currency preservation.
- [x] T073 Run Ruff and fix static-analysis findings in `src/` and `tests/`;
  dependencies: T069-T072; traceability: NFR-012;
  completion: `ruff check` and `ruff format --check` report no errors.

**Checkpoint**: Automated test suite passes with required coverage and static analysis.

Mutation testing was skipped at the user's request; T074-T081 remain incomplete, and no
Mutation Score is reported.

## Этап 7: Мутационное тестирование

**Purpose**: Establish mutation quality for critical business logic.

- [ ] T074 Install and configure mutmut on Python 3.11 in `pyproject.toml`
  and a dedicated branch configuration file; dependencies: T007, T069;
  traceability: NFR-006-NFR-009;
  completion: mutation scope loads and command is reproducible.
- [ ] T075 Prepare native-Windows mutmut execution and fallback WSL2 instructions
  in `specs/001-bnm-currency-converter/quickstart.md`;
  dependencies: T074; completion: both native and WSL2 commands are documented.
- [ ] T076 Run mutmut for Domain conversion and validation modules in `src/domain/`;
  dependencies: T074-T075, T059-T060;
  completion: mutation run completes and result log is captured.
- [ ] T077 Run mutmut for Application rate, fallback and cache logic in
  `src/application/`; dependencies: T074-T075, T062-T064;
  completion: mutation run completes for critical data and cache branches.
- [ ] T078 Analyze killed/surviving mutations and map survivors to exact test gaps;
  dependencies: T076-T077; completion: survivor list and rationale are available
  in structured report input.
- [ ] T079 Improve unit tests for survivors in `tests/unit/`; dependencies: T078;
  traceability: NFR-009, SC-007;
  completion: tests kill equivalent behavioral defects or document true equivalents.
- [ ] T080 Re-run mutmut and verify Mutation Score >=80%; dependencies: T079;
  completion: actual score is >=80% and output is reproducible.
- [ ] T081 Record final mutation commands, score, survivor count and exclusions in
  `REPORT.md`; dependencies: T080; completion:
  report distinguishes facts, decisions and deferred exceptions.

**Checkpoint**: Mutation quality gate is measured and reported.

## Этап 8: Документирование

**Purpose**: Document usage, architecture, verification evidence and deviations.

- [ ] T082 Prepare Russian or bilingual project overview, features and screenshots
  placeholders in `README.md`; dependencies: T050;
  completion: project purpose and Windows scope are clearly described.
- [ ] T083 Document Python 3.11 installation, dependencies, run command and configuration
  in `README.md`; dependencies: T011, T082;
  completion: a clean environment can follow README to launch the app.
- [ ] T084 Document Domain/Application/Infrastructure/Presentation responsibilities,
  SOLID decisions and dependency flow in `README.md`; dependencies: T052-T053;
  traceability: NFR-001-NFR-004;
  completion: architecture documentation matches actual source structure.
- [ ] T085 Document pytest, pytest-qt, coverage, Ruff and mutmut commands in `README.md`;
  dependencies: T069-T081;
  completion: README links to quickstart and includes exact gates.
- [ ] T086 Create or update `REPORT.md` with actual test runs, coverage, mutation score,
  visual defects, agent errors, manual fixes and specification discrepancies;
  dependencies: T051-T081;
  completion: no claim is made without command output or manual evidence.
- [ ] T087 Cross-link report evidence to final spec/plan/task IDs and fix unresolved
  contradictions in `REPORT.md`; dependencies: T086;
  traceability: constitution documentation principle;
  completion: every deviation has impact, disposition and verification.

**Checkpoint**: Documentation and evidence are complete for Pull Request.

## Final Cross-Cutting Quality and Delivery Tasks

- [ ] T088 Run complete quickstart validation on Windows 10/11-compatible environment
  following `specs/001-bnm-currency-converter/quickstart.md`;
  dependencies: T069-T087; completion: install, launch, UI smoke and test commands work.
- [ ] T089 Run final `pytest`, coverage, UI, Ruff and mutmut gates and collect actual output;
  dependencies: T088; completion:
  tests pass, line >=90%, branch >=85%, Mutation Score >=80%, Ruff has no errors.
- [ ] T090 Prepare Pull Request evidence and branch separation summary in `REPORT.md`;
  dependencies: T089; completion: spec, app, test and report branches are identifiable
  and no task violated branch boundaries.
- [ ] T091 Merge implementation, test and report work to main only through reviewed Pull
  Request; dependencies: T089-T090;
  completion: constitutional merge gate is passed and main contains no unreported exclusions.

## Dependencies & Execution Order

### Phase Dependencies

- Phase 1 Setup has no prerequisite and starts first.
- Phase 2 Foundational logic depends on Setup completion and blocks application integration.
- Phase 3 Infrastructure depends on Domain/Application foundations.
- Phase 4 Presentation depends on Application and Infrastructure but can proceed alongside
  infrastructure integration where interfaces are stable.
- Phase 5 manual validation depends on a runnable implementation.
- Phase 6 tests depend on implementation interfaces and run in a separate test branch.
- Phase 7 mutation testing depends on passing unit/integration tests.
- Phase 8 documentation depends on actual verification results.

### User Story Dependencies

- US1 P1: no dependency on US2-US5 after Foundation; MVP scope.
- US2 P1: depends on Foundation and currency Domain models; integrates with US1 conversion.
- US3 P1: depends on Infrastructure and cache; does not block US1 logic if test fixtures are used.
- US4 P2: depends on validation and source state DTO; integrates with US1-US3.
- US5 P2: depends on main UI assembly and is independently testable at target window sizes.

### Parallel Opportunities

- T008-T010 can run in parallel after T001.
- T012-T015 can run in parallel after setup foundation.
- T036-T040 visual components can run in parallel after their shared dependencies.
- T057-T068 test modules can run in parallel after fixtures and implementation interfaces exist.
- T082-T085 documentation sections can run in parallel after implementation evidence is available.

## Parallel Examples

### MVP User Story 1

- T017 validation
- T018/T019/T020 conversion
- T036 selector
- T037 money display
- T041 view models

### User Story 3

- T024 HTTP client
- T025 XML parser
- T030 cache reader
- T031 atomic writer
- T042 background worker

### Automated Testing

- T057/T058/T059/T060/T061 unit tests
- T062/T063/T064 integration tests
- T065/T066/T067/T068 UI tests

## Implementation Strategy

### MVP First

1. Complete Phase 1 Setup and Phase 2 Foundation.
2. Complete US1 conversion and minimal US3 fixtures needed for a known deterministic rate.
3. Stop and validate US1 independently.
4. Add US2 and US3 UI flows.
5. Add US4 errors and US5 responsive behavior.
6. Complete testing, mutation and reporting gates.

### Incremental Delivery

1. Setup + Foundation: ready.
2. US1: direct conversion MVP.
3. US2: search and swap.
4. US3: refresh, fallback and cache.
5. US4: robust error handling.
6. US5: responsive visual polish.

## Notes

- [P] tasks use different files or independent ready dependencies.
- US labels appear only in user-story phases.
- Each task is marked pending; no task is pre-marked complete.
- Tests are written before corresponding implementation fixes when defects are found.
- No source code, test files or visual resources are created by this tasks-generation step.
