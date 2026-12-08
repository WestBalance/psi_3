"""Atomic JSON local cache reader and writer for validated BNM rate snapshots."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import date, datetime
from pathlib import Path
from typing import Any

from src.domain.exceptions import CacheCorruptedError, InvalidRateDataError
from src.domain.models import (
    MDL_CODE,
    SUPPORTED_CACHE_SCHEMA_VERSION,
    CacheEnvelope,
    CurrencyRate,
)
from src.domain.validation import parse_positive_decimal_str


def default_cache_path() -> Path:
    """Return platform-appropriate persistent cache path on Windows/desktop."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "CurrencyFlow" / "rates_cache.json"
    return Path.home() / ".currencyflow" / "rates_cache.json"


class JsonRateCache:
    """Validates and atomically persists BNM exchange rate snapshots as JSON."""

    def __init__(self, cache_path: Path | None = None) -> None:
        self._cache_path = cache_path or default_cache_path()

    @property
    def cache_path(self) -> Path:
        return self._cache_path

    def load(self) -> CacheEnvelope | None:
        """Read and strictly validate cached rates. Returns None if cache file does not exist."""
        if not self._cache_path.exists():
            return None

        try:
            raw_text = self._cache_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise CacheCorruptedError(f"Cannot read cache file: {exc}") from exc

        if not raw_text.strip():
            raise CacheCorruptedError("Cache file is empty.")

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise CacheCorruptedError(f"Cache JSON is malformed: {exc}") from exc

        if not isinstance(payload, dict):
            raise CacheCorruptedError("Cache root JSON must be an object.")

        return self._deserialize_envelope(payload)

    def save(self, envelope: CacheEnvelope) -> None:
        """Atomically persist a validated CacheEnvelope using temp file + os.replace."""
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = {
            "schema_version": envelope.schema_version,
            "source": envelope.source,
            "publication_date": envelope.publication_date.isoformat(),
            "fetched_at": envelope.fetched_at.isoformat(),
            "rates": {
                code: {
                    "nominal": rate.nominal,
                    "normalized_rate": str(rate.normalized_rate),
                }
                for code, rate in envelope.rates.items()
            },
        }

        temp_fd, temp_name = tempfile.mkstemp(
            prefix=".rates_cache_",
            suffix=".tmp",
            dir=str(self._cache_path.parent),
        )
        temp_path = Path(temp_name)
        try:
            with os.fdopen(temp_fd, "w", encoding="utf-8") as handle:
                json.dump(serialized, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, self._cache_path)
        except Exception:
            if temp_path.exists():
                temp_path.unlink(missing_ok=True)
            raise

    def _deserialize_envelope(self, payload: dict[str, Any]) -> CacheEnvelope:
        schema_version = payload.get("schema_version")
        if (
            isinstance(schema_version, bool)
            or not isinstance(schema_version, int)
            or schema_version != SUPPORTED_CACHE_SCHEMA_VERSION
        ):
            raise CacheCorruptedError(f"Unsupported cache schema_version: {schema_version!r}")

        source = payload.get("source")
        if not isinstance(source, str) or not source.strip():
            raise CacheCorruptedError("Cache missing valid source field.")

        raw_pub_date = payload.get("publication_date")
        if not isinstance(raw_pub_date, str):
            raise CacheCorruptedError("Cache missing publication_date string.")
        try:
            publication_date = date.fromisoformat(raw_pub_date)
        except ValueError as exc:
            raise CacheCorruptedError(f"Invalid cache publication_date: {raw_pub_date!r}") from exc

        raw_fetched_at = payload.get("fetched_at")
        if not isinstance(raw_fetched_at, str):
            raise CacheCorruptedError("Cache missing fetched_at string.")
        try:
            fetched_at = datetime.fromisoformat(raw_fetched_at)
        except ValueError as exc:
            raise CacheCorruptedError(f"Invalid cache fetched_at: {raw_fetched_at!r}") from exc

        raw_rates = payload.get("rates")
        if not isinstance(raw_rates, dict) or not raw_rates:
            raise CacheCorruptedError("Cache rates must be a non-empty object.")

        rates: dict[str, CurrencyRate] = {}
        for code, entry in raw_rates.items():
            if not isinstance(code, str) or not code.strip():
                raise CacheCorruptedError("Cache contains empty currency key.")
            normalized_code = code.strip().upper()
            if normalized_code != code:
                raise CacheCorruptedError(f"Invalid cache currency key casing: {code!r}")
            if not isinstance(entry, dict):
                raise CacheCorruptedError(f"Cache entry for {code} must be an object.")

            nominal = entry.get("nominal")
            if isinstance(nominal, bool) or not isinstance(nominal, int) or nominal <= 0:
                raise CacheCorruptedError(f"Invalid cache nominal for {code}: {nominal!r}")

            raw_rate_str = entry.get("normalized_rate")
            # Enforce string serialization so float precision loss cannot occur.
            if not isinstance(raw_rate_str, str):
                raise CacheCorruptedError(f"Cache normalized_rate for {code} must be a string.")
            try:
                normalized_rate = parse_positive_decimal_str(
                    raw_rate_str,
                    field_name=f"cache.{code}.normalized_rate",
                )
                rates[normalized_code] = CurrencyRate(
                    currency_code=normalized_code,
                    nominal=nominal,
                    normalized_rate=normalized_rate,
                    publication_date=publication_date,
                )
            except (InvalidRateDataError, ValueError, TypeError) as exc:
                raise CacheCorruptedError(f"Invalid cached rate for {code}: {exc}") from exc

        if MDL_CODE not in rates or len(rates) < 2:
            raise CacheCorruptedError("Cache snapshot must include MDL and foreign currencies.")

        try:
            return CacheEnvelope(
                schema_version=schema_version,
                source=source,
                publication_date=publication_date,
                fetched_at=fetched_at,
                rates=rates,
            )
        except (ValueError, TypeError) as exc:
            raise CacheCorruptedError(f"Cache envelope invariant failed: {exc}") from exc
