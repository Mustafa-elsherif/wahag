"""Drawn flames of known heat on drawn sand."""

import numpy as np
import pytest

from wahag.heat import LONG, SHORT, Flame, measure, ratio_of, temperature


def sand(long: float = 0.55, short: float = 0.6) -> tuple[np.ndarray, np.ndarray]:
    noise = np.random.default_rng(7)
    size = (25, 25)
    return (
        noise.normal(long, 0.01, size).astype(np.float32),
        noise.normal(short, 0.01, size).astype(np.float32),
    )


def with_flame(kelvin: float, strength: float) -> tuple[np.ndarray, np.ndarray]:
    long, short = sand()
    for row, column, part in ((12, 12, 1.0), (12, 13, 0.5), (11, 12, 0.4)):
        long[row, column] += strength * part
        short[row, column] += strength * part * ratio_of(kelvin)
    return long, short


def test_bare_ground_is_dark() -> None:
    assert measure(*sand()) == Flame(0.0, 0.0, 0)


@pytest.mark.parametrize("kelvin", [1500, 1800, 2100])
def test_a_gas_flame_is_found_with_its_temperature(kelvin: int) -> None:
    flame = measure(*with_flame(kelvin, 1.2))
    assert flame is not None
    assert flame.pixels == 3
    assert temperature(flame.ratio) == pytest.approx(kelvin, abs=90)


def test_a_white_roof_is_not_a_flame() -> None:
    long, short = sand()
    long[11:14, 11:14] += 0.5
    short[11:14, 11:14] += 0.5
    assert measure(long, short) is None


def test_a_flame_outside_the_middle_belongs_to_another_place() -> None:
    long, short = sand()
    long[2, 2] += 1.0
    assert measure(long, short) == Flame(0.0, 0.0, 0)


def test_the_sun_reads_as_the_sun() -> None:
    """Both bands are written in units of sunlight, so the sun's own ratio must come out near 1."""
    assert ratio_of(5772) == pytest.approx(1, abs=0.1)
    assert SHORT[0] < LONG[0]


def test_a_clipped_flame_is_sized_from_the_other_band() -> None:
    whole, clipped = Flame(10.0, 4.3, 9), Flame(6.0, 4.3, 9)
    assert clipped.light == pytest.approx(whole.light, rel=0.02)


def test_two_flames_side_by_side_are_counted_once_each() -> None:
    long, short = sand()
    for column, strength in ((12, 1.0), (15, 0.6)):
        long[12, column] += strength
        short[12, column] += strength * ratio_of(1800)
    left, right = measure(long, short, [(0, 3)]), measure(long, short)
    assert left is not None
    assert right is not None
    assert left.pixels == 1
    assert right.pixels == 2


def test_a_pale_plant_in_dark_fields_is_not_a_flame() -> None:
    long, short = sand(0.12, 0.2)
    long[4:20, 6:22] += 0.35
    short[4:20, 6:22] += 0.22
    assert measure(long, short) == Flame(0.0, 0.0, 0)


def test_a_flame_inside_a_pale_plant_is_still_found() -> None:
    long, short = sand(0.12, 0.2)
    long[4:20, 6:22] += 0.35
    short[4:20, 6:22] += 0.22
    long[12, 12] += 0.9
    short[12, 12] += 0.9 * ratio_of(1800)
    flame = measure(long, short)
    assert flame is not None
    assert flame.pixels == 1
    assert temperature(flame.ratio) == pytest.approx(1800, abs=250)
