# Step 3: matching the published simulation

## Mozambique, error after 3 h

| Setting changed | Relative L2 | Volume ratio | Kept |
|---|---|---|---|
| released solver | 0.371338 | 0.997480 | start |
| terrain point, flow limit True, alpha 1.5 | 0.371349 | 0.997480 | |
| terrain point, flow limit True, alpha 0.7 | 0.371338 | 0.997480 | |
| terrain point, flow limit True, alpha 0.35 | 0.371351 | 0.997480 | |
| terrain point, flow limit True, alpha 0.2 | 0.371380 | 0.997480 | |
| terrain point, flow limit False, alpha 1.5 | 0.371387 | 0.997480 | |
| terrain point, flow limit False, alpha 0.7 | 0.371367 | 0.997480 | |
| terrain point, flow limit False, alpha 0.35 | 0.371360 | 0.997480 | |
| terrain point, flow limit False, alpha 0.2 | 0.371359 | 0.997480 | |
| terrain block mean, flow limit True, alpha 1.5 | 0.400179 | 0.997480 | |
| terrain block mean, flow limit True, alpha 0.7 | 0.400189 | 0.997480 | |
| terrain block mean, flow limit True, alpha 0.35 | 0.400123 | 0.997480 | |
| terrain block mean, flow limit True, alpha 0.2 | 0.400011 | 0.997480 | |
| terrain block mean, flow limit False, alpha 1.5 | 0.399894 | 0.997480 | |
| terrain block mean, flow limit False, alpha 0.7 | 0.399917 | 0.997480 | |
| terrain block mean, flow limit False, alpha 0.35 | 0.399888 | 0.997480 | |
| terrain block mean, flow limit False, alpha 0.2 | 0.399827 | 0.997480 | |
| terrain stride, flow limit True, alpha 1.5 | 0.406360 | 0.997480 | |
| terrain stride, flow limit True, alpha 0.7 | 0.406372 | 0.997480 | |
| terrain stride, flow limit True, alpha 0.35 | 0.406294 | 0.997480 | |
| terrain stride, flow limit True, alpha 0.2 | 0.406159 | 0.997480 | |
| terrain stride, flow limit False, alpha 1.5 | 0.406026 | 0.997480 | |
| terrain stride, flow limit False, alpha 0.7 | 0.406049 | 0.997480 | |
| terrain stride, flow limit False, alpha 0.35 | 0.406002 | 0.997480 | |
| terrain stride, flow limit False, alpha 0.2 | 0.405910 | 0.997480 | |
| terrain stride centre, flow limit True, alpha 1.5 | 0.401564 | 0.997480 | |
| terrain stride centre, flow limit True, alpha 0.7 | 0.401577 | 0.997480 | |
| terrain stride centre, flow limit True, alpha 0.35 | 0.401524 | 0.997480 | |
| terrain stride centre, flow limit True, alpha 0.2 | 0.401426 | 0.997480 | |
| terrain stride centre, flow limit False, alpha 1.5 | 0.401311 | 0.997480 | |
| terrain stride centre, flow limit False, alpha 0.7 | 0.401330 | 0.997480 | |
| terrain stride centre, flow limit False, alpha 0.35 | 0.401293 | 0.997480 | |
| terrain stride centre, flow limit False, alpha 0.2 | 0.401220 | 0.997480 | |
| terrain nearest, flow limit True, alpha 1.5 | 0.371303 | 0.997480 | |
| terrain nearest, flow limit True, alpha 0.7 | 0.371291 | 0.997480 | |
| terrain nearest, flow limit True, alpha 0.35 | 0.371307 | 0.997480 | |
| terrain nearest, flow limit True, alpha 0.2 | 0.371338 | 0.997480 | |
| terrain nearest, flow limit False, alpha 1.5 | 0.371249 | 0.997480 | |
| terrain nearest, flow limit False, alpha 0.7 | 0.371227 | 0.997480 | |
| terrain nearest, flow limit False, alpha 0.35 | 0.371219 | 0.997480 | |
| terrain nearest, flow limit False, alpha 0.2 | 0.371218 | 0.997480 | |
| best start: terrain nearest, flow limit False, alpha 0.2 | 0.371218 | | yes |
| dtype = float32 | 0.371218 | 0.997480 |  |
| dem = block mean | 0.399827 | 0.997480 |  |
| dem = stride | 0.405910 | 0.997480 |  |
| dem = stride centre | 0.401220 | 0.997480 |  |
| rough = block mean | 0.375411 | 0.997480 |  |
| rough = nearest | 0.371645 | 0.997480 |  |
| rough = 0.05 everywhere | 0.373206 | 0.997480 |  |
| rough = 0.035 everywhere | 0.372844 | 0.997480 |  |
| theta = 1.0 | 0.371212 | 0.997480 |  |
| theta = 0.9 | 0.371213 | 0.997480 |  |
| theta = 0.8 | 0.371215 | 0.997480 |  |
| theta = 0.5 | 0.371224 | 0.997480 |  |
| alpha = 1.5 | 0.371249 | 0.997480 |  |
| alpha = 1.0 | 0.371235 | 0.997480 |  |
| alpha = 0.5 | 0.371222 | 0.997480 |  |
| alpha = 0.35 | 0.371219 | 0.997480 |  |
| alpha = 0.1 | 0.371224 | 0.997480 |  |
| dtmax = 10.0 | 0.371218 | 0.997480 |  |
| dtmax = 5.0 | 0.371224 | 0.997480 |  |
| dx = 484.0 | 0.371259 | 0.997480 |  |
| dx = 30.0 | 0.955062 | 0.997480 |  |
| sync = 30 | 0.371222 | 0.997480 |  |
| friction = face mean | 0.371956 | 0.997480 |  |
| friction = other cell | 0.375636 | 0.997480 |  |
| shift = (1, 0) | 0.375381 | 0.997480 |  |
| shift = (-1, 0) | 0.375346 | 0.997480 |  |
| shift = (0, 1) | 0.378639 | 0.997480 |  |
| shift = (0, -1) | 0.379070 | 0.997480 |  |
| shift = (4, 0) | 0.385720 | 0.997480 |  |
| shift = (-4, 0) | 0.383984 | 0.997480 |  |
| shift = (0, 4) | 0.393039 | 0.997480 |  |
| shift = (0, -4) | 0.399020 | 0.997480 |  |
| shift = (8, 0) | 0.398778 | 0.997480 |  |
| shift = (-8, 0) | 0.393212 | 0.997480 |  |
| shift = (0, 8) | 0.398560 | 0.997480 |  |
| shift = (0, -8) | 0.405837 | 0.997480 |  |

Best settings: `{'dtype': 'float64', 'theta': 0.7, 'dem': 'nearest', 'rough': 'point', 'clip': False, 'alpha': 0.2, 'dtmax': 300.0, 'dx': 480.0, 'sync': 300, 'friction': 'released', 'shift': (0, 0)}`

| Hour | Relative L2 | RMSE (m) | Volume ratio |
|---|---|---|---|
| 1 | 0.121633 | 0.000054 | 1.000116 |
| 6 | 0.641388 | 0.001691 | 0.991074 |
| 12 | 0.781015 | 0.009681 | 0.976854 |
| 24 | 0.737029 | 0.088120 | 0.981479 |

## Pakistan, error after 1 h

| Setting changed | Relative L2 | Volume ratio | Kept |
|---|---|---|---|
| released solver | 0.236485 | 1.000807 | start |
| terrain point, flow limit True, alpha 1.5 | 0.304166 | 1.027126 | |
| terrain point, flow limit True, alpha 0.7 | 0.236485 | 1.000807 | |
| terrain point, flow limit True, alpha 0.35 | 0.228442 | 1.003170 | |
| terrain point, flow limit True, alpha 0.2 | 0.224888 | 1.006368 | |
| terrain point, flow limit False, alpha 1.5 | 0.331908 | 1.045905 | |
| terrain point, flow limit False, alpha 0.7 | 0.286239 | 1.000602 | |
| terrain point, flow limit False, alpha 0.35 | 0.274459 | 1.003224 | |
| terrain point, flow limit False, alpha 0.2 | 0.259410 | 1.008164 | |
| terrain block mean, flow limit True, alpha 1.5 | 0.472513 | 1.033600 | |
| terrain block mean, flow limit True, alpha 0.7 | 0.418975 | 1.000771 | |
| terrain block mean, flow limit True, alpha 0.35 | 0.413915 | 1.003863 | |
| terrain block mean, flow limit True, alpha 0.2 | 0.409893 | 1.007724 | |
| terrain block mean, flow limit False, alpha 1.5 | 0.509546 | 1.065758 | |
| terrain block mean, flow limit False, alpha 0.7 | 0.444605 | 1.000469 | |
| terrain block mean, flow limit False, alpha 0.35 | 0.438491 | 1.002864 | |
| terrain block mean, flow limit False, alpha 0.2 | 0.430417 | 1.008013 | |
| terrain stride, flow limit True, alpha 1.5 | 0.613065 | 1.020198 | |
| terrain stride, flow limit True, alpha 0.7 | 0.592563 | 1.000763 | |
| terrain stride, flow limit True, alpha 0.35 | 0.590825 | 1.003819 | |
| terrain stride, flow limit True, alpha 0.2 | 0.588841 | 1.008067 | |
| terrain stride, flow limit False, alpha 1.5 | 0.624098 | 1.026973 | |
| terrain stride, flow limit False, alpha 0.7 | 0.603073 | 1.000456 | |
| terrain stride, flow limit False, alpha 0.35 | 0.600467 | 1.002451 | |
| terrain stride, flow limit False, alpha 0.2 | 0.596675 | 1.007182 | |
| terrain stride centre, flow limit True, alpha 1.5 | 0.474631 | 1.014282 | |
| terrain stride centre, flow limit True, alpha 0.7 | 0.457811 | 1.000819 | |
| terrain stride centre, flow limit True, alpha 0.35 | 0.452845 | 1.003577 | |
| terrain stride centre, flow limit True, alpha 0.2 | 0.449336 | 1.007213 | |
| terrain stride centre, flow limit False, alpha 1.5 | 0.495671 | 1.020169 | |
| terrain stride centre, flow limit False, alpha 0.7 | 0.481157 | 1.000525 | |
| terrain stride centre, flow limit False, alpha 0.35 | 0.475590 | 1.002775 | |
| terrain stride centre, flow limit False, alpha 0.2 | 0.468521 | 1.007673 | |
| terrain nearest, flow limit True, alpha 1.5 | 0.394943 | 1.037079 | |
| terrain nearest, flow limit True, alpha 0.7 | 0.248716 | 1.000806 | |
| terrain nearest, flow limit True, alpha 0.35 | 0.240428 | 1.003181 | |
| terrain nearest, flow limit True, alpha 0.2 | 0.236695 | 1.006389 | |
| terrain nearest, flow limit False, alpha 1.5 | 0.356069 | 1.052042 | |
| terrain nearest, flow limit False, alpha 0.7 | 0.295701 | 1.000590 | |
| terrain nearest, flow limit False, alpha 0.35 | 0.284527 | 1.003192 | |
| terrain nearest, flow limit False, alpha 0.2 | 0.270677 | 1.008117 | |
| best start: terrain point, flow limit True, alpha 0.2 | 0.224888 | | yes |
| dtype = float32 | 0.224889 | 1.006367 |  |
| dem = block mean | 0.409893 | 1.007724 |  |
| dem = stride | 0.588841 | 1.008067 |  |
| dem = stride centre | 0.449336 | 1.007213 |  |
| dem = nearest | 0.236695 | 1.006389 |  |
| rough = block mean | 0.221983 | 1.006053 | yes |
| rough = nearest | 0.225139 | 1.006432 |  |
| rough = 0.05 everywhere | 0.193903 | 1.004635 | yes |
| rough = 0.035 everywhere | 0.226082 | 1.006692 |  |
| clip = False | 0.220837 | 1.005763 |  |
| theta = 1.0 | 0.224227 | 1.000213 |  |
| theta = 0.9 | 0.211093 | 1.000975 |  |
| theta = 0.8 | 0.201755 | 1.002856 |  |
| theta = 0.5 | 0.182413 | 1.007110 | yes |
| alpha = 1.5 | 0.494484 | 1.106647 |  |
| alpha = 1.0 | 0.202224 | 1.000576 |  |
| alpha = 0.5 | 0.186511 | 1.002391 |  |
| alpha = 0.35 | 0.182356 | 1.004042 |  |
| alpha = 0.1 | 0.204351 | 1.010388 |  |
| dtmax = 10.0 | 0.182413 | 1.007110 |  |
| dtmax = 5.0 | 0.182413 | 1.007110 |  |
| dx = 484.0 | 0.181769 | 1.007095 |  |
| dx = 30.0 | 0.550462 | 1.019715 |  |
| sync = 30 | 0.181472 | 1.007209 | yes |
| friction = face mean | 0.181472 | 1.007209 |  |
| friction = other cell | 0.181472 | 1.007209 |  |
| shift = (1, 0) | 0.217718 | 1.006920 |  |
| shift = (-1, 0) | 0.219144 | 1.007174 |  |
| shift = (0, 1) | 0.220332 | 1.007129 |  |
| shift = (0, -1) | 0.220196 | 1.007282 |  |
| shift = (4, 0) | 0.336911 | 1.006121 |  |
| shift = (-4, 0) | 0.339808 | 1.007407 |  |
| shift = (0, 4) | 0.343351 | 1.006579 |  |
| shift = (0, -4) | 0.360767 | 1.007322 |  |
| shift = (8, 0) | 0.427361 | 1.005711 |  |
| shift = (-8, 0) | 0.432182 | 1.008124 |  |
| shift = (0, 8) | 0.448286 | 1.005903 |  |
| shift = (0, -8) | 0.470102 | 1.008290 |  |
| dtype = float32 | 0.181472 | 1.007207 |  |
| dem = block mean | 0.381426 | 1.008344 |  |
| dem = stride | 0.566128 | 1.008758 |  |
| dem = stride centre | 0.425542 | 1.007888 |  |
| dem = nearest | 0.194677 | 1.007207 |  |
| rough = block mean | 0.205844 | 1.008789 |  |
| rough = nearest | 0.208415 | 1.009153 |  |
| rough = 0.035 everywhere | 0.209089 | 1.009510 |  |
| rough = point | 0.208191 | 1.009092 |  |
| clip = False | 0.203057 | 1.010390 |  |
| theta = 1.0 | 0.225095 | 1.000213 |  |
| theta = 0.9 | 0.211140 | 1.001131 |  |
| theta = 0.8 | 0.201293 | 1.003157 |  |
| theta = 0.7 | 0.193131 | 1.004924 |  |
| alpha = 1.5 | 0.407929 | 1.051593 |  |
| alpha = 1.0 | 0.195146 | 1.001031 |  |
| alpha = 0.5 | 0.184073 | 1.002793 |  |
| alpha = 0.35 | 0.181336 | 1.004340 |  |
| alpha = 0.1 | 0.204913 | 1.010388 |  |
| alpha = 0.7 | 0.191293 | 1.001437 |  |
| dtmax = 10.0 | 0.181472 | 1.007209 |  |
| dtmax = 5.0 | 0.181472 | 1.007209 |  |
| dx = 484.0 | 0.180392 | 1.007148 | yes |
| dx = 30.0 | 0.550400 | 1.019720 |  |
| sync = 300 | 0.181769 | 1.007095 |  |
| friction = face mean | 0.180392 | 1.007148 |  |
| friction = other cell | 0.180392 | 1.007148 |  |
| shift = (1, 0) | 0.216720 | 1.006849 |  |
| shift = (-1, 0) | 0.218089 | 1.007098 |  |
| shift = (0, 1) | 0.219405 | 1.007069 |  |
| shift = (0, -1) | 0.219191 | 1.007214 |  |
| shift = (4, 0) | 0.336182 | 1.006103 |  |
| shift = (-4, 0) | 0.339087 | 1.007391 |  |
| shift = (0, 4) | 0.342655 | 1.006532 |  |
| shift = (0, -4) | 0.360009 | 1.007235 |  |
| shift = (8, 0) | 0.426655 | 1.005688 |  |
| shift = (-8, 0) | 0.431967 | 1.008092 |  |
| shift = (0, 8) | 0.447645 | 1.005847 |  |
| shift = (0, -8) | 0.469939 | 1.008283 |  |

Best settings: `{'dtype': 'float64', 'theta': 0.5, 'dem': 'point', 'rough': '0.05 everywhere', 'clip': True, 'alpha': 0.2, 'dtmax': 300.0, 'dx': 484.0, 'sync': 30, 'friction': 'released', 'shift': (0, 0)}`

| Hour | Relative L2 | RMSE (m) | Volume ratio |
|---|---|---|---|
| 1 | 0.180392 | 0.070865 | 1.007148 |
| 3 | 0.202142 | 0.077821 | 1.007351 |
| 6 | 0.214225 | 0.082561 | 1.006576 |

The regions were run at the same time: Mozambique finished in 105 s, Pakistan in 3218 s.
