# Wahag وهج

**The gas Egypt burns, place by place.** [Open the map](https://mustafa-elsherif.github.io/wahag/) | [العربية](README.ar.md)

[![check](https://github.com/Mustafa-elsherif/wahag/actions/workflows/check.yml/badge.svg)](https://github.com/Mustafa-elsherif/wahag/actions/workflows/check.yml)

![Gas flares of the Western Desert, printed in blue with only the fire in yellow](docs/desert.webp)

In 2025 Egypt imported 14 billion cubic metres of gas and burned more than one billion at its own oil and gas fields ([World Bank, 2026](https://www.worldbank.org/en/programs/gasflaringreduction/publication/2026-global-gas-flaring-tracker-report)). Burnt gas can run an engine and make electricity. Someone who wants to do that has to know which flames are large, which burn every day and which stand close enough together to share one engine.

Wahag answers this from free Sentinel-2 pictures. It has followed 204 places once a month since January 2018, and it reads the new pictures by itself on the third of every month.

## What it found

- **Few places matter.** 127 fields and gas plants burned in the last year. 22 of them gave off half the light, and 55 gave off four fifths.
- **They stand in groups.** With gas piped five kilometres to one point, 14 points reach half of it. The largest group in the desert is near NW31 in the north-west: four flames, about 63 million m³ a year, enough for 27 MW without a break.
- **The fires are shrinking.** The flames gave off 35% less light in 2026 than in 2020. 38 of the places burning then are dark now, and 35 new ones have been lit.

## How far to trust it

| Check | Result |
|---|---|
| Sixty looks drawn at random on days outside the record, read by eye before the answer was opened | The place could be seen in 48; eye and program agreed on 46, and the program left out two faint glows |
| Where the gas was burned in 2023, against [Columbia University and Capterio](https://library.ccsi.columbia.edu/sites/ccsi.columbia.edu/files/content/docs/publications/CCSI-Capterio-Flaring-Case-Study-Egypt-June-2025.pdf), who used another satellite by night | Western Desert 63% here and 70% there, Red Sea side 24% and 20%, Delta and Nile Valley 13% and 10% |
| Temperature of the flames, from the ratio of two bands, over 10,124 sightings | Middle value near 2,000 K, which is burning gas; sunlight on a roof gives a ratio that no flame has |

**The volumes are not measured.** They share out the World Bank's national figure of 1.04 billion m³ by each flame's part of the light. For one flame the true number may be half or twice as much. [docs/method.md](docs/method.md) has the whole method and what it misses.

## Use it

```sh
pip install git+https://github.com/Mustafa-elsherif/wahag
```

The commands work inside a copy of this repository, because they read the record in `data/`:

```console
$ wahag look GS07 2026-12-10
GS07 burns on 2026-12-10: light 8.6, about 2373 K.
$ wahag study
$ wahag update
```

`look` reads one place on one day from the archive, `study` prints the points that reach most gas, and `update` adds the months since the last one. No account or key is needed.

The record is two small tables, [places.csv](data/places.csv) and [days.csv](data/days.csv), described in [data/README.md](data/README.md).

## What is where

```text
wahag/    heat.py tells a flame from sand and roofs, archive.py opens the pictures,
          record.py keeps the tables, study.py shares out the gas and groups the flames
data/     the record
tools/    building the record, the pictures and the page
site/     the page in English and Arabic
tests/    pytest, and a walk through the page in a browser
```

## Licence

Code and record: [MIT](LICENSE). The pictures contain modified Copernicus Sentinel-2 data, 2018 to 2026. The typeface is Alexandria, under the [Open Font License](site/fonts/OFL.txt). Made by [Mustafa ElSherif](https://mustafa-elsherif.github.io).
