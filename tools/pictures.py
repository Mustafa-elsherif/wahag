"""Cuts one picture of every place out of the archive: the ground as it looks, and its fire.

The ground comes from the three visible bands at 10 m. The fire comes from the long infrared band of
the same picture, which the eye cannot see, laid over it in yellow. Finished pictures are kept.

python tools/pictures.py [PLACE ...]
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.warp import transform
from rasterio.windows import Window

from wahag import archive, record

OUT = Path(__file__).resolve().parent.parent / "site" / "pictures" / "places"
HALF = 64  # pixels of 10 m: 640 m each side of the place


def cut(url: str, place: record.Place, size: int) -> np.ndarray:
    with rasterio.open(url) as band:
        (x,), (y,) = transform("EPSG:4326", band.crs, [place.lon], [place.lat])
        column, row = ~band.transform * (x, y)
        reach = HALF * 10 / band.res[0]
        window = Window(column - reach, row - reach, 2 * reach, 2 * reach)
        cut_out: np.ndarray = band.read(
            1,
            window=window,
            out_shape=(size, size),
            resampling=Resampling.bilinear,
            boundless=True,
            fill_value=0,
        ).astype(np.float32)
    return cut_out / 10_000


def picture(place: record.Place, seen: dict[str, record.Flame]) -> None:
    target = OUT / f"{place.id}.webp"
    if target.exists():
        return
    lit = {day: flame for day, flame in seen.items() if flame.pixels}
    last = sorted(lit)[-12:]
    typical = sorted(last, key=lambda day: lit[day].light)[len(last) // 2 :]
    for day in [*sorted(typical, reverse=True), *sorted(set(lit) - set(typical), reverse=True)]:
        found = [p for p in archive.pictures(place.tile, day, day) if p.cloud < 8]
        if not found:
            continue
        with rasterio.Env(**archive.SETTINGS):
            colour = np.stack(
                [cut(found[0].bands[b], place, 2 * HALF) for b in ("red", "green", "blue")], -1
            )
            heat = cut(found[0].bands["swir22"], place, 2 * HALF)
        if (colour <= 0).mean() > 0.02:
            continue
        low, high = np.percentile(colour, 1), np.percentile(colour, 99.3)
        ground = np.clip((colour - low) / (high - low), 0, 1) ** 0.85 * 0.88
        middle = np.hypot(*(np.mgrid[-HALF:HALF, -HALF:HALF])) < 40
        bare = np.percentile(heat[middle], 80)  # the ground near the fire, sand or sea
        glow = np.clip((heat - bare - 0.12) / 0.7, 0, 1)[..., None]
        fire = np.stack(
            [np.ones_like(heat), 0.62 + 0.38 * glow[..., 0], 0.1 + glow[..., 0] * 0.6], -1
        )
        alpha = np.clip(glow * 1.6, 0, 1) * middle[..., None]
        whole = ground * (1 - alpha) + fire * alpha
        image = Image.fromarray((whole * 255).astype(np.uint8)).resize(
            (384, 384), Image.Resampling.BICUBIC
        )
        image.save(target, quality=80, method=6)
        (OUT / f"{place.id}.txt").write_text(day)
        return
    print("no picture for", place.id, flush=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    book = record.days()
    wanted = [p for p in record.places() if p.id in book and (not sys.argv[1:] or p.id in sys.argv)]
    with ThreadPoolExecutor(8) as crew:
        for job in [crew.submit(picture, p, book[p.id]) for p in wanted]:
            job.result()


if __name__ == "__main__":
    main()
