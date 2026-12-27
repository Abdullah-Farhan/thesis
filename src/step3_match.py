"""Read-only. Finds which solver settings reproduce the published FloodCastBench 480 m depth maps.
Usage: python step3_match.py <dataset_root>     Writes step3_results.md next to this script.
Starts from the authors' released solver and changes one setting at a time, keeping what helps.
"""
import sys, time, warnings
from pathlib import Path
import numpy as np, rasterio
warnings.filterwarnings("ignore")
CROP = {"Pakistan": (37, 33, 170, 57), "Mozambique": (150, 50, 50, 50)}   # rows top, bottom, cols left, right (step 2)
TABLE = {1: .035, 2: .12, 4: .08, 5: .035, 7: .375, 8: .0265, 11: .0375}  # paper, Table 3
STEP = 300
BASE = dict(dtype="float64", theta=.7, dem="point", rough="point", clip=True, alpha=.7, dtmax=300., dx=480., sync=300, friction="released", shift=(0, 0))
TRY = dict(dtype=["float32"], dem=["block mean", "stride", "stride centre", "nearest"], rough=["block mean", "nearest", "0.05 everywhere", "0.035 everywhere"],
           clip=[False], theta=[1., .9, .8, .5], alpha=[1.5, 1., .5, .35, .2, .1], dtmax=[10., 5.], dx=[484., 30.], sync=[30], friction=["face mean", "other cell"],
           shift=[(1, 0), (-1, 0), (0, 1), (0, -1), (4, 0), (-4, 0), (0, 4), (0, -4), (8, 0), (-8, 0), (0, 8), (0, -8)])

def read(p):
    with rasterio.open(p) as s: return s.read(1)
def bil(a, rr, cc):
    r0 = np.clip(np.floor(rr).astype(int), 0, a.shape[0] - 2); c0 = np.clip(np.floor(cc).astype(int), 0, a.shape[1] - 2)
    fr = (rr - r0)[:, None]; fc = (cc - c0)[None]; g = lambda i, j: a[np.ix_(r0 + i, c0 + j)].astype("float64")
    return (g(0, 0) * (1 - fr) + g(1, 0) * fr) * (1 - fc) + (g(0, 1) * (1 - fr) + g(1, 1) * fr) * fc
def coarse(a, crop, shape, how, shift=(0, 0)):
    """30 m array -> 480 m grid, in the ways the authors could have done it."""
    H, W = shape; t, b, l, r = crop; t += shift[0]; b -= shift[0]; l += shift[1]; r -= shift[1]
    if how == "point": return bil(a, np.linspace(t, a.shape[0] - b - 1, H), np.linspace(l, a.shape[1] - r - 1, W))
    if how == "nearest": return a[np.ix_(np.rint(np.linspace(t, a.shape[0] - b - 1, H)).astype(int), np.rint(np.linspace(l, a.shape[1] - r - 1, W)).astype(int))].astype("float64")
    if how.startswith("stride"):
        k = 8 if "centre" in how else 0; return a[t + k:, l + k:][::16, ::16][:H, :W].astype("float64")
    return a[t:t + 16 * H, l:l + 16 * W].reshape(H, 16, W, 16).mean((1, 3), dtype="float64")

def solve(h, z, n, rain, frames, c):
    """Released solver (saint_venant.py + main.py), closed edges. Yields (second, depth, qx, qy) every 300 s."""
    F = np.dtype(c["dtype"]).type; h, z, n = (x.astype(F) for x in (h, z, n)); G = F(9.8); th = F(c["theta"]); dx = F(c["dx"])
    if c["friction"] == "released": n2x, n2y = n[:, :-1] ** 2, n[:-1] ** 2
    elif c["friction"] == "other cell": n2x, n2y = n[:, 1:] ** 2, n[1:] ** 2
    else: n2x, n2y = ((n[:, 1:] + n[:, :-1]) / 2) ** 2, ((n[1:] + n[:-1]) / 2) ** 2
    zx, zy = np.maximum(z[:, 1:], z[:, :-1]), np.maximum(z[1:], z[:-1]); H, W = h.shape
    qx, qy = np.zeros((H, W - 1), F), np.zeros((H - 1, W), F); t = 0.; e = F(1e-8); lo = F(1e-7); p73 = F(7 / 3)
    def sm(q):
        p = np.pad(q, ((0, 0), (1, 1)), "edge"); return th * q + (1 - th) / 2 * (p[:, :-2] + p[:, 2:])
    def cr(q, pad):
        p = np.pad(q, pad); return (p[1:, 1:] + p[:-1, 1:] + p[1:, :-1] + p[:-1, :-1]) * F(.25)
    for k in range(frames):
        R = rain(k // 6).astype(F)
        for end in range(k * STEP + c["sync"], (k + 1) * STEP + 1, c["sync"]):
            while t < end - 1e-3:
                d = min(end - t, c["dtmax"], c["alpha"] * c["dx"] / (9.80616 + max(float(h.max()), .01))); dt = F(d); s = h + z
                hx = np.maximum(np.maximum(s[:, 1:], s[:, :-1]) - zx, lo); hy = np.maximum(np.maximum(s[1:], s[:-1]) - zy, lo)
                ay, ax = cr(qy, ((1, 1), (0, 0))), cr(qx, ((0, 0), (1, 1)))
                nx = (sm(qx) - G * dt * hx * ((s[:, 1:] - s[:, :-1]) / dx)) / (1 + G * dt * n2x * np.sqrt(qx * qx + ay * ay + e) / hx ** p73)
                ny = (sm(qy.T).T - G * dt * hy * ((s[1:] - s[:-1]) / dx)) / (1 + G * dt * n2y * np.sqrt(qy * qy + ax * ax + e) / hy ** p73)
                h = h + dt * R; h[:, :-1] -= dt / dx * nx; h[:, 1:] += dt / dx * nx; h[:-1] -= dt / dx * ny; h[1:] += dt / dx * ny
                h = np.maximum(h, F(0)); qx, qy = (np.maximum(nx, F(0)), np.maximum(ny, F(0))) if c["clip"] else (nx, ny); t += d
        if not np.isfinite(h).all(): raise FloatingPointError("unstable")
        yield (k + 1) * STEP, h, qx, qy

class Region:
    def __init__(s, root, r):
        rel = root / "Relevant data"; s.r = r; s.d = root / "Low-fidelity flood forecasting" / "480m" / r; s.crop = CROP[r]
        s.h0 = read(s.d / "0.tif"); s.shape = s.h0.shape
        s.dem = read(rel / "DEM" / f"{r}_DEM.tif").astype("float32"); bad = ~(s.dem > -2000); s.dem[bad] = s.dem[~bad].max() + 30
        lut = np.full(256, .035, "float32")
        for k, v in TABLE.items(): lut[k] = v
        s.man = lut[read(rel / "Land use and land cover" / f"{r}.tif").astype("uint8")]
        s.files = sorted((rel / "Rainfall" / f"{r} flood").glob("*.tif")); s.cache = {}; s.zc = {}
    def rain(s, k):
        if k not in s.cache: s.cache[k] = np.maximum(coarse(read(s.files[k]), s.crop, s.shape, "point"), 0) / 3.6e6
        return s.cache[k]
    def run(s, c, frames, marks):
        key = (c["dem"], c["shift"])
        if key not in s.zc: s.zc[key] = coarse(s.dem, s.crop, s.shape, *key)
        z = s.zc[key]; f = c["rough"]
        n = np.full(s.shape, float(f.split()[0])) if "everywhere" in f else coarse(s.man, s.crop, s.shape, f, c["shift"])
        out = []
        for sec, h, _, _ in solve(s.h0, z, n, s.rain, frames, c):
            if sec in marks:
                p = read(s.d / f"{sec}.tif").astype("float64"); e = h - p
                out.append((sec / 3600, np.sqrt((e ** 2).sum() / (p ** 2).sum()), np.sqrt((e ** 2).mean()), h.sum(dtype="float64") / p.sum()))
        return out

def main():
    root = Path(sys.argv[1]).resolve(); path = Path(__file__).resolve().parent / "step3_results.md"; lines = []; t0 = time.time()
    def say(x=""):
        print(x, flush=True); lines.append(x); path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    say("# Step 3: matching the published simulation\n")
    for r, frames in (("Mozambique", 36), ("Pakistan", 12)):
        try:
            g = Region(root, r); c = dict(BASE)
            def score(c):
                try: return g.run(c, frames, {frames * STEP})[0]
                except FloatingPointError: return (0, np.inf, np.inf, np.nan)
            say(f"\n## {r}, error after {frames / 12:g} h\n\n| Setting changed | Relative L2 | Volume ratio | Kept |\n|---|---|---|---|")
            b = score(c); best = b[1]; say(f"| released solver | {best:.6f} | {b[3]:.6f} | start |")
            starts = []
            for dem in [BASE["dem"]] + TRY["dem"]:
                for clip in (True, False):
                    for a in (1.5, .7, .35, .2):
                        q = {**BASE, "dem": dem, "clip": clip, "alpha": a}; x = score(q); starts.append((x[1], len(starts), q))
                        say(f"| terrain {dem}, flow limit {clip}, alpha {a} | {x[1]:.6f} | {x[3]:.6f} | |")
            starts.sort(); best, _, c = starts[0]; c = dict(c); say(f"| best start: terrain {c['dem']}, flow limit {c['clip']}, alpha {c['alpha']} | {best:.6f} | | yes |")
            for sweep in (1, 2, 3):
                before = best
                for k, vals in TRY.items():
                    pick = None
                    for v in vals + ([BASE[k]] if sweep > 1 else []):
                        if v == c[k]: continue
                        x = score({**c, k: v}); ok = x[1] < best * .995
                        say(f"| {k} = {v} | {x[1]:.6f} | {x[3]:.6f} | {'yes' if ok else ''} |")
                        if ok: best, pick = x[1], v
                    if pick is not None: c[k] = pick
                if best > before * .98 or best < 1e-4: break
            say(f"\nBest settings: `{c}`\n\n| Hour | Relative L2 | RMSE (m) | Volume ratio |\n|---|---|---|---|")
            hrs = (1, 3, 6) if r == "Pakistan" else (1, 6, 12, 24)
            for x in g.run(c, hrs[-1] * 12, {q * 3600 for q in hrs}): say(f"| {x[0]:g} | {x[1]:.6f} | {x[2]:.6f} | {x[3]:.6f} |")
        except Exception as e: say(f"\nNOT RUN {r}: {type(e).__name__}: {e}")
    say(f"\nFinished in {time.time() - t0:.0f} s")
if __name__ == "__main__": main()