# Quickstart: validation and quality commands

## Prerequisites

- Windows 10 or 11
- Python 3.11
- Git
- Optional WSL2 Ubuntu for mutation testing if mutmut is not compatible natively

## Create environment

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install PySide6 requests pytest pytest-qt pytest-cov mutmut ruff
```

The implementation branch must provide the project manifest and package layout.

## Run unit and integration tests

```powershell
pytest tests/unit tests/integration -v
```

UI tests:

```powershell
pytest tests/ui -v
```

## Measure business-logic coverage

```powershell
pytest tests/unit tests/integration `
  --cov=src/domain `
  --cov=src/application `
  --cov-report=term-missing `
  --cov-report=branch `
  --cov-fail-under=90
```

Branch coverage must separately meet the 85% constitution threshold.

## Run static analysis

```powershell
ruff check src tests
ruff format --check src tests
```

## Run mutation testing

Native Windows:

```powershell
mutmut run
mutmut results
mutmut show
```

If mutmut is incompatible on Windows, run from WSL2:

```bash
wsl
cd /mnt/c/path/to/psi_3
python3.11 -m venv .venv-wsl
source .venv-wsl/bin/activate
python -m pip install -e .
python -m pip install mutmut pytest pytest-cov
mutmut run
mutmut results
```

Record the mutation result and surviving mutations in `REPORT.md`.

## Offline validation scenarios

1. Run conversion with fixture rates for EUR, USD and MDL.
   - Check minimum and maximum amounts, at most 2 fractional digits and ROUND_HALF_UP ties.
   - Check same-currency conversion returns the original amount for calculation purposes.
   - Verify 50-significant-digit Decimal context and string-only Decimal construction.
   - Verify no intermediate rounding is applied to normalized rates or conversion steps.
2. Run direct, reverse and cross-currency calculations.
3. Run invalid amount parameter sets.
4. Run malformed XML, empty XML and missing currency fixtures.
5. Run network timeout and transport failure fixtures.
6. Restore a valid cache and corrupt cache fixtures.
7. Run previous-calendar-day fallback fixtures.
   - Verify the stop point after 14 previous calendar days and the 30-second operation budget.
   - Verify network errors offer cache without running the 14-day fallback.
8. Run pytest-qt UI flows at regular and reduced window sizes.
9. Capture Ruff, coverage and mutation results after the final implementation branch.

## Measurable acceptance checks

- **SC-004**: With mocked network unavailability, run 20 pytest-qt refresh repetitions.
  Record wall-clock time to network-state feedback and GUI event-loop responsiveness.
  The state must appear within 30 seconds and the GUI violation rate must not exceed 5%.
- **SC-008**: Run 20 repeated fixture-based pytest-qt primary-conversion scenarios.
  Success means correct result on the first attempt without repeat input.
  The pass rate must be at least 95%; retain the test log as evidence.
