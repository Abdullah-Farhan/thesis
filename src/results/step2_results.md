# Step 2 test

## A. Relative persistence error (frames 2-20 of each block against frame 1)

- Pakistan, all blocks: mean squared relative error 4.693192e-03; mean relative L2 error 1.301609e-02; median L2 4.751124e-03; max L2 9.530211e-01
- Pakistan, last 28 blocks (published test set): mean squared relative error 3.761591e-06; mean relative L2 error 1.745872e-03; median L2 1.457253e-03; max L2 5.012642e-03
- Mozambique, all blocks: mean squared relative error 1.695481e-02; mean relative L2 error 6.996112e-02; median L2 1.987161e-02; max L2 5.177703e-01

## B. Alignment

- Pakistan: best crop of the 30 m rasters = [37:-33, 170:-57]; mean surface step in deep water 0.0278 m
  - a deliberately wrong crop scores 1.3021 m
- Mozambique: best crop of the 30 m rasters = [150:-50, 50:-50]; mean surface step in deep water 0.2292 m
  - crop in the authors' code [150:-50, 50:-50] scores 0.2292 m
  - a deliberately wrong crop scores 3.2708 m

## C. Does flow computed from depth explain the depth changes?

Pakistan: depth change minus rain, compared with Manning flow computed from the depth maps

| Time (h) | RMS depth change minus rain (mm per 5 min) | RMS left over after Manning flow | Correlation | Coef. flow to higher col | to lower col | to higher row | to lower row | R2 of fit |
|---|---|---|---|---|---|---|---|---|
| 33.5833 | 1.2838 | 87.7436 | 0.072 | 0.0017 | 0.0008 | 0.0018 | 0.0007 | 0.007 |
| 84 | 0.6817 | 93.2110 | 0.041 | 0.0005 | 0.0002 | 0.0005 | 0.0002 | 0.002 |
| 168 | 0.6118 | 127.5509 | 0.020 | 0.0003 | 0.0001 | 0.0002 | 0.0000 | 0.001 |
| 252 | 0.2094 | 135.6987 | 0.019 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.001 |
| 319.167 | 0.1536 | 138.0629 | 0.007 | 0.0000 | 0.0000 | 0.0000 | -0.0000 | 0.000 |

Mozambique: depth change minus rain, compared with Manning flow computed from the depth maps

| Time (h) | RMS depth change minus rain (mm per 5 min) | RMS left over after Manning flow | Correlation | Coef. flow to higher col | to lower col | to higher row | to lower row | R2 of fit |
|---|---|---|---|---|---|---|---|---|
| 14.3333 | 2.2375 | 27.0659 | -0.078 | -0.0376 | -0.0228 | -0.0162 | -0.0301 | 0.096 |
| 36 | 1.2226 | 211.0288 | 0.039 | 0.0004 | 0.0003 | 0.0001 | 0.0001 | 0.001 |
| 72 | 1.2709 | 610.5664 | 0.227 | 0.0004 | 0.0009 | 0.0002 | 0.0005 | 0.057 |
| 108 | 0.6190 | 568.9665 | 0.105 | 0.0002 | 0.0001 | 0.0001 | 0.0001 | 0.011 |
| 136.75 | 0.4358 | 596.3035 | 0.077 | 0.0002 | 0.0001 | 0.0000 | 0.0000 | 0.007 |

Coefficients near 1 mean Manning flow matches the simulator in that direction; near 0 means it does not.

## D. Re-running the released solver with closed edges and no river inflow

| Region | Solver version | Hour | Relative L2 difference from published depth | Same, if depth never changed from hour 0 | RMSE (m) | Volume ratio |
|---|---|---|---|---|---|---|
| Mozambique | as released | 1 | 0.12211 | 0.50218 | 0.00005 | 1.00012 |
| Mozambique | as released | 6 | 0.64186 | 0.95563 | 0.00169 | 0.99107 |
| Mozambique | as released | 12 | 0.78395 | 0.99330 | 0.00972 | 0.97685 |
| Mozambique | as released | 24 | 0.77993 | 0.99939 | 0.09325 | 0.98148 |
| Mozambique | as released | 48 | 0.75589 | 0.99984 | 0.21606 | 0.96480 |
| Mozambique | flow limit removed | 1 | 0.12210 | 0.50218 | 0.00005 | 1.00012 |
| Mozambique | flow limit removed | 6 | 0.64148 | 0.95563 | 0.00169 | 0.99107 |
| Mozambique | flow limit removed | 12 | 0.78066 | 0.99330 | 0.00968 | 0.97685 |
| Mozambique | flow limit removed | 24 | 0.74264 | 0.99939 | 0.08879 | 0.98148 |
| Mozambique | flow limit removed | 48 | 0.76402 | 0.99984 | 0.21838 | 0.96480 |
| Pakistan | as released | 1 | 0.23648 | 1.00700 | 0.09290 | 1.00081 |
| Pakistan | as released | 3 | 0.24441 | 1.08691 | 0.09409 | 1.00079 |
| Pakistan | as released | 6 | 0.25745 | 1.12132 | 0.09922 | 1.00070 |
| Pakistan | flow limit removed | 1 | 0.28624 | 1.00700 | 0.11245 | 1.00060 |
| Pakistan | flow limit removed | 3 | 0.30059 | 1.08691 | 0.11572 | 1.00060 |
| Pakistan | flow limit removed | 6 | 0.32060 | 1.12132 | 0.12356 | 1.00054 |

A very small relative L2 difference means the flow can be regenerated with this solver.

Finished in 273 s
