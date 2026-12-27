"""Builds the page in dist/ from site/ and the record, in English and Arabic.

Every number in the text is worked out here, so the page stays true when the record grows.

python tools/build_site.py [OUT]
"""

from __future__ import annotations

import html
import json
import shutil
import sys
import tomllib
from itertools import accumulate
from pathlib import Path
from statistics import mean, median
from typing import Any

from wahag import study
from wahag.heat import ratio_of, temperature
from wahag.record import DATA, History, Place, days, places

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HOME = "https://mustafa-elsherif.github.io/wahag/"
CODE = "https://github.com/Mustafa-elsherif/wahag"
VIEWS: dict[str, list[float]] = json.loads((SITE / "views.json").read_text())
SHAPE = 2314 / 2600  # height over width, the same for every view
START = "GS07"  # the flame shown first: a platform at sea, where the fire stands off on its arm


def month(day: str) -> int:
    return (int(day[:4]) - 2018) * 12 + int(day[5:7]) - 1


def years(book: History, sites: list[Place]) -> dict[int, float]:
    """Light of all fields and gas plants in each year: the sum of each place's mean look."""
    total = {}
    for year in range(2018, int(study.window(book)[1][:4]) + 1):
        each = [
            mean(seen)
            for p in sites
            if p.upstream
            and (seen := [f.light for d, f in book.get(p.id, {}).items() if d[:4] == str(year)])
        ]
        total[year] = sum(each)
    return total


def shares(book: History, sites: list[Place], year: int) -> dict[str, float]:
    gas = study.volumes(book, sites, f"{year - 1}-12-31", f"{year}-12-31")
    part = study.regions([p for p in sites if p.upstream], gas)
    return {
        "w": part.get("north-west", 0) + part.get("abu-gharadig", 0),
        "s": part.get("suez", 0),
        "d": part.get("delta", 0) + part.get("valley", 0),
    }


def bars(per_year: dict[int, float]) -> str:
    peak = max(per_year.values())
    wide, gap, high = 58, 14, 230
    parts = []
    for i, (year, value) in enumerate(per_year.items()):
        tall = value / peak * high
        x = i * (wide + gap)
        kind = "hot" if year == max(per_year) else "b"
        parts.append(
            f'<rect class="{kind}" x="{x}" y="{high - tall + 24:.1f}" width="{wide}" '
            f'height="{tall:.1f}"/>'
            f'<text x="{x + wide / 2}" y="{high - tall + 16:.1f}" text-anchor="middle">'
            f"{value / peak * 100:.0f}</text>"
            f'<text x="{x + wide / 2}" y="{high + 46}" text-anchor="middle">{year}</text>'
        )
    full = len(per_year) * (wide + gap) - gap
    return f'<svg class="chart" viewBox="0 0 {full} {high + 52}" role="img">{"".join(parts)}</svg>'


def ratios(book: History, text: dict[str, Any]) -> tuple[str, int]:
    """Where the sightings fall between burning gas and thrown-back sunlight."""
    seen = [f.ratio for looks in book.values() for f in looks.values() if f.pixels >= 4]
    step, low, high = 0.04, 0.0, 1.16
    counts = [0] * round((high - low) / step)
    for r in seen:
        counts[min(len(counts) - 1, max(0, int((r - low) / step)))] += 1
    wide, tall = 640, 190
    across = wide / len(counts)
    top = max(counts)
    body = "".join(
        f'<rect class="hot" x="{i * across + 1:.1f}" y="{30 + tall - c / top * tall:.1f}" '
        f'width="{across - 2:.1f}" height="{c / top * tall:.1f}"/>'
        for i, c in enumerate(counts)
        if c
    )

    def at(ratio: float) -> float:
        return (ratio - low) / (high - low) * wide

    sun = at(ratio_of(5772))
    gas = at(median(seen))
    marks = (
        f'<line class="axis" x1="0" x2="{wide}" y1="{30 + tall}" y2="{30 + tall}"/>'
        f'<line class="axis" x1="{sun:.0f}" x2="{sun:.0f}" y1="60" y2="{30 + tall}"/>'
        f'<text x="{sun:.0f}" y="50" text-anchor="middle">{text["tell_sun"]}</text>'
        f'<text x="{gas:.0f}" y="18" text-anchor="middle">{text["tell_flame"]}</text>'
        + "".join(
            f'<text x="{at(r):.0f}" y="{tall + 54}" text-anchor="middle">{r:.1f}</text>'
            for r in (0.2, 0.4, 0.6, 0.8, 1.0)
        )
    )
    return (
        f'<svg class="chart" viewBox="0 0 {wide} {tall + 60}" role="img">{body}{marks}</svg>',
        len(seen),
    )


def best_view(lat: float, lon: float) -> str:
    for name in ("desert", "suez", "delta"):
        west, south, east, north = VIEWS[name]
        if west + 0.05 < lon < east - 0.05 and south + 0.05 < lat < north - 0.05:
            return name
    return "egypt"


def build(out: Path) -> None:
    book = days()
    sites = [p for p in places() if p.id in book]
    first, last = study.window(book)
    gas = study.volumes(book, sites, first, last)
    points = study.hubs(sites, gas)
    whole = sum(gas.values())
    ranked = sorted(gas.values(), reverse=True)
    run = list(accumulate(ranked))
    half = next(i for i, v in enumerate(run, 1) if v >= whole / 2)
    eighty = next(i for i, v in enumerate(run, 1) if v >= whole * 0.8)
    run_points = list(accumulate(h.gas for h in points))
    per_year = years(book, sites)
    peak = max(per_year, key=lambda y: per_year[y])
    now = max(per_year)
    old = shares(book, sites, 2023)
    check = json.loads((DATA / "check.json").read_text())
    end = month(last)

    def burning(p: Place, year: int) -> bool:
        a, b = study.lit(book, p.id, f"{year - 1}-12-31", f"{year}-12-31")
        return a >= 0.25 * b and b > 0

    field = [p for p in sites if p.upstream]
    out_since = sum(burning(p, peak) and not burning(p, now) for p in field)
    new_since = sum(burning(p, now) and not burning(p, peak) for p in field)

    flames = []
    for p in sites:
        seen = book[p.id]
        months = [-1.0] * (end + 1)
        for day, f in seen.items():
            months[month(day)] = round(f.light, 2)
        burned, looks = study.lit(book, p.id, first, last)
        recent = [f.ratio for d, f in sorted(seen.items()) if f.pixels >= 4][-24:]
        note = SITE / "pictures" / "places" / f"{p.id}.txt"
        volume = gas.get(p.id, 0) / 1e6
        flames.append(
            {
                "id": p.id,
                "lat": p.lat,
                "lon": p.lon,
                "kind": p.kind,
                "region": p.region,
                "months": months,
                "year": round(study.light(book, p.id, first, last) or 0, 2),
                "lit": burned,
                "looks": looks,
                "gas": round(volume, 1) if volume < 10 else round(volume),
                "mw": round(study.megawatts(volume * 1e6), 1),
                "heat": round(temperature(median(recent)), -2) if len(recent) > 5 else 0,
                "picture": note.read_text().strip() if note.exists() else "",
            }
        )
    shown = points[:12]
    facts = {
        "views": VIEWS,
        "shape": SHAPE,
        "last": end,
        "reach": study.REACH,
        "start": START,
        "flames": flames,
        "hubs": [
            {
                "lat": h.middle[0],
                "lon": h.middle[1],
                "first": h.places[0].id,
                "view": best_view(*h.middle),
            }
            for h in shown
        ],
    }
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(
        SITE,
        out,
        ignore=shutil.ignore_patterns("*.toml", "page.html", "*.txt", "views.json", "tiles.json"),
    )
    shutil.copy(SITE / "fonts" / "OFL.txt", out / "fonts" / "OFL.txt")
    shutil.copytree(DATA, out / "data")
    (out / "flames.json").write_text(json.dumps(facts, separators=(",", ":")))
    page = (SITE / "page.html").read_text(encoding="utf-8")
    texts = tomllib.loads((SITE / "text.toml").read_text(encoding="utf-8"))
    for lang, text in texts.items():
        numbers = {
            "count": len(sites),
            "half": half,
            "eighty": eighty,
            "active": len(gas),
            "points": next(i for i, v in enumerate(run_points, 1) if v >= whole / 2),
            "peak": peak,
            "out": out_since,
            "new": new_since,
            "last": now,
            "fall": round((1 - per_year[now] / per_year[peak]) * 100),
            "blind_n": check["seen"],
            "blind_ok": check["agreed"],
            "w23": round(old["w"] * 100),
            "s23": round(old["s"] * 100),
            "d23": round(old["d"] * 100),
        }
        chart, sightings = ratios(book, text)
        numbers["n"] = f"{sightings:,}"

        def put(key: str, text: dict[str, Any] = text, n: dict[str, Any] = numbers) -> str:
            raw: str = text[key]
            for name, value in n.items():
                raw = raw.replace("{" + name + "}", str(value))
            return raw

        comma = "، " if lang == "ar" else ", "
        rows = "".join(
            f'<tr><td class="n">{i}</td>'
            f'<td><button data-hub="{i - 1}">{text["r_" + h.places[0].region]}{comma}'
            f"{h.places[0].id}</button></td>"
            f'<td class="n">{len(h.places)}</td><td class="n">{h.gas / 1e6:.0f}</td>'
            f'<td class="n">{study.megawatts(h.gas):.0f}</td>'
            f'<td class="n">{run_points[i - 1] / whole * 100:.0f}%</td></tr>'
            for i, h in enumerate(shown, 1)
        )
        say = {
            "locale": "ar-EG-u-nu-latn" if lang == "ar" else "en-GB",
            "kind": {k: text["k_" + k] for k in ("oil", "gas", "plant")},
            "region": {p.region: text["r_" + p.region] for p in sites},
            **{
                k: text[k]
                for k in (
                    "play",
                    "stop",
                    "year",
                    "burned",
                    "dark",
                    "gas",
                    "power",
                    "nogas",
                    "heat",
                    "history",
                    "photo",
                    "maps",
                )
            },
        }
        done = page
        swaps = {
            "base": "" if lang == "en" else "../",
            "home": HOME + ("" if lang == "en" else "ar/"),
            "code_url": CODE,
            "say": json.dumps(say, ensure_ascii=False).replace("<", "\\u003c"),
            "rows": rows,
            "years_chart": bars(per_year),
            "ratio_chart": chart,
            "sure_list": "".join(f"<li>{put('s', {'s': s})}</li>" for s in text["sure"]),
            "plain_summary": html.escape(put("summary")),
            **{k: put(k) for k, v in text.items() if isinstance(v, str)},
        }
        for name, value in swaps.items():
            done = done.replace("{{" + name + "}}", value)
        if "{{" in done:
            raise SystemExit(f"left empty: {done[done.index('{{') :][:60]}")
        target = out if lang == "en" else out / lang
        target.mkdir(exist_ok=True)
        (target / "index.html").write_text(done, encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "dist"))
