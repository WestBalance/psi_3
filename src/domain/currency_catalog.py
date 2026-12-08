"""Domain catalog of Russian currency names and unambiguous flag keys for BNM currencies."""

from __future__ import annotations

CURRENCY_RU_NAMES: dict[str, str] = {
    "MDL": "Молдавский лей",
    "EUR": "Евро",
    "USD": "Доллар США",
    "RUB": "Российский рубль",
    "RON": "Румынский лей",
    "UAH": "Украинская гривна",
    "AED": "Дирхам ОАЭ",
    "ALL": "Албанский лек",
    "AMD": "Армянский драм",
    "AUD": "Австралийский доллар",
    "AZN": "Азербайджанский манат",
    "BYN": "Белорусский рубль",
    "CAD": "Канадский доллар",
    "CHF": "Швейцарский франк",
    "CNY": "Китайский юань",
    "CZK": "Чешская крона",
    "DKK": "Датская крона",
    "GBP": "Фунт стерлингов",
    "GEL": "Грузинский лари",
    "HKD": "Гонконгский доллар",
    "HUF": "Венгерский форинт",
    "ILS": "Израильский шекель",
    "INR": "Индийская рупия",
    "ISK": "Исландская крона",
    "JPY": "Японская иена",
    "KGS": "Киргизский сом",
    "KRW": "Южнокорейская вона",
    "KWD": "Кувейтский динар",
    "KZT": "Казахстанский тенге",
    "MKD": "Македонский денар",
    "MYR": "Малайзийский ринггит",
    "NOK": "Норвежская крона",
    "NZD": "Новозеландский доллар",
    "PLN": "Польский злотый",
    "RSD": "Сербский динар",
    "SEK": "Шведская крона",
    "TJS": "Таджикский сомони",
    "TMT": "Туркменский манат",
    "TRY": "Турецкая лира",
    "UZS": "Узбекский сум",
    "XDR": "Специальные права заимствования (СДР)",
}

# Unambiguous flag keys (supranational/basket currencies like XDR intentionally omit flag_key).
UNAMBIGUOUS_FLAG_KEYS: dict[str, str] = {
    "MDL": "md",
    "EUR": "eu",
    "USD": "us",
    "RUB": "ru",
    "RON": "ro",
    "UAH": "ua",
    "AED": "ae",
    "ALL": "al",
    "AMD": "am",
    "AUD": "au",
    "AZN": "az",
    "BYN": "by",
    "CAD": "ca",
    "CHF": "ch",
    "CNY": "cn",
    "CZK": "cz",
    "DKK": "dk",
    "GBP": "gb",
    "GEL": "ge",
    "HKD": "hk",
    "HUF": "hu",
    "ILS": "il",
    "INR": "in",
    "ISK": "is",
    "JPY": "jp",
    "KGS": "kg",
    "KRW": "kr",
    "KWD": "kw",
    "KZT": "kz",
    "MKD": "mk",
    "MYR": "my",
    "NOK": "no",
    "NZD": "nz",
    "PLN": "pl",
    "RSD": "rs",
    "SEK": "se",
    "TJS": "tj",
    "TMT": "tm",
    "TRY": "tr",
    "UZS": "uz",
}


def resolve_currency_name_ru(code: str, fallback_name: str | None = None) -> str:
    """Return Russian display name for a currency code, falling back safely if unknown."""
    normalized = code.strip().upper()
    if normalized in CURRENCY_RU_NAMES:
        return CURRENCY_RU_NAMES[normalized]
    if fallback_name and fallback_name.strip():
        return fallback_name.strip()
    return normalized


def resolve_flag_key(code: str) -> str | None:
    """Return unambiguous flag key or None when no single flag represents the currency."""
    return UNAMBIGUOUS_FLAG_KEYS.get(code.strip().upper())
