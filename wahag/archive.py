"""Reads small windows out of the open Sentinel-2 archive on Amazon, with no account and no key."""

from __future__ import annotations

import json
import time
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import numpy as np
import rasterio
from rasterio.warp import transform as reproject
from rasterio.windows import Window

from wahag.heat import Flame, measure
from wahag.record import Place

SEARCH = "https://earth-search.aws.element84.com/v1/search"
CLOUDS = 15  # per cent of a whole picture; the place itself is checked again
HALF = 12  # pixels of 20 m each side of the place
HIDDEN = (3, 8, 9, 10)  # cloud and its shadow, in the archive's own map of each picture
SETTINGS = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MAX_RETRY": "6",
    "GDAL_HTTP_RETRY_DELAY": "2",
    "GDAL_HTTP_MULTIPLEX": "YES",
}


@dataclass(frozen=True, slots=True)
class Picture:
    tile: str
    day: str
    cloud: float
    empty: float  # per cent of the square this pass did not cover
    bands: dict[str, str]


def _ask(body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        SEARCH, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    for wait in (2, 6, 18, 40, 0):
        try:
            with urllib.request.urlopen(request, timeout=90) as answer:
                found: dict[str, Any] = json.load(answer)
                return found
        except OSError:
            if not wait:
                raise
            time.sleep(wait)
    raise AssertionError("unreachable")


def pictures(tile: str, first: str, last: str) -> list[Picture]:
    """Every fairly clear picture of a tile between two days, oldest first, one a day."""
    body: dict[str, Any] | None = {
        "collections": ["sentinel-2-l2a"],
        "datetime": f"{first}T00:00:00Z/{last}T23:59:59Z",
        "query": {"grid:code": {"eq": f"MGRS-{tile}"}, "eo:cloud_cover": {"lt": CLOUDS}},
        "limit": 100,
    }
    found: dict[str, Picture] = {}
    while body:
        page = _ask(body)
        for item in page["features"]:
            facts = item["properties"]
            bands = {k: v["href"] for k, v in item["assets"].items()}
            if not bands["swir22"].startswith("https"):
                continue  # a copy kept in the original format, in a store that asks for payment
            empty = facts.get("s2:nodata_pixel_percentage", 0.0)
            one = Picture(tile, facts["datetime"][:10], facts["eo:cloud_cover"], empty, bands)
            if one.day not in found or one.empty < found[one.day].empty:
                found[one.day] = one
        body = next((link["body"] for link in page["links"] if link["rel"] == "next"), None)
    return [found[day] for day in sorted(found)]


def best_of_month(found: Iterable[Picture]) -> list[Picture]:
    """The clearest picture of each month, whole ones before those cut by the edge of a pass."""
    best: dict[str, Picture] = {}
    for one in found:
        old = best.get(one.day[:7])
        if old is None or (one.empty > 20, one.cloud) < (old.empty > 20, old.cloud):
            best[one.day[:7]] = one
    return [best[month] for month in sorted(best)]


def look(picture: Picture, places: Iterable[Place]) -> dict[str, Flame]:
    """What each place gave off that day. Places under cloud or off the picture are left out."""
    places = list(places)
    seen: dict[str, Flame] = {}
    with (
        rasterio.Env(**SETTINGS),
        rasterio.open(picture.bands["swir22"]) as long_band,
        rasterio.open(picture.bands["swir16"]) as short_band,
        rasterio.open(picture.bands["scl"]) as classes,
    ):
        across, down = reproject(
            "EPSG:4326", long_band.crs, [p.lon for p in places], [p.lat for p in places]
        )
        spots = [~long_band.transform * (x, y) for x, y in zip(across, down, strict=True)]
        for place, (east, south) in zip(places, spots, strict=True):
            column, row = int(east), int(south)
            if not (
                HALF <= column < long_band.width - HALF and HALF <= row < long_band.height - HALF
            ):
                continue
            window = Window(column - HALF, row - HALF, 2 * HALF + 1, 2 * HALF + 1)
            long = long_band.read(1, window=window).astype(np.float32) / 10_000
            if (long <= 0).any():
                continue
            near = [
                (s - south, e - east)
                for e, s in spots
                if 0 < abs(e - east) + abs(s - south) < 3 * HALF
            ]
            short = short_band.read(1, window=window).astype(np.float32) / 10_000
            flame = measure(long, short, near)
            if flame is None:
                continue
            if not flame.pixels and np.isin(classes.read(1, window=window), HIDDEN).mean() > 0.2:
                continue
            seen[place.id] = flame
    return seen
