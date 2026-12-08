# Research: Technical Decisions

## Decision: Python 3.11 desktop runtime

**Decision**: Use Python 3.11 as the supported runtime.

**Rationale**: The requested stack is compatible with Python 3.11; Decimal, Protocol,
modern type hints and test tooling provide a stable base.

**Alternatives considered**: Python 3.10 was rejected because 3.11 is the stated project requirement.

## Decision: PySide6 for presentation

**Decision**: Implement UI in PySide6 with QSS and separate Qt resources.

**Rationale**: It provides desktop widgets, Qt signals, worker patterns and Windows compatibility.

**Alternatives considered**: Tkinter was rejected as less suitable for a commercial design system.

## Decision: Decimal for money

**Decision**: Parse amounts and rates directly from strings as Decimal with a 50-significant-digit context;
round to display precision only.

**Rationale**: Decimal avoids binary floating-point artefacts and preserves deterministic calculations.
Use a 50-significant-digit internal Decimal context for normalized rates and cross-currency division.
Never convert through float.
Keep normalized rates unrounded, limit accepted amounts to 0.01-999999999.99 with at most
2 fractional digits, and apply ROUND_HALF_UP only to the final two-decimal display.

**Alternatives considered**: float was rejected due to rounding and comparison risks.

## Decision: normalized BNM rates

**Decision**: Store normalized rates as `Value / Nominal`, with MDL = 1.

**Rationale**: One value per currency allows direct formula
`amount × source_rate / target_rate`, independent of original nominal notation.

**Alternatives considered**: Retaining raw `Value`/`Nominal` in conversion logic was rejected
because it increases branch complexity and makes cross-currency formulas inconsistent.

## Decision: requests and ElementTree

**Decision**: requests performs HTTP I/O and ElementTree parses XML.

**Rationale**: Both are explicit requirements and keep Infrastructure replaceable behind Protocols.

**Alternatives considered**: No alternate HTTP or XML implementation is approved for v1.

## Decision: JSON cache with atomic writes

**Decision**: Save validated normalized rates atomically to a JSON file.

**Rationale**: The format is inspectable and requested, while atomic replacement prevents
partially written working data.

**Alternatives considered**: SQLite and binary formats were rejected as unnecessary for one desktop dataset.

## Decision: Qt background worker

**Decision**: Run HTTP and fallback lookup in a Qt worker thread and publish results by signals.

**Rationale**: The UI remains responsive and thread ownership stays explicit.

**Alternatives considered**: Synchronous requests were rejected because they block the GUI.

## Decision: bounded BNM network budget

**Decision**: Use connection timeout 3 seconds, read timeout 5 seconds and an overall
operation budget of 30 seconds. Search a maximum of 14 previous calendar days only for
`NoPublishedRates` outcomes. A `NetworkError` skips fallback-day requests and offers cache.

**Rationale**: The limits prevent hangs, avoid meaningless repeated requests and preserve UI responsiveness.

**Alternatives considered**: Longer retries or date-by-date requests after transport failure
were rejected because they do not improve the availability of the official source and increase latency.

## Decision: mutation testing via WSL2 when needed

**Decision**: Run mutmut natively on Windows when its environment is compatible; otherwise run
the same mutation command in WSL2 against the repository and Python 3.11 environment.

**Rationale**: This preserves a reproducible mutation setup when native Windows support is incomplete.

**Alternatives considered**: Skipping mutation testing was rejected by the constitution.
