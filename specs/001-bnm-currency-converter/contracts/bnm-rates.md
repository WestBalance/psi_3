# Contract: BNM official rates

## Endpoint

`https://www.bnm.md/en/official_exchange_rates?get_xml=1&date=DD.MM.YYYY`

The date is a calendar date in BNM request format.

## Request behavior

- The connection timeout is 3 seconds and the response read timeout is 5 seconds.
- The complete rates operation has a 30-second total time budget.
- Network errors must offer cache use and must not trigger requests for every previous date.
- UI-triggered refresh is allowed only once until the active worker completes.
- A successful HTTP status and non-empty body are separate requirements.

## XML validation contract

The parser validates:

- XML is parseable.
- Response contains a publication date.
- Currency entries contain code, nominal and value.
- `Nominal` is a positive integer.
- `Value` is a positive finite Decimal.
- Duplicate or missing currency codes are handled deterministically.
- MDL is synthesized with normalized rate `1` and is not expected to be absent from source XML.

## Rate normalization contract

```text
normalized_rate = Value / Nominal
```

No currency-specific precision is applied during normalization. Display precision is
applied only at the final result.

## Conversion contract

```text
exact_result = amount * source_rate / target_rate
display_result = ROUND_HALF_UP(exact_result, 2 decimal places)
```

The internal Decimal context is 50 significant digits. Values are constructed directly from strings,
never through float. Normalization and conversion do not perform intermediate fixed-place rounding.
The accepted amount is a Decimal in `[0.01, 999999999.99]` with at most 2 fractional digits.
Scientific notation, Infinity, NaN, negative values and zero are invalid. When source and target
currencies are identical, the source amount is returned without cross-currency multiplication.

The exact rounding mode must remain consistently unit-tested.

## Failure contract

| Outcome | Meaning | Cache behavior |
|---------|---------|----------------|
| NoPublishedRates | No valid list for requested date | Search previous days |
| NetworkError | Transport or timeout failure | Do not overwrite |
| InvalidResponse | Empty or malformed XML or invalid values | Do not overwrite |
| CacheAvailable | Valid local snapshot exists | Offer explicit use |
| NoCachedRates | No valid local snapshot | Show inability to calculate |

## Fallback contract

Search earlier calendar dates sequentially for at most 14 previous calendar days.
Continue only when the requested date has no valid published course. Stop on the first valid complete publication.
The fallback limit and the 30-second operation budget must be enforced and reported if reached. The result must include
the actual publication date and the fact that it is not current.
