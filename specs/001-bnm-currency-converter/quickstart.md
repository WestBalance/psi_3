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
2. Run direct, reverse and cross-currency calculations.
3. Run invalid amount parameter sets.
4. Run malformed XML, empty XML and missing currency fixtures.
5. Run network timeout and transport failure fixtures.
6. Restore a valid cache and corrupt cache fixtures.
7. Run previous-calendar-day fallback fixtures.
8. Run pytest-qt UI flows at regular and reduced window sizes.
9. Capture Ruff, coverage and mutation results after the final implementation branch.
