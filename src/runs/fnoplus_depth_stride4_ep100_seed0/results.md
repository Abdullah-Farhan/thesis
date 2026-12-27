# Reproduction of FNO+

Run `fnoplus_depth_stride4_ep100_seed0`, 2.47 h of training on NVIDIA GeForce GTX 1050, PyTorch 2.7.1+cu126.

Trained on every 4 grid cells, scored on the full grid. Values are means over 20-step samples (frames 2 to 20).

| Data | Forecast | Relative L2 (paper: RMSE) | NSE | r | CSI 0.001 m | CSI 0.01 m | RMSE (m) |
|---|---|---|---|---|---|---|---|
| Pakistan, days 11-12 | This run | 0.001864 | 0.999995 | 0.999998 | 0.950832 | 0.992658 | 0.001792 |
| Pakistan, days 11-12 | Persistence | 0.002018 | 0.999994 | 0.999997 | 0.998204 | 0.996673 | 0.001939 |
| Pakistan, days 13-14 | This run | 0.002035 | 0.999994 | 0.999997 | 0.934575 | 0.990057 | 0.002005 |
| Pakistan, days 13-14 | Persistence | 0.001746 | 0.999995 | 0.999998 | 0.998330 | 0.996393 | 0.001722 |
| Pakistan | Paper, FNO+ | 0.002107 | 0.999994 | 0.999997 | 0.976716 | 0.993993 | not given |
| Mozambique, all | This run | 0.133139 | 0.714710 | 0.954152 | 0.795963 | 0.903987 | 0.008692 |
| Mozambique, all | Persistence | 0.069961 | 0.975737 | 0.992417 | 0.966451 | 0.925173 | 0.008471 |
| Mozambique | Paper, FNO+ | 0.078633 | 0.955450 | 0.985521 | 0.934028 | 0.912712 | not given |
