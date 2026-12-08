"""Icon and currency flag resource index for CurrencyFlow."""

from __future__ import annotations

from pathlib import Path

ICONS_DIR = Path(__file__).resolve().parent
FLAGS_DIR = ICONS_DIR / "flags"

ACTION_ICONS: dict[str, str] = {
    "app_logo": "app_logo.svg",
    "swap": "swap.svg",
    "refresh": "refresh.svg",
    "search": "search.svg",
    "chevron_down": "chevron_down.svg",
    "check": "check.svg",
    "alert_triangle": "alert_triangle.svg",
    "info": "info.svg",
    "wifi": "wifi.svg",
    "wifi_off": "wifi_off.svg",
    "copy": "copy.svg",
    "close": "close.svg",
    "globe": "globe.svg",
}

CURRENCY_FLAG_KEYS: dict[str, str] = {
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


def get_action_icon_path(name: str) -> Path:
    """Return path to an action/UI SVG icon."""
    filename = ACTION_ICONS.get(name)
    if filename is None:
        raise KeyError(f"Unknown action icon: {name}")
    return ICONS_DIR / filename


def get_flag_icon_path(flag_key: str | None) -> Path:
    """Return path to a flag SVG or fallback globe icon when flag_key is None/missing."""
    if flag_key:
        candidate = FLAGS_DIR / f"{flag_key}.svg"
        if candidate.is_file():
            return candidate
    return ICONS_DIR / ACTION_ICONS["globe"]
