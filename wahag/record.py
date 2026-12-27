"""The two tables everything is made from: the places, and what each gave off on each day."""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from wahag.heat import Flame

HERE = Path.cwd() / "data"  # an installed copy reads the record of the folder it is run in
DATA = HERE if (HERE / "days.csv").exists() else Path(__file__).resolve().parent.parent / "data"
KINDS = {"oil": "oil field", "gas": "gas plant", "plant": "refinery or export plant"}


@dataclass(frozen=True, slots=True)
class Place:
    id: str
    lat: float
    lon: float
    kind: str  # one of KINDS
    region: str
    tile: str

    @property
    def upstream(self) -> bool:
        """Oil fields and gas plants, which are what the World Bank's national figure covers."""
        return self.kind != "plant"


def places(folder: Path = DATA) -> list[Place]:
    with (folder / "places.csv").open(encoding="utf-8", newline="") as file:
        return [
            Place(r["id"], float(r["lat"]), float(r["lon"]), r["kind"], r["region"], r["tile"])
            for r in csv.DictReader(file)
        ]


def write_places(rows: list[Place], folder: Path = DATA) -> None:
    with (folder / "places.csv").open("w", encoding="utf-8", newline="") as file:
        table = csv.DictWriter(file, [f.name for f in fields(Place)], lineterminator="\n")
        table.writeheader()
        table.writerows(asdict(r) for r in rows)


History = dict[str, dict[str, Flame]]  # place, then day


def days(folder: Path = DATA) -> History:
    book: History = defaultdict(dict)
    with (folder / "days.csv").open(encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            flame = Flame(float(r["long"]), float(r["short"]), int(r["pixels"]))
            book[r["place"]][r["day"]] = flame
    return dict(book)


def write_days(book: History, folder: Path = DATA) -> None:
    with (folder / "days.csv").open("w", encoding="utf-8", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(("place", "day", "long", "short", "pixels"))
        for place in sorted(book):
            for day, f in sorted(book[place].items()):
                table.writerow((place, day, f"{f.long:.2f}", f"{f.short:.2f}", f.pixels))
