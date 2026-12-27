"""Prints the ground under the flames: the red band of three clear days, in one blue.

Bright desert becomes deep blue; water and fields stay pale, as in a print made by sunlight.

python tools/ground.py [VIEW ...]
"""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

from wahag import archive

SITE = Path(__file__).resolve().parent.parent / "site"
TILES = json.loads((SITE / "tiles.json").read_text())  # west, south, east, north of each square
WIDTH, HEIGHT = 2200, 1958
STEPS = (0, 0.18, 0.42, 0.66, 0.86, 1)
INKS = (
    (246, 249, 249),
    (200, 220, 226),
    (108, 158, 186),
    (45, 102, 143),
    (18, 62, 102),
    (10, 42, 76),
)


def tile(name: str, box: list[float]) -> np.ndarray | None:
    clear = sorted(
        archive.pictures(name, "2025-11-01", "2026-11-30"), key=lambda p: (p.empty > 25, p.cloud)
    )
    if not clear:
        return None
    west, south, east, north = box
    fine = (east - west) * 96_000 / WIDTH
    layers = []
    for picture in clear[:3]:
        with rasterio.Env(**archive.SETTINGS), rasterio.open(picture.bands["red"]) as band:
            step = 2 ** max(0, int(math.log2(max(1.0, fine / 10))))
            size = band.height // step
            seen = band.read(1, out_shape=(size, size), resampling=Resampling.average)
            grid = band.transform * rasterio.Affine.scale(band.width / size, band.height / size)
            system = band.crs
        seen = seen.astype(np.float32)
        seen[seen == 0] = np.nan
        laid = np.full((HEIGHT, WIDTH), np.nan, np.float32)
        reproject(
            seen,
            laid,
            src_transform=grid,
            src_crs=system,
            dst_transform=from_bounds(west, south, east, north, WIDTH, HEIGHT),
            dst_crs="EPSG:4326",
            src_nodata=np.nan,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
        layers.append(laid)
    middle: np.ndarray = np.nanmedian(np.stack(layers), 0)
    return middle


def ink(ground: np.ndarray) -> Image.Image:
    missing = np.isnan(ground)
    low, high = np.nanpercentile(ground, 2), np.nanpercentile(ground, 98)
    tone = np.clip((np.where(missing, 0, ground) - low) / (high - low), 0, 1)
    fine = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(10, 10)).apply((tone * 255).astype("u1"))
    tone = 0.55 * tone + 0.45 * np.where(tone < 0.07, 0, fine / 255)
    tone = np.clip((tone - 0.05) / 0.95, 0, 1)
    if missing.any():
        whole = cv2.inpaint((tone * 255).astype("u1"), missing.astype("u1"), 3, cv2.INPAINT_TELEA)
        tone = whole / 255
    print_ = np.stack([np.interp(tone, STEPS, [i[k] for i in INKS]) for k in range(3)], -1)
    return Image.fromarray(print_.astype(np.uint8))


def main() -> None:
    for name, box in json.loads((SITE / "views.json").read_text()).items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        west, south, east, north = box
        under = [
            t
            for t, (w, s, e, n) in TILES.items()
            if w < east and e > west and s < north and n > south
        ]
        total = np.zeros((HEIGHT, WIDTH), np.float32)
        layers = np.zeros((HEIGHT, WIDTH), np.float32)
        with ThreadPoolExecutor(6) as crew:
            for part in crew.map(lambda t, b=box: tile(t, b), under):
                if part is not None:
                    seen = ~np.isnan(part)
                    total[seen] += part[seen]
                    layers[seen] += 1
        ground = np.where(layers > 0, total / np.maximum(layers, 1), np.nan)
        ink(ground).save(SITE / "pictures" / "ground" / f"{name}.webp", quality=70, method=6)
        print(name, len(under), "squares", flush=True)


if __name__ == "__main__":
    main()
