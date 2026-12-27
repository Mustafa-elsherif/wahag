"""Builds the record from nothing: the clearest picture of every month since 2018, tile by tile.

About 2,300 pictures are opened and some 15 GB read, which takes half an hour on a good line.
Finished tiles are kept, so it can be stopped and started again.

python tools/gather.py [FOLDER FOR FINISHED TILES]
"""

import datetime
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from wahag import archive, record
from wahag.heat import Flame

FIRST = "2018-01-01"


def one(picture: archive.Picture, places: list[record.Place]) -> tuple[str, dict[str, Flame]]:
    for wait in (3, 10, 30):
        try:
            return picture.day, archive.look(picture, places)
        except Exception as error:  # the archive drops a line now and then
            print(picture.tile, picture.day, str(error)[:90], flush=True)
            time.sleep(wait)
    return picture.day, {}


def main() -> None:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "gathered")
    folder.mkdir(exist_ok=True)
    tiles: dict[str, list[record.Place]] = defaultdict(list)
    for place in record.places():
        tiles[place.tile].append(place)
    today = datetime.datetime.now(datetime.UTC).date().isoformat()
    for tile, places in sorted(tiles.items(), key=lambda k: -len(k[1])):
        kept = folder / f"{tile}.json"
        if kept.exists():
            continue
        chosen = archive.best_of_month(archive.pictures(tile, FIRST, today))
        with ThreadPoolExecutor(10) as crew:
            days = dict(crew.map(lambda p, q=places: one(p, q), chosen))
        kept.write_text(
            json.dumps(
                {d: {k: (f.long, f.short, f.pixels) for k, f in v.items()} for d, v in days.items()}
            )
        )
        print(tile, len(places), len(chosen), sum(map(len, days.values())), flush=True)
    book: record.History = defaultdict(dict)
    for kept in folder.glob("*.json"):
        for day, seen in json.loads(kept.read_text()).items():
            for place_id, (long, short, pixels) in seen.items():
                book[place_id][day] = Flame(long, short, pixels)
    record.write_days(book)


if __name__ == "__main__":
    main()
