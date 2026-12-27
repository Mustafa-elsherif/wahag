"""Tells a flame from sand, roofs and cloud, in two bands of short infrared light.

A Sentinel-2 picture by day is mostly sunlight, and sand throws back about as much of it at 1.6
micrometres as at 2.2. A flame gives its own light. It is brighter at 2.2 than at 1.6 by an amount
that depends only on how hot it is, so the ratio of the two tells burning gas (1,500 to 2,000
kelvin) from burning straw (near 1,000) and both from anything that only reflects the sun.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import exp

import numpy as np
from numpy.typing import NDArray

Band = NDArray[np.float32]

LIT = 0.25  # how far the brightest pixel must stand above the ground round it
EDGE = 0.12  # a pixel this far above the ground belongs to the flame
SUNLIT = 0.85  # above this ratio the thing reflects and does not burn
NEAR = 4  # pixels each side of the place that may belong to its flame: 90 m
AROUND = 7  # pixels each side of a pixel that say how bright the ground is there: 150 m

# Sentinel-2A: centre of the band in micrometres, and the sun's strength in it (W/m2/um)
SHORT, LONG = (1.6137, 245.59), (2.2024, 85.25)


@dataclass(frozen=True, slots=True)
class Flame:
    """What one place gave off in one picture, in units of sunlight on one white pixel."""

    long: float  # light at 2.2 micrometres above the ground around it
    short: float  # light at 1.6 micrometres
    pixels: int

    @property
    def ratio(self) -> float:
        return self.short / self.long if self.long > 0 else 0.0

    @property
    def light(self) -> float:
        """Size of the flame. The long band is cut off when a pixel is too bright for the
        camera, the short band seldom is, so each is a lower bound and the larger one is kept."""
        return max(self.short, ratio_of(1800.0) * self.long)


def ratio_of(kelvin: float) -> float:
    """Short light over long light for a body at this temperature."""

    def shine(wave: float, sun: float) -> float:
        return 1.0 / (wave**5 * (exp(14387.77 / (wave * kelvin)) - 1.0)) / sun

    return shine(*SHORT) / shine(*LONG)


def temperature(ratio: float) -> float:
    """The temperature whose light has this ratio, found by halving between 500 and 6,000 K."""
    low, high = 500.0, 6000.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if ratio_of(middle) < ratio else (low, middle)
    return (low + high) / 2


def ground(band: Band) -> Band:
    """How bright the ground is at each of the middle pixels, without the flame.

    It is taken from the pixels round each one, a little above their middle value. So a pale plant
    in dark fields is measured against its own yard, and does not pass for a fire."""
    middle = band.shape[0] // 2
    reach = NEAR + AROUND
    part = band[middle - reach : middle + reach + 1, middle - reach : middle + reach + 1]
    size = 2 * AROUND + 1
    round_each = np.lib.stride_tricks.sliding_window_view(part, (size, size))
    level: Band = np.percentile(round_each, 60, axis=(2, 3)).astype(np.float32)
    return level


def measure(long: Band, short: Band, others: Iterable[tuple[float, float]] = ()) -> Flame | None:
    """The flame in the middle of two matching square windows. `others` are flames nearby, as
    rows and columns from the middle; a pixel nearer to one of them is left to it.

    None when nothing can be said because what is bright there reflects the sun;
    Flame(0, 0, 0) when the place is dark."""
    middle = long.shape[0] // 2
    part = slice(middle - NEAR, middle + NEAR + 1)
    rows, columns = np.mgrid[-NEAR : NEAR + 1, -NEAR : NEAR + 1]
    own = np.ones(rows.shape, dtype=bool)
    for row, column in others:
        own &= rows**2 + columns**2 <= (rows - row) ** 2 + (columns - column) ** 2
    above = np.where(own, long[part, part] - ground(long), 0)
    if float(above.max()) < LIT:
        return Flame(0.0, 0.0, 0)
    flame = above > EDGE
    glow = short[part, part] - ground(short)
    seen = Flame(float(above[flame].sum()), max(0.0, float(glow[flame].sum())), int(flame.sum()))
    return None if seen.ratio > SUNLIT else seen
