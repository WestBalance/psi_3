# Data Model

## Currency

Represents a selectable BNM currency.

| Field | Meaning | Validation |
|-------|---------|------------|
| code | International currency code | Required, uppercase, unique |
| name_ru | Russian display name | Required, non-empty |
| nominal | Nominal units published with value | Positive integer |
| is_mdl | Indicates MDL currency | Boolean; exactly one MDL code |
| flag_key | Optional unambiguous visual key | Optional |

## CurrencyRate

Represents one normalized official value.

| Field | Meaning | Validation |
|-------|---------|------------|
| currency_code | Currency identifier | Existing currency code |
| nominal | Original nominal | Positive integer |
| normalized_rate | `Value / Nominal` in MDL | Positive Decimal |
| publication_date | Actual BNM publication date | Valid date |

## RateSnapshot

Represents one complete valid rates result.

| Field | Meaning | Validation |
|-------|---------|------------|
| source | BNM official source | Required |
| fetched_at | Local fetch timestamp | Valid timestamp |
| publication_date | Latest actual publication date | Valid date |
| is_current | Whether date equals requested current date | Boolean |
| currencies | Map of currency code to CurrencyRate | MDL and selected foreign currencies |

## ConversionRequest

| Field | Meaning | Validation |
|-------|---------|------------|
| amount | Entered decimal amount | Decimal, 0.01-999999999.99 inclusive, max 2 fractional digits, finite |
| source_code | Source currency | Existing code |
| target_code | Target currency | Existing code |

## ConversionResult

| Field | Meaning | Validation |
|-------|---------|------------|
| exact_amount | Unrounded exact Decimal result | Finite, Decimal context 50 significant digits |
| display_amount | Two-decimal display value | ROUND_HALF_UP at display time only |
| source_rate | Source normalized rate | Positive, Decimal from string, no intermediate rounding |
| target_rate | Target normalized rate | Positive, Decimal from string, no intermediate rounding |
| publication_date | Snapshot publication date | Valid date |
| is_current | Snapshot freshness | Boolean |

## CacheEnvelope

| Field | Meaning | Validation |
|-------|---------|------------|
| schema_version | Supported cache format | Exact supported version |
| source | BNM official source | Required |
| publication_date | Actual publication date | Valid date |
| fetched_at | Successful fetch time | Valid timestamp |
| rates | Normalized rate map | Valid and non-empty |

## State transitions

- `Idle -> Loading -> Ready`
- `Idle -> Loading -> CacheAvailable`
- `Idle -> Loading -> Error`
- `Ready -> Loading -> Ready`
- `Ready -> Loading -> CacheAvailable`
- `Ready -> Loading -> Error`
- `CacheAvailable -> Loading -> Ready`
- `CacheAvailable -> Loading -> CacheAvailable`

A cache use requires an explicit freshness warning and date display. Only `Ready` from a
current publication is considered current.
