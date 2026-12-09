import pytest
from src.application.dtos import FreshnessKind, SourceStatus, can_transition


@pytest.mark.parametrize(
    ("current", "allowed"),
    [
        (SourceStatus.IDLE, {SourceStatus.LOADING}),
        (
            SourceStatus.LOADING,
            {SourceStatus.READY, SourceStatus.CACHE_AVAILABLE, SourceStatus.ERROR},
        ),
        (SourceStatus.READY, {SourceStatus.LOADING}),
        (SourceStatus.CACHE_AVAILABLE, {SourceStatus.LOADING, SourceStatus.READY}),
        (SourceStatus.ERROR, {SourceStatus.LOADING, SourceStatus.CACHE_AVAILABLE}),
    ],
)
def test_source_state_machine_allows_only_declared_transitions(
    current: SourceStatus,
    allowed: set[SourceStatus],
) -> None:
    for target in SourceStatus:
        assert can_transition(current, target) is (target in allowed)


def test_state_machine_rejects_unknown_current_state() -> None:
    assert can_transition("unknown", SourceStatus.LOADING) is False  # type: ignore[arg-type]
    assert list(FreshnessKind) == [
        FreshnessKind.NONE,
        FreshnessKind.CURRENT,
        FreshnessKind.PREVIOUS_DAY_FALLBACK,
        FreshnessKind.CACHED,
    ]
