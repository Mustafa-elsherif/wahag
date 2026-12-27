# Method

## Telling a flame from a roof

A picture taken by day at half past ten is mostly sunlight. Sand, cement and tin throw it back about equally at 1.6 and at 2.2 micrometres, the two short infrared bands of Sentinel-2. A flame gives light of its own, and how that light divides between the two bands depends only on its temperature. A body at 1,800 K gives a ratio of 0.43, sunlight gives 0.94 and burning straw, near 1,000 K, about 0.15.

For each place a window of 90 m each side is read in both bands. The brightness of the ground is taken from the 150 m round each pixel, a little above the middle value, and is subtracted. A pixel 0.25 above the ground means a fire, and the pixels 0.12 above it are added up. If the ratio is above 0.85, what shines is a reflection, and the look is thrown out. When two flames stand side by side, each pixel goes to the nearer one.

The light of a flame is taken from the band that shows more of it. The long band is cut off when a pixel is too bright for the camera. The short band seldom is, but it is weak for small flames.

## Finding the places

`tools/search.py` went over eight clear days of the last year for all of Egypt, and twelve days between 2018 and 2024 for the oil areas, so that flames long out were found too. A mark had to be in the same spot on two days. Every mark was then looked at in a picture. Solar panels and shining roofs were struck off. 204 were left.

## Following them

The clearest picture of every month since January 2018 was read for each place, 21,193 looks in all. Places under cloud or its shadow are left out of that month. One look a month is few for one flame and enough for a year: the figures use the mean of twelve looks, with dark ones counted as nothing.

## From light to gas

The World Bank puts the gas burned at oil and gas fields in Egypt at 1.04 billion m³ in 2025, measured by another satellite at night. Wahag shares this out by each flame's part of the light in the last twelve months. Refineries and export plants are not in that number and get no volume here.

This assumes that a flame twice as bright burns twice as much gas. Wind, soot and the make of the burner all change that, so a single flame may be wrong by a factor of two either way. The order of the large ones and the sum of a group are better than any one number.

Power is the gas times 10 kWh a cubic metre, times 38% for a gas engine, spread over the year. The Columbia study gives a check. It says that Khalda makes 14 MW at Kalabsha from 3 million cubic feet a day, and this sum gives 13.5.

A point reaches every flame within 5 km. The place that reaches most gas is taken first, its flames are removed, and the rest is ranked again. Hills, roads, owners and gas quality are not in this. It says where to look first.

## Checks

**By eye.** Sixty places were drawn at random and a day was picked for each from pictures the record had not used. The pictures were printed without the program's answer, read, and compared afterwards. In 48 the place could be seen, and 46 agreed. The other two were faint glows that the program had left out.

An earlier way of measuring the ground was dropped after this kind of check: it took pale yards in dark green fields for small fires. Both sides are now covered by tests.

**Against others.** Columbia University and Capterio divided Egypt's flaring in 2023 from night pictures: about 70% in the Western Desert, 20% by the Red Sea and 10% in the Delta. The same year here gives 63%, 24% and 13%.

## What it misses

- Flames lit only at night, or only between two pictures.
- Small flames that burn low. In the check by eye the program missed two of them.
- Offshore flames outside the tiles that were searched.
- Gas let out without burning. It cannot be seen in these bands.
- Who owns a flame, why it burns and what is in the gas.
