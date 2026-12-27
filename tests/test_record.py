"""The record as it is published."""

import datetime
from pathlib import Path

from wahag import record, study
from wahag.heat import SUNLIT, Flame

PLACES, DAYS = record.places(), record.days()


def test_every_place_is_in_or_near_egypt_and_named_once() -> None:
    assert len({p.id for p in PLACES}) == len(PLACES)
    for p in PLACES:
        assert 22 < p.lat < 32
        assert 24.5 < p.lon < 35
        assert p.kind in record.KINDS


def test_every_look_belongs_to_a_place_and_a_real_day() -> None:
    names = {p.id for p in PLACES}
    for place, looks in DAYS.items():
        assert place in names
        for day, flame in looks.items():
            assert datetime.date.fromisoformat(day).year >= 2018
            assert flame.pixels >= 0
            assert (flame.long > 0) == (flame.pixels > 0)
            assert flame.ratio <= SUNLIT + 0.02


def test_no_two_flames_share_their_pixels() -> None:
    for i, a in enumerate(PLACES):
        for b in PLACES[i + 1 :]:
            assert study.distance(a, b) > 0.08, f"{a.id} and {b.id}"


def test_the_record_survives_being_written(tmp_path: Path) -> None:
    record.write_days({"GS07": {"2026-01-05": Flame(3.25, 1.5, 4)}}, tmp_path)
    assert record.days(tmp_path) == {"GS07": {"2026-01-05": Flame(3.25, 1.5, 4)}}
    record.write_places(PLACES[:3], tmp_path)
    assert record.places(tmp_path) == PLACES[:3]


def test_shares_agree_with_the_night_satellite() -> None:
    """Columbia and Capterio put 70, 20 and 10% of 2023 in the west, by the sea and in the Delta."""
    gas = study.volumes(DAYS, PLACES, "2022-12-31", "2023-12-31")
    part = study.regions([p for p in PLACES if p.upstream], gas)
    west = part["north-west"] + part["abu-gharadig"]
    assert 0.55 < west < 0.8
    assert 0.12 < part["suez"] < 0.28
    assert part["delta"] < 0.25
