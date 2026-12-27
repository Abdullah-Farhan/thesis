"""Read-only follow-up test for FloodCastBench 480 m.  Usage: python step2_test.py <dataset_root>
Writes step2_results.md next to this script. Changes nothing in the dataset.
A. relative persistence error   B. finds which DEM cells the depth grid uses
C. tests whether Manning flow computed from depth explains the depth changes
D. re-runs the authors' released solver (closed edges, no inflow) and compares it with the published depth maps
"""
import sys, time, warnings
from datetime import datetime
from pathlib import Path
import numpy as np, rasterio
warnings.filterwarnings("ignore")
ROOT = Path(sys.argv[1]).resolve(); OUT = Path(__file__).resolve().parent / "step2_results.md"
REL = ROOT / "Relevant data"
DX, STEP = 480.0, 300
# FloodCastBench paper, Table 3 (Manning n) on the dataset's land-cover codes
MANNING = {1: .035, 2: .12, 4: .08, 5: .035, 7: .375, 8: .0265, 11: .0375}
lines = []
def say(s=""):
    print(s, flush=True); lines.append(s); OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

def read(p):
    with rasterio.open(p) as s: return s.read(1)
def depth(r, sec):
    return read(ROOT / "Low-fidelity flood forecasting" / "480m" / r / f"{sec}.tif").astype("float64")
def sample(a, rr, cc):
    """Bilinear point sampling at row positions rr and column positions cc (as in the authors' code)."""
    r0 = np.clip(np.floor(rr).astype(int), 0, a.shape[0] - 2); c0 = np.clip(np.floor(cc).astype(int), 0, a.shape[1] - 2)
    fr = (rr - r0)[:, None]; fc = (cc - c0)[None]
    g = lambda i, j: a[np.ix_(r0 + i, c0 + j)].astype("float64")
    return (g(0, 0) * (1 - fr) + g(1, 0) * fr) * (1 - fc) + (g(0, 1) * (1 - fr) + g(1, 1) * fr) * fc

def persistence(r, n):
    blocks = n // 20; e = np.full((blocks, 2), np.nan)
    for b in range(blocks):
        f = [depth(r, (b * 20 + i) * STEP) for i in range(20)]
        num = sum(((x - f[0]) ** 2).sum() for x in f[1:]); den = sum((x ** 2).sum() for x in f[1:])
        if den > 0: e[b] = num / den, np.sqrt(num / den)
        if b % 50 == 0: print(f"  {r} persistence block {b}/{blocks}", flush=True)
    sets = [("all blocks", e)] + ([("last 28 blocks (published test set)", e[-28:])] if r == "Pakistan" else [])
    for name, x in sets:
        say(f"- {r}, {name}: mean squared relative error {np.nanmean(x[:, 0]):.6e}; mean relative L2 error "
            f"{np.nanmean(x[:, 1]):.6e}; median L2 {np.nanmedian(x[:, 1]):.6e}; max L2 {np.nanmax(x[:, 1]):.6e}")

def align(r, shape, dem, secs):
    """Pick the crop that makes the water surface flattest where water is deep."""
    H, W = shape; hs = [depth(r, s) for s in secs]
    def score(t, T, l, L):
        z = sample(dem, np.linspace(t, dem.shape[0] - (T - t) - 1, H), np.linspace(l, dem.shape[1] - (L - l) - 1, W))
        v = []
        for h in hs:
            s = h + z; d = h > 1.0
            for ax in (0, 1):
                a = [slice(None)] * 2; b = a[:]; a[ax] = slice(1, None); b[ax] = slice(None, -1); a, b = tuple(a), tuple(b)
                v.append(np.abs(s[a] - s[b])[d[a] & d[b]])
        v = np.concatenate(v); return v.mean() if v.size > 50 else np.inf
    T0, L0 = dem.shape[0] - 16 * H - 15, dem.shape[1] - 16 * W - 15
    best = min((score(t, T0 + 8, l, L0 + 8), t, T0 + 8, l, L0 + 8)
               for t in range(0, T0 + 9, 6) for l in range(0, L0 + 9, 6))
    for step in (3, 1, 1):
        s, t, T, l, L = best
        best = min([best] + [(score(a, A, l, L), a, A, l, L) for A in range(T0, T0 + 16)
                             for a in range(max(0, t - 4 * step), min(A, t + 4 * step) + 1, step)])
        s, t, T, l, L = best
        best = min([best] + [(score(t, T, a, A), t, T, a, A) for A in range(L0, L0 + 16)
                             for a in range(max(0, l - 4 * step), min(A, l + 4 * step) + 1, step)])
    s, t, T, l, L = best
    say(f"- {r}: best crop of the 30 m rasters = [{t}:-{T - t}, {l}:-{L - l}]; mean surface step in deep water {s:.4f} m")
    if r == "Mozambique" and T0 <= 200 < T0 + 16 and L0 <= 100 < L0 + 16:
        say(f"  - crop in the authors' code [150:-50, 50:-50] scores {score(150, 200, 50, 100):.4f} m")
    far = score((t + T0 // 2) % (T0 + 1), T0 + 8, (l + L0 // 2) % (L0 + 1), L0 + 8)
    say(f"  - a deliberately wrong crop scores {far:.4f} m")
    return np.linspace(t, dem.shape[0] - (T - t) - 1, H), np.linspace(l, dem.shape[1] - (L - l) - 1, W)

def flows(h, z, n):
    """Diffusive-wave (Manning) flow across cell faces, m2/s; positive = towards higher column / row."""
    s = h + z; q = []
    for ax in (1, 0):
        a = [slice(None)] * 2; b = a[:]; a[ax] = slice(1, None); b[ax] = slice(None, -1); a, b = tuple(a), tuple(b)
        hf = np.maximum(np.maximum(s[a], s[b]) - np.maximum(z[a], z[b]), 0); g = (s[a] - s[b]) / DX
        q.append(-np.sign(g) * hf ** (5 / 3) * np.sqrt(np.abs(g)) / n[b])
    return q
def gain(q, ax, shape):
    d = np.zeros(shape); a = [slice(None)] * 2; b = a[:]; a[ax] = slice(1, None); b[ax] = slice(None, -1)
    d[tuple(a)] += q / DX; d[tuple(b)] -= q / DX; return d

def closure(r, rr, cc, dem, secs):
    lc = read(REL / "Land use and land cover" / f"{r}.tif"); lut = np.full(256, .035, "float32")
    for k, v in MANNING.items(): lut[k] = v
    n = np.maximum(sample(lut[lc.astype("uint8")], rr, cc), .01); del lc
    z = sample(dem, rr, cc)
    rain = sorted((REL / "Rainfall" / f"{r} flood").glob("*.tif"))
    say(f"\n{r}: depth change minus rain, compared with Manning flow computed from the depth maps\n")
    say("| Time (h) | RMS depth change minus rain (mm per 5 min) | RMS left over after Manning flow | Correlation | Coef. flow to higher col | to lower col | to higher row | to lower row | R2 of fit |")
    say("|" + "---|" * 9)
    for sec in secs:
        h0, h1 = depth(r, sec), depth(r, sec + STEP)
        R = np.maximum(sample(read(rain[min(sec // 1800, len(rain) - 1)]), rr, cc), 0) / 3.6e6
        y = (h1 - h0) / STEP - R; h = (h0 + h1) / 2; qx, qy = flows(h, z, n); S = h.shape
        X = [gain(np.maximum(qx, 0), 1, S), gain(np.minimum(qx, 0), 1, S), gain(np.maximum(qy, 0), 0, S), gain(np.minimum(qy, 0), 0, S)]
        m = np.zeros(S, bool); m[2:-2, 2:-2] = True; m &= h > .05
        A = np.stack([x[m] for x in X], 1); b = y[m]; tot = A.sum(1)
        co = np.linalg.lstsq(A, b, rcond=None)[0]; k = 1000 * STEP; rms = lambda v: np.sqrt((v ** 2).mean()) * k
        say(f"| {sec / 3600:g} | {rms(b):.4f} | {rms(b - tot):.4f} | {np.corrcoef(b, tot)[0, 1]:.3f} | "
            + " | ".join(f"{c:.4f}" for c in co) + f" | {1 - ((b - A @ co) ** 2).sum() / (b ** 2).sum():.3f} |")

def rerun(r, rr, cc, dem, hours, checks, clip):
    """NumPy port of the released FloodCastBench solver (hydraulics/saint_venant.py, main.py), theta 0.7."""
    G, th = 9.8, .7; z = sample(dem, rr, cc); h = depth(r, 0)
    lc = read(REL / "Land use and land cover" / f"{r}.tif"); lut = np.full(256, .035, "float32")
    for k, v in MANNING.items(): lut[k] = v
    n = np.maximum(sample(lut[lc.astype("uint8")], rr, cc), .01); del lc
    rain = sorted((REL / "Rainfall" / f"{r} flood").glob("*.tif"))
    qx, qy = np.zeros((h.shape[0], h.shape[1] - 1)), np.zeros((h.shape[0] - 1, h.shape[1])); res = []; t = 0.0
    def smooth(q):
        p = np.pad(q, ((0, 0), (1, 1)), "edge"); return th * q + (1 - th) / 2 * (p[:, :-2] + p[:, 2:])
    def cross(q, pad):
        p = np.pad(q, pad); return (p[1:, 1:] + p[:-1, 1:] + p[1:, :-1] + p[:-1, :-1]) / 4
    for k in range(int(hours * 12)):
        if k % 6 == 0: R = np.maximum(sample(read(rain[min(k // 6, len(rain) - 1)]), rr, cc), 0) / 3.6e6
        end = (k + 1) * STEP
        while t < end - 1e-6:
            dt = min(end - t, .7 * DX / (9.80616 + max(h.max(), .01))); s = h + z
            hx = np.maximum(np.maximum(s[:, 1:], s[:, :-1]) - np.maximum(z[:, 1:], z[:, :-1]), 1e-7)
            hy = np.maximum(np.maximum(s[1:], s[:-1]) - np.maximum(z[1:], z[:-1]), 1e-7)
            ay, ax = cross(qy, ((1, 1), (0, 0))), cross(qx, ((0, 0), (1, 1)))
            nx = (smooth(qx) - G * dt * hx * (s[:, 1:] - s[:, :-1]) / DX) / (1 + G * dt * n[:, :-1] ** 2 * np.sqrt(qx ** 2 + ay ** 2 + 1e-8) / hx ** (7 / 3))
            ny = (smooth(qy.T).T - G * dt * hy * (s[1:] - s[:-1]) / DX) / (1 + G * dt * n[:-1] ** 2 * np.sqrt(qy ** 2 + ax ** 2 + 1e-8) / hy ** (7 / 3))
            h = np.maximum(h + dt * R - dt * (np.diff(np.pad(nx, ((0, 0), (1, 1))), axis=1) + np.diff(np.pad(ny, ((1, 1), (0, 0))), axis=0)) / DX, 0)
            qx, qy = (np.maximum(nx, 0), np.maximum(ny, 0)) if clip else (nx, ny); t += dt
        if not np.isfinite(h).all(): raise RuntimeError(f"unstable at {end} s")
        if end / 3600 in checks:
            p = depth(r, end); base = depth(r, 0)
            say(f"| {r} | {'as released' if clip else 'flow limit removed'} | {end / 3600:g} | {np.sqrt(((h - p) ** 2).sum() / (p ** 2).sum()):.5f} | "
                f"{np.sqrt(((base - p) ** 2).sum() / (p ** 2).sum()):.5f} | {np.sqrt(((h - p) ** 2).mean()):.5f} | {h.sum() / p.sum():.5f} |")

t0 = time.time(); say("# Step 2 test\n\n## A. Relative persistence error (frames 2-20 of each block against frame 1)\n")
info = {}
for r in ("Pakistan", "Mozambique"):
    try:
        d = ROOT / "Low-fidelity flood forecasting" / "480m" / r
        n = len(list(d.glob("*.tif"))); info[r] = (n, depth(r, 0).shape); persistence(r, n)
    except Exception as e: say(f"- NOT RUN {r}: {type(e).__name__}: {e}")
say("\n## B. Alignment\n"); grid = {}
for r in info:
    try:
        n, shp = info[r]; dem = read(REL / "DEM" / f"{r}_DEM.tif").astype("float32"); last = (n - 1) * STEP
        dem[~(dem > -2000)] = np.nan; dem[np.isnan(dem)] = np.nanmax(dem) + 30
        grid[r] = (*align(r, shp, dem, [last // 2 // STEP * STEP, last]), dem)
    except Exception as e: say(f"- NOT RUN {r}: {type(e).__name__}: {e}")
say("\n## C. Does flow computed from depth explain the depth changes?")
for r in grid:
    try:
        last = (info[r][0] - 1) * STEP; closure(r, *grid[r], [int(last * f) // STEP * STEP for f in (.1, .25, .5, .75, .95)])
    except Exception as e: say(f"- NOT RUN {r}: {type(e).__name__}: {e}")
say("\nCoefficients near 1 mean Manning flow matches the simulator in that direction; near 0 means it does not.")
say("\n## D. Re-running the released solver with closed edges and no river inflow\n")
say("| Region | Solver version | Hour | Relative L2 difference from published depth | Same, if depth never changed from hour 0 | RMSE (m) | Volume ratio |\n|" + "---|" * 7)
for r, hours, checks in (("Mozambique", 48, (1, 6, 12, 24, 48)), ("Pakistan", 6, (1, 3, 6))):
    for clip in (True, False):
        try:
            if r in grid: rerun(r, *grid[r], hours, checks, clip)
        except Exception as e: say(f"| {r} | NOT RUN: {type(e).__name__}: {e} |")
say("\nA very small relative L2 difference means the flow can be regenerated with this solver.")
say(f"\nFinished in {time.time() - t0:.0f} s")