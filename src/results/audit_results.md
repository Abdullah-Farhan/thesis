# FloodCastBench 480 m audit

All numbers were computed by `audit_script.py`. Depth cells are taken as 480 m (230,400 m2).

## 1. Georeferencing

`Spatial_References.txt`:

```
Australia flood: WGS_1984_UTM_Zone_56S
Mozambique flood: WGS_1984_UTM_Zone_36S
Pakistan flood: WGS_1984_UTM_Zone_42N
UK flood: WGS_1984_UTM_Zone_30N
```

| .tfw line | Pakistan.tfw | Mozambique.tfw |
|---|---|---|
| 1 (x cell size) | 30.0000000000 | 30.0000000000 |
| 2 (row rotation) | 0.0000000000 | 0.0000000000 |
| 3 (column rotation) | 0.0000000000 | 0.0000000000 |
| 4 (y cell size) | -30.0000000000 | -30.0000000000 |
| 5 (x of top-left cell centre) | 337127.9191328756 | 617322.4925851781 |
| 6 (y of top-left cell centre) | 3192398.1353707141 | 7829063.4984181076 |

| Region | Raster | Rows x cols | Cell size (m) | Origin, top-left corner (x, y) | Projection |
|---|---|---|---|---|---|
| Pakistan | Depth map (0.tif) | 810 x 441 | none stored | none stored | none stored |
| Pakistan | DEM | 13035 x 7298 | 30 x 30 | 337112.9191, 3192413.1354 | EPSG:32642 |
| Pakistan | Land cover | 13035 x 7298 | 30 x 30 | 337112.9191, 3192413.1354 | EPSG:32642 |
| Pakistan | Rainfall (first file) | 13035 x 7298 | 30 x 30 | 337112.9191, 3192413.1354 | EPSG:32642 |
| Mozambique | Depth map (0.tif) | 151 x 138 | none stored | none stored | none stored |
| Mozambique | DEM | 2624 x 2321 | 30 x 30 | 617307.4926, 7829078.4984 | EPSG:32736 |
| Mozambique | Land cover | 2624 x 2321 | 30 x 30 | 617307.4926, 7829078.4984 | EPSG:32736 |
| Mozambique | Rainfall (first file) | 2624 x 2321 | 30 x 30 | 617307.4926, 7829078.4984 | EPSG:32736 |

## 2. Alignment

| Item | Pakistan | Mozambique |
|---|---|---|
| tfw cell size (m) | 30 x 30 | 30 x 30 |
| Depth cell size used (m) | 480 x 480 | 480 x 480 |
| .tfw cell size equals depth cell size | NO | NO |
| .tfw matches DEM grid (its origin is the centre of the DEM top-left cell) | yes | yes |
| Depth grid (rows x cols at 480 m) | 810 x 441 | 151 x 138 |
| DEM extent (rows x cols at 480 m) | 814.6875 x 456.1250 | 164.0000 x 145.0625 |
| Difference, DEM minus depth (rows) | 4.6875 | 13.0000 |
| Difference, DEM minus depth (cols) | 15.1250 | 7.0625 |
| Extent of valid DEM cells (rows x cols at 480 m) | 814.4375 x 455.1875 | 164.0000 x 145.0625 |
| Difference, valid DEM minus depth (rows) | 4.4375 | 13.0000 |
| Difference, valid DEM minus depth (cols) | 14.1875 | 7.0625 |

The `.tfw` describes the 30 m rasters. Applied as it is, it does not fit the 480 m depth grid. The files do not say which DEM rows and columns the depth grid leaves out.

## 3. Time

| Item | Pakistan | Mozambique |
|---|---|---|
| Depth files | 4033 | 1729 |
| Expected depth files | 4033 | 1729 |
| First / last depth file | 0.tif / 1209600.tif | 0.tif / 518400.tif |
| Missing depth steps | 0 | 0 |
| Depth files off the 300 s step | 0 | 0 |
| Depth series span (h) | 336 | 144 |
| Rainfall files | 672 | 289 |
| First / last rainfall file | 20220818-S000000.tif / 20220831-S233000.tif | 20190314-S030000.tif / 20190320-S030000.tif |
| Missing rainfall steps | 0 | 0 |
| Rainfall files x 0.5 h (h) | 336 | 144.5 |

## 4. Persistence test

| Region | Test | Blocks used | RMSE all cells (m) | RMSE cells >= 0.01 m in either map (m) | Share of cells in the second RMSE | Files |
|---|---|---|---|---|---|---|
| Pakistan | Blocks of 20 | 201 of 201 | 0.027621 | 0.032681 | 71.42% | 13 trailing files unused |
| Pakistan | Blocks of 20, last 28 only | 28 of 28 | 0.001920 | 0.002391 | 64.30% | 1038000.tif to 1205700.tif |
| Pakistan | Blocks of 288 | 14 of 14 | 0.135493 | 0.158007 | 73.53% | 1 trailing files unused |
| Pakistan | Blocks of 576 | 7 of 7 | 0.213184 | 0.247653 | 74.10% | 1 trailing files unused |
| Mozambique | Blocks of 20 | 86 of 86 | 0.010261 | 0.014567 | 49.54% | 9 trailing files unused |
| Mozambique | Blocks of 288 | 6 of 6 | 0.115457 | 0.157242 | 53.90% | 1 trailing files unused |
| Mozambique | Blocks of 576 | 3 of 3 | 0.208071 | 0.283059 | 54.03% | 1 trailing files unused |

Every map after the first in a block is compared with the first. Squared errors are pooled over all blocks, maps and cells before the square root. Only complete blocks are used.

## 5. Water volume

| Volume (m3) | Pakistan | Mozambique |
|---|---|---|
| First file | 7.701628e+09 (t = 0 s) | 5.794291e+05 (t = 0 s) |
| Last file | 4.117705e+10 (t = 1209600 s) | 1.043546e+09 (t = 518400 s) |
| Largest | 4.117705e+10 (t = 1209600 s) | 1.043546e+09 (t = 518400 s) |
| Files in CSV | 4033 | 1729 |
| Check: files with non-finite values | 0 | 0 |
| Check: files with negative values | 0 | 0 |
| Check: files with another shape | 0 | 0 |

## 6. Rainfall

| Item | Pakistan | Mozambique |
|---|---|---|
| Files used | 672 of 672 | 289 of 289 |
| Mean of file means (mm/h) | 1.1702 | 1.4569 |
| Largest file mean (mm/h) | 7.5107 | 12.8978 |
| Time of largest file mean | 2022-08-23 12:00:00 | 2019-03-16 05:30:00 |
| Total, sum of mean x 0.5 h (mm) | 393.20 | 210.53 |

Unit assumed to be mm/h; the files do not state it. Means are over valid cells after a 16x average downsample. The maximum is the largest area mean, not the largest single cell.

## 7. Region summary

| Item | Pakistan | Mozambique |
|---|---|---|
| Flooded share, first file | 4.23% (0.tif) | 0.00% (0.tif) |
| Flooded share, middle file | 62.22% (604800.tif) | 41.48% (259200.tif) |
| Flooded share, last file | 53.63% (1209600.tif) | 35.00% (518400.tif) |
| Flooded cells in middle file | 222241 | 8644 |
| Median depth of flooded cells, middle file (m) | 0.4385 | 0.2483 |
| 95th percentile depth of flooded cells, middle file (m) | 2.1419 | 1.4227 |
| Elevation mean (m) | 79.380 | 35.479 |
| Elevation standard deviation (m) | 100.923 | 39.109 |
| Elevation min / max (m) | -1.50 / 1549.19 | 0.00 / 185.83 |
| DEM nodata share | 2.03% | 1.72% |
| Land cover class 1 | 2.330% | 6.359% |
| Land cover class 2 | 0.170% | 30.204% |
| Land cover class 4 | 0.327% | 1.534% |
| Land cover class 5 | 46.063% | 4.261% |
| Land cover class 7 | 3.006% | 1.034% |
| Land cover class 8 | 9.770% | 0.217% |
| Land cover class 11 | 38.334% | 56.392% |
| Land cover nodata share | 1.95% | 1.72% |

Flooded means depth of at least 0.05 m; shares are of all cells in the depth grid. Elevation and land cover use every valid 30 m cell. The dataset gives class codes but no class names.

## Not run

Nothing. Every item ran and every file was read.

Dataset files changed during the run: 0 of 14871 checked (size and modification time).
