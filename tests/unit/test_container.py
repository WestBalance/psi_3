from pathlib import Path

from src.application.container import create_default_container


def test_composition_root_builds_use_cases_with_requested_cache_path(tmp_path: Path) -> None:
    cache_path = tmp_path / "cache.json"
    container = create_default_container(cache_path)

    assert container.refresh_rates is not None
    assert container.load_cached_rates is not None
    assert container.convert_currency is not None
    assert container.logger is not None
