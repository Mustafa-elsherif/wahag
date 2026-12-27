"""Shares, hubs and years on a small invented record."""

import pytest

from wahag import study
from wahag.heat import Flame
from wahag.record import Place


def place(name: str, lat: float, lon: float, kind: str = "oil") -> Place:
    return Place(name, lat, lon, kind, "here", "35RMQ")


A, B, C, R = (
    place("a", 30.0, 27.0),
    place("b", 30.02, 27.0),
    place("c", 30.5, 27.0),
    place("r", 31.0, 29.8, "plant"),
)
DAYS = [f"2026-{m:02d}-10" for m in range(1, 13)]


def steady(size: float, every: int = 1) -> dict[str, Flame]:
    dark = Flame(0.0, 0.0, 0)
    return {d: Flame(size * 2, size, 4) if i % every == 0 else dark for i, d in enumerate(DAYS)}


BOOK = {"a": steady(3), "b": steady(2, every=2), "c": steady(2), "r": steady(50)}
YEAR = ("2025-12-31", "2026-12-31")


def test_volume_is_shared_by_light_and_leaves_refineries_out() -> None:
    gas = study.volumes(BOOK, [A, B, C, R], *YEAR)
    assert set(gas) == {"a", "b", "c"}
    assert sum(gas.values()) == pytest.approx(study.NATIONAL)
    assert gas["a"] / gas["b"] == pytest.approx(3)


def test_too_few_looks_say_nothing() -> None:
    assert study.light({"a": {DAYS[0]: Flame(2, 1, 1)}}, "a", *YEAR) is None


def test_dark_days_are_counted() -> None:
    assert study.lit(BOOK, "b", *YEAR) == (6, 12)


def test_near_places_share_a_hub() -> None:
    gas = study.volumes(BOOK, [A, B, C], *YEAR)
    first, second = study.hubs([A, B, C], gas)
    assert {p.id for p in first.places} == {"a", "b"}
    assert first.gas + second.gas == pytest.approx(study.NATIONAL)


def test_distance() -> None:
    assert study.distance(A, B) == pytest.approx(2.2, abs=0.05)


def test_an_engine_on_three_million_cubic_feet_a_day() -> None:
    """Khalda's plant at Kalabsha makes 14 MW from up to 3 million cubic feet a day."""
    assert study.megawatts(3e6 * 365 / 35.315) == pytest.approx(14, rel=0.1)
