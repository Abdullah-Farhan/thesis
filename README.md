# FloodCastBench: data audit and FNO+ reproduction

Thesis code for checking the 480 m Pakistan (2022) and Mozambique (2019) flood data in FloodCastBench, and for a reduced-cost reproduction of its FNO+ baseline (Xu et al. 2025, *Scientific Data* 12:431).

The dataset is not included. The scripts only read it and never change it.

## Setup

Run with Python 3.13, NumPy 2.5.5, rasterio 1.5.2 and PyTorch 2.7.1 (CUDA 12.6). PyTorch is needed only for `reproduce_fno.py`.

```
pip install numpy rasterio torch
```

Download FloodCastBench separately. The scripts expect this layout, where `<dataset_root>` is the top folder:

```
<dataset_root>/
  Low-fidelity flood forecasting/480m/{Pakistan,Mozambique}/*.tif
  Relevant data/DEM/
  Relevant data/Georeferenced files/
  Relevant data/Land use and land cover/
  Relevant data/Rainfall/{Pakistan flood,Mozambique flood}/*.tif
```

## What to run

| Report | Command | Saved results |
|---|---|---|
| E1: data checks and water balance | `python src/audit_script.py <dataset_root>` | [audit_results.md](src/results/audit_results.md), `volume_*.csv` and `rain_*.csv` in [src/results](src/results) |
| E2 and E4: persistence and flow test | `python src/step2_test.py <dataset_root>` | [step2_results.md](src/results/step2_results.md) |
| E5: simulation re-run | `python src/step3_match.py <dataset_root>` | [step3_results.md](src/results/step3_results.md) |
| FNO+ reproduction | `python src/reproduce_fno.py <dataset_root> --stride 4` | [results.md](src/runs/fnoplus_depth_stride4_ep100_seed0/results.md) |

The first three scripts write their output next to themselves, in `src/`. The copies in `src/results/` are the saved runs.

`src/flood.py` is a separate audit script. It writes `floodcast_audit_report.md` to the current folder; that report is not included here.

src/g1_experiment.py is the planned 24-hour model with the water-balance loss. It has been tested on small artificial floods only, and has not been trained on FloodCastBench.

### FNO+ reproduction

Add `--check` first for a short test of data, memory and speed. Training resumes from the last finished epoch if you run the same command again. The saved run took 2.47 h of training on a GeForce GTX 1050.

The first run builds a data cache of about 6.5 GB in `src/runs/cache/`. The cache and the model checkpoint are not in this repository.

This is not an exact replication: the model is trained on every 4th grid cell and scored on the full 480 m grid. The docstring in `reproduce_fno.py` lists the other choices the paper does not specify.

## FNO+ results

Relative L2 error, lower is better. Persistence means the first map of each 20-step sample is used as the forecast for the rest.

| Data | This run | Persistence | Paper, FNO+ |
|---|---|---|---|
| Pakistan, days 13-14 (test) | 0.002035 | 0.001746 | 0.002107 |
| Mozambique (not used in training) | 0.133139 | 0.069961 | 0.078633 |

On both sets, persistence has a lower error than this run and than the paper's reported value.
