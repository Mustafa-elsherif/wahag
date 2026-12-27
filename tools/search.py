"""Searches whole pictures for flames nobody has listed yet, and prints them for a person to see.

This is how the list in data/places.csv began: eight clear days of the last year over all of Egypt,
and twelve days between 2018 and 2024 over the oil areas, so that flames long out were found too.
A mark is kept when it stands well above the ground, is brighter in the long band than sunlight
allows, and is in the same spot on two days or more. Solar panels and shining roofs still come
through now and then, so nothing enters the list before its picture has been looked at.

python tools/search.py TILE FIRST LAST        for example 35RNQ 2026-01-01 2026-12-01
"""

import math
import sys

import cv2
import numpy as np
import rasterio
from rasterio.warp import transform

from wahag import archive, record
from wahag.heat import LIT, SUNLIT

BRIGHT = 0.8  # where to begin looking, as a part of white
WIDE = 60  # pixels: anything longer is a cloud or a field
SAME = 75.0  # metres between two marks of one place


def marks(picture: archive.Picture) -> list[tuple[float, float, float, float]]:
    """Latitude, longitude, light and ratio of everything in a picture that may burn."""
    with rasterio.Env(**archive.SETTINGS):
        with rasterio.open(picture.bands["swir22"]) as band:
            long, grid, system = band.read(1), band.transform, band.crs
        with rasterio.open(picture.bands["swir16"]) as band:
            short = band.read(1)
    hot = (long > BRIGHT * 10_000).astype(np.uint8)
    count, label, box, _ = cv2.connectedComponentsWithStats(hot, connectivity=8)
    found = []
    for i in range(1, count):
        x, y, w, h, _ = (int(v) for v in box[i])
        if max(w, h) > WIDE:
            continue
        rows = slice(max(y - 8, 0), y + h + 8)
        columns = slice(max(x - 8, 0), x + w + 8)
        inside = label[rows, columns] == i
        a = long[rows, columns] / 10_000
        b = short[rows, columns] / 10_000
        above, glow = (a - np.median(a))[inside], (b - np.median(b))[inside]
        if above.max() < LIT + 0.1 or glow.sum() > SUNLIT * above.sum():
            continue
        r, c = np.nonzero(inside)
        weight = a[inside]
        east, north = grid * (
            columns.start + (c * weight).sum() / weight.sum() + 0.5,
            rows.start + (r * weight).sum() / weight.sum() + 0.5,
        )
        (lon,), (lat,) = transform(system, "EPSG:4326", [east], [north])
        found.append((lat, lon, float(above.sum()), float(glow.sum() / above.sum())))
    return found


def apart(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    east = (a[1] - b[1]) * 111_320 * math.cos(math.radians(a[0]))
    return math.hypot(east, (a[0] - b[0]) * 110_850)


def main() -> None:
    tile, first, last = sys.argv[1:4]
    pictures = archive.pictures(tile, first, last)
    chosen = pictures[:: max(1, len(pictures) // 8)]
    groups: list[list[tuple[str, tuple[float, float, float, float]]]] = []
    for picture in chosen:
        for mark in marks(picture):
            home = next((g for g in groups if apart(g[0][1], mark) < SAME), None)
            if home is None:
                groups.append(home := [])
            home.append((picture.day, mark))
        print(picture.day, "read", file=sys.stderr)
    known = [(p.lat, p.lon) for p in record.places()]
    for group in sorted(groups, key=len, reverse=True):
        days = {day for day, _ in group}
        spot = group[0][1]
        if len(days) < 2 or any(apart(k, spot) < 2 * SAME for k in known):
            continue
        ratio = float(np.median([m[3] for _, m in group]))
        print(f"{spot[0]:.5f},{spot[1]:.5f}  {len(days)} of {len(chosen)} days  ratio {ratio:.2f}")


if __name__ == "__main__":
    main()
