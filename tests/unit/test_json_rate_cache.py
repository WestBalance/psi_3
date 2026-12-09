import json
import os
from pathlib import Path

import pytest
from src.domain.exceptions import CacheCorruptedError
from src.infrastructure.json_rate_cache import JsonRateCache, default_cache_path


def test_cache_saves_and_reloads_exact_decimal_values(
    tmp_path: Path,
    cache_envelope,
) -> None:
    cache_path = tmp_path / "nested" / "rates.json"
    cache = JsonRateCache(cache_path)

    cache.save(cache_envelope)
    restored = JsonRateCache(cache_path).load()

    assert restored == cache_envelope
    assert restored.rates["JPY"].normalized_rate == cache_envelope.rates["JPY"].normalized_rate
    assert (
        json.loads(cache_path.read_text(encoding="utf-8"))["rates"]["EUR"]["normalized_rate"]
        == "19.5000"
    )
    assert not list(cache_path.parent.glob(".rates_cache_*.tmp"))


def test_cache_returns_none_for_missing_file(tmp_path: Path) -> None:
    assert JsonRateCache(tmp_path / "missing.json").load() is None


@pytest.mark.parametrize("raw_text", ["", "  ", "{broken", "[]", "null"])
def test_cache_rejects_empty_malformed_or_non_object_json(
    tmp_path: Path,
    raw_text: str,
) -> None:
    path = tmp_path / "cache.json"
    path.write_text(raw_text, encoding="utf-8")
    with pytest.raises(CacheCorruptedError):
        JsonRateCache(path).load()


def valid_payload(cache_envelope) -> dict:
    return {
        "schema_version": cache_envelope.schema_version,
        "source": cache_envelope.source,
        "publication_date": cache_envelope.publication_date.isoformat(),
        "fetched_at": cache_envelope.fetched_at.isoformat(),
        "rates": {
            code: {"nominal": item.nominal, "normalized_rate": str(item.normalized_rate)}
            for code, item in cache_envelope.rates.items()
        },
    }


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda data: data.update(schema_version=True), "schema_version"),
        (lambda data: data.update(schema_version=9), "schema_version"),
        (lambda data: data.update(source=" "), "source"),
        (lambda data: data.update(publication_date="not-a-date"), "publication_date"),
        (lambda data: data.update(fetched_at="not-a-datetime"), "fetched_at"),
        (lambda data: data.update(rates=[]), "rates"),
        (
            lambda data: data["rates"].update({"eur": {"nominal": 1, "normalized_rate": "1"}}),
            "casing",
        ),
        (lambda data: data["rates"].update({"EUR": []}), "object"),
        (lambda data: data["rates"]["EUR"].update(nominal=True), "nominal"),
        (lambda data: data["rates"]["EUR"].update(normalized_rate=1.5), "string"),
        (lambda data: data["rates"]["EUR"].update(normalized_rate="NaN"), "Invalid cached rate"),
        (lambda data: data["rates"].pop("MDL"), "include MDL"),
        (lambda data: data.update(rates={"MDL": data["rates"]["MDL"]}), "foreign currencies"),
        (lambda data: data["rates"]["MDL"].update(normalized_rate="2"), "Invalid cached rate"),
    ],
)
def test_cache_rejects_invalid_serialized_envelopes(
    tmp_path: Path,
    cache_envelope,
    mutate,
    match: str,
) -> None:
    payload = valid_payload(cache_envelope)
    mutate(payload)
    path = tmp_path / "cache.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(CacheCorruptedError, match=match):
        JsonRateCache(path).load()


def test_cache_wraps_file_read_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "cache.json"
    path.write_text("{}", encoding="utf-8")

    def fail_read(*args, **kwargs):
        raise OSError("permission denied")

    monkeypatch.setattr(Path, "read_text", fail_read)
    with pytest.raises(CacheCorruptedError, match="Cannot read"):
        JsonRateCache(path).load()


def test_cache_preserves_existing_file_and_cleans_temp_on_atomic_replace_failure(
    tmp_path: Path,
    cache_envelope,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "rates.json"
    original = b"previous-valid-cache"
    path.write_bytes(original)

    def fail_replace(source: str | os.PathLike, target: str | os.PathLike) -> None:
        raise OSError("disk failure")

    monkeypatch.setattr("src.infrastructure.json_rate_cache.os.replace", fail_replace)
    with pytest.raises(OSError, match="disk failure"):
        JsonRateCache(path).save(cache_envelope)

    assert path.read_bytes() == original
    assert not list(tmp_path.glob(".rates_cache_*.tmp"))


def test_default_cache_path_uses_local_appdata_or_home(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert default_cache_path() == tmp_path / "CurrencyFlow" / "rates_cache.json"

    monkeypatch.delenv("LOCALAPPDATA")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert default_cache_path() == tmp_path / ".currencyflow" / "rates_cache.json"
