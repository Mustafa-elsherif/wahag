"""What the record says: who burns most, since when, and where one engine would reach most gas."""

from __future__ import annotations

import datetime
import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import mean

from wahag.record import History, Place

NATIONAL = 1.04e9  # m3 burned at oil and gas sites in Egypt in 2025 (World Bank, June 2026)
HEAT = 10.0  # kWh in a cubic metre of gas
ENGINE = 0.38  # part of the heat a gas engine turns into electricity
DIESEL = 0.67  # tonnes of CO2 from making 1 MWh with diesel
REACH = 5.0  # km one gathering point is taken to reach
FEW = 6  # looks needed in a year before anything is said about it


def distance(a: Place, b: Place) -> float:
    """Kilometres between two places, on flat ground, which is good to 1 in 1,000 at this size."""
    east = (a.lon - b.lon) * 111.32 * math.cos(math.radians((a.lat + b.lat) / 2))
    return math.hypot(east, (a.lat - b.lat) * 110.85)


def window(book: History, months: int = 12) -> tuple[str, str]:
    """The first and last day of the last full year in the record."""
    last = max(day for seen in book.values() for day in seen)
    end = datetime.date.fromisoformat(last)
    return (end - datetime.timedelta(days=round(months * 30.44))).isoformat(), last


def light(book: History, place: str, first: str, last: str) -> float | None:
    """Mean light over the looks between two days, dark ones counted as nothing."""
    seen = [f.light for day, f in book.get(place, {}).items() if first < day <= last]
    return mean(seen) if len(seen) >= FEW else None


def lit(book: History, place: str, first: str, last: str) -> tuple[int, int]:
    """On how many of the looks it burned, and how many looks there were."""
    seen = [f.pixels > 0 for day, f in book.get(place, {}).items() if first < day <= last]
    return sum(seen), len(seen)


def volumes(book: History, places: Iterable[Place], first: str, last: str) -> dict[str, float]:
    """The national volume shared out by light, in m3 a year. Refineries are not part of it."""
    shine = {
        p.id: s
        for p in places
        if p.upstream and (s := light(book, p.id, first, last)) is not None and s > 0
    }
    total = sum(shine.values())
    return {place: NATIONAL * s / total for place, s in shine.items()}


def megawatts(gas: float) -> float:
    """Steady electric power from this many m3 a year."""
    return gas * HEAT * ENGINE / 8760 / 1000


@dataclass(frozen=True, slots=True)
class Hub:
    places: tuple[Place, ...]
    gas: float  # m3 a year

    @property
    def middle(self) -> tuple[float, float]:
        return mean(p.lat for p in self.places), mean(p.lon for p in self.places)


def hubs(places: Iterable[Place], gas: dict[str, float], reach: float = REACH) -> list[Hub]:
    """Puts a point on the place that reaches most gas, takes what it reaches away, and repeats."""
    left = {p.id: p for p in places if gas.get(p.id, 0) > 0}
    found = []
    while left:
        groups = {
            i: tuple(q for q in left.values() if distance(p, q) <= reach) for i, p in left.items()
        }
        best = max(sorted(groups), key=lambda i: sum(gas[q.id] for q in groups[i]))
        group = tuple(sorted(groups[best], key=lambda q: -gas[q.id]))
        found.append(Hub(group, sum(gas[q.id] for q in group)))
        for q in group:
            del left[q.id]
    return found


def regions(places: Iterable[Place], gas: dict[str, float]) -> dict[str, float]:
    """Each region's part of the whole, from 0 to 1."""
    total: dict[str, float] = defaultdict(float)
    for p in places:
        total[p.region] += gas.get(p.id, 0)
    whole = sum(total.values())
    return {r: v / whole for r, v in sorted(total.items(), key=lambda k: -k[1])}
