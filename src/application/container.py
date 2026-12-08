"""Dependency Injection composition container for CurrencyFlow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.application.convert_currency import ConvertCurrencyUseCase
from src.application.load_cached_rates import LoadCachedRatesUseCase
from src.application.refresh_rates import RefreshRatesUseCase
from src.domain.protocols import (
    ClockProtocol,
    LoggerProtocol,
    RateCacheProtocol,
    RatesHttpClientProtocol,
    XmlRatesParserProtocol,
)


@dataclass(frozen=True, slots=True)
class ApplicationContainer:
    """Holds wired application use cases decoupled from concrete implementations."""

    convert_currency: ConvertCurrencyUseCase
    load_cached_rates: LoadCachedRatesUseCase
    refresh_rates: RefreshRatesUseCase
    logger: LoggerProtocol


def build_container(
    http_client: RatesHttpClientProtocol,
    xml_parser: XmlRatesParserProtocol,
    rate_cache: RateCacheProtocol,
    clock: ClockProtocol,
    logger: LoggerProtocol,
) -> ApplicationContainer:
    """Assemble application use cases from injected Domain Protocol implementations."""
    convert_use_case = ConvertCurrencyUseCase()
    cache_loader = LoadCachedRatesUseCase(
        cache=rate_cache,
        clock=clock,
        logger=logger,
    )
    refresh_use_case = RefreshRatesUseCase(
        http_client=http_client,
        parser=xml_parser,
        cache=rate_cache,
        clock=clock,
        logger=logger,
        cache_loader=cache_loader,
    )
    return ApplicationContainer(
        convert_currency=convert_use_case,
        load_cached_rates=cache_loader,
        refresh_rates=refresh_use_case,
        logger=logger,
    )


def create_default_container(cache_path: Path | None = None) -> ApplicationContainer:
    """Composition root selecting concrete Infrastructure implementations."""
    from src.infrastructure.bnm_http_client import BnmHttpClient
    from src.infrastructure.bnm_xml_parser import BnmXmlParser
    from src.infrastructure.clock import StdLogger, SystemClock
    from src.infrastructure.json_rate_cache import JsonRateCache, default_cache_path

    clock = SystemClock()
    logger = StdLogger()
    http_client = BnmHttpClient()
    xml_parser = BnmXmlParser()
    rate_cache = JsonRateCache(cache_path or default_cache_path())
    return build_container(
        http_client=http_client,
        xml_parser=xml_parser,
        rate_cache=rate_cache,
        clock=clock,
        logger=logger,
    )
