# The record

**places.csv**, one line for each place where gas is or was burned.

| Column | Meaning |
|---|---|
| `id` | ND Delta coast, NW north-west desert, AG Abu Gharadig basin, GS Gulf of Suez, NV Nile Valley, and a number |
| `lat`, `lon` | middle of the flame, WGS 84, good to about 20 m |
| `kind` | `oil` field, `gas` plant, or `plant` for refineries and export plants |
| `region` | the same five regions in words |
| `tile` | the Sentinel-2 tile the place is read from |

The kind was set by what stands round the flame in the picture. The names of the companies are not given, because the pictures do not show them.

**days.csv**, one line for each look at a place: the clearest picture of the month, if the place was not under cloud.

| Column | Meaning |
|---|---|
| `place`, `day` | which place, on which day |
| `long`, `short` | light above the ground at 2.2 and at 1.6 micrometres; 1 is sunlight on one white pixel of 20 m |
| `pixels` | size of the flame in pixels; 0 when the place was dark |

A month that is missing was cloudy. It does not mean the flame was out.

**check.json** holds the result of the check by eye in [docs/method.md](../docs/method.md).
