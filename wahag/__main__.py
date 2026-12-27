"""Commands: look at a place, bring the record up to date, print what it says."""

from __future__ import annotations

import argparse
import datetime
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from wahag import __version__, archive, record, study
from wahag.heat import temperature


def look(place_id: str, day: str) -> None:
    """One place on one day, straight from the archive."""
    place = next((p for p in record.places() if p.id == place_id.upper()), None)
    if place is None:
        sys.exit(f"There is no place called {place_id}. The names are in data/places.csv.")
    found = archive.pictures(place.tile, day, day)
    if not found:
        sys.exit(f"There is no clear picture of {place.id} on {day}. Try a day in data/days.csv.")
    near = [p for p in record.places() if p.tile == place.tile and study.distance(p, place) < 1]
    flame = archive.look(found[0], near).get(place.id)
    if flame is None:
        print(f"{place.id} cannot be seen on {day}.")
    elif not flame.pixels:
        print(f"{place.id} is dark on {day}.")
    else:
        heat = temperature(flame.ratio)
        print(f"{place.id} burns on {day}: light {flame.light:.1f}, about {heat:.0f} K.")


def update() -> None:
    """Adds the clearest picture of every month since the last one in the record."""
    places, book = record.places(), defaultdict(dict, record.days())
    today = datetime.datetime.now(datetime.UTC).date().isoformat()
    tiles: dict[str, list[record.Place]] = defaultdict(list)
    for place in places:
        tiles[place.tile].append(place)
    added = 0
    for tile, here in sorted(tiles.items()):
        known = max(day for p in here for day in book[p.id])
        first = f"{known[:7]}-01"
        chosen = archive.best_of_month(archive.pictures(tile, first, today))
        # The last month in the record may have been unfinished: a clearer day replaces it.
        for place in here:
            for day in [d for d in book[place.id] if d >= first]:
                if chosen and chosen[0].day[:7] == day[:7]:
                    del book[place.id][day]
        with ThreadPoolExecutor(6) as crew:
            for picture, seen in zip(
                chosen, crew.map(lambda c, h=here: archive.look(c, h), chosen), strict=True
            ):
                for place_id, flame in seen.items():
                    book[place_id][picture.day] = flame
                    added += 1
        print(tile, len(chosen), "pictures", flush=True)
    record.write_days(dict(book))
    print(f"{added} looks written.")


def tell() -> None:
    """The points that reach most gas."""
    places, book = record.places(), record.days()
    first, last = study.window(book)
    gas = study.volumes(book, places, first, last)
    whole = sum(gas.values())
    print(f"{len(gas)} oil fields and gas plants burned between {first} and {last}.\n")
    print("point  first flame  flames  million m3/year   MW")
    for i, hub in enumerate(study.hubs(places, gas)[:15], 1):
        mw = study.megawatts(hub.gas)
        name = hub.places[0].id
        print(f"{i:5}  {name:11}  {len(hub.places):6}  {hub.gas / 1e6:15.0f}  {mw:3.0f}")
    print(f"\nAll together: {whole / 1e9:.2f} billion m3, {study.megawatts(whole):.0f} MW.")


def main() -> None:
    parser = argparse.ArgumentParser("wahag", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    does = parser.add_subparsers(dest="does", required=True)
    one = does.add_parser("look", help="one place on one day")
    one.add_argument("place", help="for example GS07")
    one.add_argument("day", help="for example 2026-12-10")
    does.add_parser("update", help="add the months since the last one in the record")
    does.add_parser("study", help="which points reach most gas")
    given = parser.parse_args()
    if not (record.DATA / "days.csv").exists():
        sys.exit("The record is not here. Run wahag inside a copy of its repository.")
    if given.does == "look":
        look(given.place, given.day)
    elif given.does == "update":
        update()
    else:
        tell()


if __name__ == "__main__":
    main()
