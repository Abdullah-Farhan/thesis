"""Read-only audit of the FloodCastBench 480 m data (Pakistan, Mozambique).

Usage: python audit_script.py [dataset_root]     (default: parent of this folder)
Writes audit_results.md, volume_<region>.csv and rain_<region>.csv next to itself.
"""
import csv
import os
import sys
import time
import traceback
import warnings
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.errors import NotGeoreferencedWarning
from rasterio.windows import Window

warnings.filterwarnings("ignore", category=NotGeoreferencedWarning)

OUT = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else OUT.parent
REGIONS = ["Pakistan", "Mozambique"]
EXPECTED = {"Pakistan": 4033, "Mozambique": 1729}
CELL, AREA, STEP = 480.0, 230400.0, 300
RAIN_STEP = timedelta(minutes=30)
BLOCKS = [20, 288, 576]
WET, FLOODED = 0.01, 0.05          # persistence mask / flooded-cell threshold (m)
REL = ROOT / "Relevant data"
GEO = REL / "Georeferenced files"

R = {r: {} for r in REGIONS}       # results
not_run, md = [], []


def attempt(label, fn, *args):
    """Run one item; on failure record NOT RUN with the error and carry on."""
    try:
        return fn(*args)
    except Exception as e:
        traceback.print_exc()
        not_run.append(f"{label}: {type(e).__name__}: {e}")
        print(f"NOT RUN - {not_run[-1]}", flush=True)


def paths(r):
    return {"depth": ROOT / "Low-fidelity flood forecasting" / "480m" / r,
            "dem": REL / "DEM" / f"{r}_DEM.tif",
            "lc": REL / "Land use and land cover" / f"{r}.tif",
            "rain": REL / "Rainfall" / f"{r} flood"}


def depth_files(r):
    return sorted(paths(r)["depth"].glob("*.tif"), key=lambda p: int(p.stem))


def rain_files(r):
    return sorted(paths(r)["rain"].glob("*.tif"))


def rain_time(p):
    return datetime.strptime(p.stem, "%Y%m%d-S%H%M%S")


def snapshot():
    snap = {}
    for d, _, names in os.walk(ROOT):
        if Path(d) == OUT:
            continue
        for n in names:
            s = os.stat(os.path.join(d, n))
            snap[os.path.join(d, n)] = (s.st_size, s.st_mtime_ns)
    return snap


# ---------------------------------------------------------------- items 1 and 2
def georef(r):
    p, g = paths(r), {}
    for name, f in [("Depth map (0.tif)", p["depth"] / "0.tif"), ("DEM", p["dem"]),
                    ("Land cover", p["lc"]), ("Rainfall (first file)", rain_files(r)[0])]:
        with rasterio.open(f) as s:
            has = not s.transform.is_identity
            g[name] = {"rows": s.height, "cols": s.width,
                       "cell": f"{s.transform.a:g} x {abs(s.transform.e):g}" if has else "none stored",
                       "origin": f"{s.transform.c:.4f}, {s.transform.f:.4f}" if has else "none stored",
                       "crs": str(s.crs) if s.crs else "none stored",
                       "t": s.transform}
    R[r]["georef"] = g


def alignment(r):
    v = [float(x) for x in (GEO / f"{r}.tfw").read_text().split()]
    g = R[r]["georef"]
    d, m = g["Depth map (0.tif)"], g["DEM"]
    a = {"tfw cell size (m)": f"{v[0]:g} x {abs(v[3]):g}",
         "Depth cell size used (m)": f"{CELL:g} x {CELL:g}",
         ".tfw cell size equals depth cell size": "yes" if v[0] == CELL and abs(v[3]) == CELL else "NO",
         ".tfw matches DEM grid (its origin is the centre of the DEM top-left cell)":
         "yes" if v[0] == m["t"].a and abs(v[4] - v[0] / 2 - m["t"].c) < 1e-3
         and abs(v[5] - v[3] / 2 - m["t"].f) < 1e-3 else "NO"}
    mr, mc = m["rows"] * m["t"].a / CELL, m["cols"] * m["t"].a / CELL
    # bounding box of valid DEM cells, to see if nodata margins explain the difference
    with rasterio.open(paths(r)["dem"]) as s:
        rows, cols = np.zeros(s.height, bool), np.zeros(s.width, bool)
        for y in range(0, s.height, 1024):
            h = min(1024, s.height - y)
            ok = s.read_masks(1, window=Window(0, y, s.width, h)) > 0
            rows[y:y + h] = ok.any(1)
            cols |= ok.any(0)
    vr, vc = np.flatnonzero(rows), np.flatnonzero(cols)
    vh, vw = (vr[-1] - vr[0] + 1) * m["t"].a / CELL, (vc[-1] - vc[0] + 1) * m["t"].a / CELL
    a.update({
        "Depth grid (rows x cols at 480 m)": f"{d['rows']} x {d['cols']}",
        "DEM extent (rows x cols at 480 m)": f"{mr:.4f} x {mc:.4f}",
        "Difference, DEM minus depth (rows)": f"{mr - d['rows']:.4f}",
        "Difference, DEM minus depth (cols)": f"{mc - d['cols']:.4f}",
        "Extent of valid DEM cells (rows x cols at 480 m)": f"{vh:.4f} x {vw:.4f}",
        "Difference, valid DEM minus depth (rows)": f"{vh - d['rows']:.4f}",
        "Difference, valid DEM minus depth (cols)": f"{vw - d['cols']:.4f}"})
    R[r]["align"] = a


# ---------------------------------------------------------------- item 3
def times(r):
    fs, rs = depth_files(r), rain_files(r)
    secs = [int(p.stem) for p in fs]
    miss = sorted(set(range(0, secs[-1] + STEP, STEP)) - set(secs))
    odd = [s for s in secs if s % STEP]
    ts = [rain_time(p) for p in rs]
    n = int((ts[-1] - ts[0]) / RAIN_STEP) + 1
    rmiss = sorted({ts[0] + i * RAIN_STEP for i in range(n)} - set(ts))
    R[r]["time"] = {
        "Depth files": len(fs), "Expected depth files": EXPECTED[r],
        "First / last depth file": f"{fs[0].name} / {fs[-1].name}",
        "Missing depth steps": len(miss) if not miss else f"{len(miss)}: {miss[:20]}",
        "Depth files off the 300 s step": len(odd),
        "Depth series span (h)": f"{(secs[-1] - secs[0]) / 3600:g}",
        "Rainfall files": len(rs),
        "First / last rainfall file": f"{rs[0].name} / {rs[-1].name}",
        "Missing rainfall steps": len(rmiss) if not rmiss else f"{len(rmiss)}: {[str(t) for t in rmiss[:20]]}",
        "Rainfall files x 0.5 h (h)": f"{len(rs) * 0.5:g}"}


# ---------------------------------------------------------------- items 4, 5, 7 (depth)
def depth_pass(r):
    fs = depth_files(r)
    n, mid = len(fs), len(fs) // 2
    shape = None
    ref = {b: None for b in BLOCKS}
    # per block: SSE all, count all, SSE wet, count wet, maps read
    acc = {b: np.zeros((n // b + 1, 5)) for b in BLOCKS}
    series, snaps = [], {}
    bad = {"files with non-finite values": 0, "files with negative values": 0, "files with another shape": 0}
    failed, t0 = [], time.time()
    for k, p in enumerate(fs):
        try:
            with rasterio.open(p) as s:
                a = s.read(1).astype("float32", copy=False)
            shape = shape or a.shape
            if a.shape != shape:
                bad["files with another shape"] += 1
                raise ValueError(f"shape {a.shape} differs from {shape}")
            if not np.isfinite(a).all():
                bad["files with non-finite values"] += 1
                raise ValueError("non-finite values")
        except Exception as e:
            failed.append(p.name)
            not_run.append(f"{r} depth file {p.name}: {type(e).__name__}: {e}")
            for b in BLOCKS:
                if k % b == 0:
                    ref[b] = None
            continue
        bad["files with negative values"] += int((a < 0).any())
        share = float((a >= FLOODED).mean())
        series.append((int(p.stem), float(a.sum(dtype="float64")) * AREA, share))
        for b in BLOCKS:
            row = acc[b][k // b]
            row[4] += 1
            if k % b == 0:
                ref[b] = a
            elif ref[b] is not None:
                d2 = (a.astype("float64") - ref[b]) ** 2
                wet = (a >= WET) | (ref[b] >= WET)
                row[:4] += d2.sum(), d2.size, d2[wet].sum(), wet.sum()
        if k in (0, mid, n - 1):
            snaps[k] = (p.name, share)
        if k == mid:
            f = a[a >= FLOODED].astype("float64")
            R[r]["mid"] = {"file": p.name, "cells": f.size, "median": np.median(f), "p95": np.percentile(f, 95)}
        if (k + 1) % 200 == 0 or k == n - 1:
            print(f"  {r} depth {k + 1}/{n}  {time.time() - t0:.0f}s", flush=True)

    rows = []

    def pooled(label, b, x, note):
        ok = x[x[:, 4] == b]
        s = ok.sum(0)
        rows.append({"label": label, "blocks": f"{len(ok)} of {len(x)}", "all": np.sqrt(s[0] / s[1]),
                     "wet": np.sqrt(s[2] / s[3]), "wetshare": s[3] / s[1], "note": note})

    for b in BLOCKS:
        full = n // b
        pooled(f"Blocks of {b}", b, acc[b][:full], f"{n - full * b} trailing files unused")
        if b == 20 and r == "Pakistan":
            i = (full - 28) * b
            pooled("Blocks of 20, last 28 only", b, acc[b][full - 28:full],
                   f"{fs[i].name} to {fs[full * b - 1].name}")
    R[r].update(persist=rows, series=series, bad=bad, failed=failed, snaps=[snaps.get(k) for k in (0, mid, n - 1)])
    with open(OUT / f"volume_{r}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seconds", "volume_m3", "flooded_share"])
        w.writerows((s, f"{v:.3f}", f"{q:.8f}") for s, v, q in series)


# ---------------------------------------------------------------- item 6
def rain_pass(r):
    fs, out, t0 = rain_files(r), [], time.time()
    nfail = 0
    for k, p in enumerate(fs):
        try:
            with rasterio.open(p) as s:
                a = s.read(1, out_shape=(s.height // 16, s.width // 16), resampling=Resampling.average, masked=True)
            v = a.compressed().astype("float64")
            if v.size == 0 or not np.isfinite(v).all() or (v < 0).any():
                raise ValueError("no valid cells, or non-finite/negative rain")
            out.append((rain_time(p), float(v.mean())))
        except Exception as e:
            nfail += 1
            not_run.append(f"{r} rainfall file {p.name}: {type(e).__name__}: {e}")
        if (k + 1) % 200 == 0 or k == len(fs) - 1:
            print(f"  {r} rainfall {k + 1}/{len(fs)}  {time.time() - t0:.0f}s", flush=True)
    m = np.array([x[1] for x in out])
    i = int(m.argmax())
    R[r]["rain"] = {"Files used": f"{len(m)} of {len(fs)}", "Mean of file means (mm/h)": f"{m.mean():.4f}",
                    "Largest file mean (mm/h)": f"{m[i]:.4f}", "Time of largest file mean": str(out[i][0]),
                    "Total, sum of mean x 0.5 h (mm)": f"{m.sum() * 0.5:.2f}"}
    with open(OUT / f"rain_{r}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "mean_mm_per_h"])
        w.writerows((t.isoformat(), f"{v:.6f}") for t, v in out)


# ---------------------------------------------------------------- item 7 (static)
def static(r):
    n = s1 = s2 = 0.0
    lo, hi, total = np.inf, -np.inf, 0
    with rasterio.open(paths(r)["dem"]) as s:
        for y in range(0, s.height, 1024):
            a = s.read(1, window=Window(0, y, s.width, min(1024, s.height - y)), masked=True)
            v = a.compressed().astype("float64")
            total += a.size
            if v.size:
                n, s1, s2 = n + v.size, s1 + v.sum(), s2 + (v ** 2).sum()
                lo, hi = min(lo, v.min()), max(hi, v.max())
    mean = s1 / n
    R[r]["elev"] = {"mean": mean, "sd": np.sqrt(s2 / n - mean ** 2), "min": lo, "max": hi, "nodata": 1 - n / total}


def landcover(r):
    counts, total = np.zeros(256, "int64"), 0
    with rasterio.open(paths(r)["lc"]) as s:
        for y in range(0, s.height, 1024):
            a = s.read(1, window=Window(0, y, s.width, min(1024, s.height - y)), masked=True)
            counts += np.bincount(a.compressed(), minlength=256)
            total += a.size
    R[r]["lc"] = {int(c): counts[c] / counts.sum() for c in np.flatnonzero(counts)}
    R[r]["lc_nodata"] = 1 - counts.sum() / total


# ---------------------------------------------------------------- report
def say(x=""):
    print(x)
    md.append(x)


def table(head, rows):
    say("| " + " | ".join(head) + " |")
    say("|" + "---|" * len(head))
    for x in rows:
        say("| " + " | ".join(str(c) for c in x) + " |")
    say()


def side(key):
    """Side-by-side table from two {label: value} dicts."""
    labels = list(dict.fromkeys(k for r in REGIONS for k in R[r].get(key, {})))
    table(["Item"] + REGIONS, [[k] + [R[r].get(key, {}).get(k, "NOT RUN") for r in REGIONS] for k in labels])


def pick(f):
    row = []
    for r in REGIONS:
        try:
            row.append(f(R[r]))
        except Exception:
            row.append("NOT RUN")
    return row


def report():
    say("# FloodCastBench 480 m audit\n")
    say("All numbers were computed by `audit_script.py`. Depth cells are taken as 480 m (230,400 m2).\n")
    say("## 1. Georeferencing\n")
    say("`Spatial_References.txt`:\n\n```\n" + (GEO / "Spatial_References.txt").read_text().strip() + "\n```\n")
    tf = {r: (GEO / f"{r}.tfw").read_text().split() for r in REGIONS}
    names = ["x cell size", "row rotation", "column rotation", "y cell size", "x of top-left cell centre",
             "y of top-left cell centre"]
    table([".tfw line"] + [f"{r}.tfw" for r in REGIONS],
          [[f"{i + 1} ({names[i]})"] + [tf[r][i] for r in REGIONS] for i in range(6)])
    rows = []
    for r in REGIONS:
        for k, g in R[r].get("georef", {}).items():
            rows.append([r, k, f"{g['rows']} x {g['cols']}", g["cell"], g["origin"], g["crs"]])
    table(["Region", "Raster", "Rows x cols", "Cell size (m)", "Origin, top-left corner (x, y)", "Projection"], rows)

    say("## 2. Alignment\n")
    side("align")
    say("The `.tfw` describes the 30 m rasters. Applied as it is, it does not fit the 480 m depth grid. "
        "The files do not say which DEM rows and columns the depth grid leaves out.\n")

    say("## 3. Time\n")
    side("time")

    say("## 4. Persistence test\n")
    rows = [[r, x["label"], x["blocks"], f"{x['all']:.6f}", f"{x['wet']:.6f}", f"{100 * x['wetshare']:.2f}%", x["note"]]
            for r in REGIONS for x in R[r].get("persist", [])]
    table(["Region", "Test", "Blocks used", "RMSE all cells (m)", "RMSE cells >= 0.01 m in either map (m)",
           "Share of cells in the second RMSE", "Files"], rows)
    say("Every map after the first in a block is compared with the first. Squared errors are pooled over all "
        "blocks, maps and cells before the square root. Only complete blocks are used.\n")

    say("## 5. Water volume\n")
    vol = lambda i: (lambda d: f"{d['series'][i][1]:.6e} (t = {d['series'][i][0]} s)")
    big = lambda d: (lambda x: f"{x[1]:.6e} (t = {x[0]} s)")(max(d["series"], key=lambda q: q[1]))
    table(["Volume (m3)"] + REGIONS, [["First file"] + pick(vol(0)), ["Last file"] + pick(vol(-1)),
                                      ["Largest"] + pick(big), ["Files in CSV"] + pick(lambda d: len(d["series"]))]
          + [[f"Check: {k}"] + pick(lambda d: d["bad"][k]) for k in
             ["files with non-finite values", "files with negative values", "files with another shape"]])

    say("## 6. Rainfall\n")
    side("rain")
    say("Unit assumed to be mm/h; the files do not state it. Means are over valid cells after a 16x average "
        "downsample. The maximum is the largest area mean, not the largest single cell.\n")

    say("## 7. Region summary\n")
    snap = lambda i: (lambda d: f"{100 * d['snaps'][i][1]:.2f}% ({d['snaps'][i][0]})")
    codes = sorted({c for r in REGIONS for c in R[r].get("lc", {})})
    table(["Item"] + REGIONS,
          [["Flooded share, first file"] + pick(snap(0)), ["Flooded share, middle file"] + pick(snap(1)),
           ["Flooded share, last file"] + pick(snap(2)),
           ["Flooded cells in middle file"] + pick(lambda d: d["mid"]["cells"]),
           ["Median depth of flooded cells, middle file (m)"] + pick(lambda d: f"{d['mid']['median']:.4f}"),
           ["95th percentile depth of flooded cells, middle file (m)"] + pick(lambda d: f"{d['mid']['p95']:.4f}"),
           ["Elevation mean (m)"] + pick(lambda d: f"{d['elev']['mean']:.3f}"),
           ["Elevation standard deviation (m)"] + pick(lambda d: f"{d['elev']['sd']:.3f}"),
           ["Elevation min / max (m)"] + pick(lambda d: f"{d['elev']['min']:.2f} / {d['elev']['max']:.2f}"),
           ["DEM nodata share"] + pick(lambda d: f"{100 * d['elev']['nodata']:.2f}%")]
          + [[f"Land cover class {c}"] + pick(lambda d: f"{100 * d['lc'].get(c, 0):.3f}%") for c in codes]
          + [["Land cover nodata share"] + pick(lambda d: f"{100 * d['lc_nodata']:.2f}%")])
    say("Flooded means depth of at least 0.05 m; shares are of all cells in the depth grid. Elevation and land "
        "cover use every valid 30 m cell. The dataset gives class codes but no class names.\n")


def main():
    t0 = time.time()
    before = snapshot()
    for r in REGIONS:
        print(f"== {r}", flush=True)
        for label, fn in [("georeferencing", georef), ("alignment", alignment), ("time", times),
                          ("depth pass (items 4, 5, 7)", depth_pass), ("rainfall", rain_pass),
                          ("elevation", static), ("land cover", landcover)]:
            attempt(f"{r} {label}", fn, r)
    print()
    attempt("report", report)
    after = snapshot()
    say("## Not run\n")
    say("\n".join(f"- NOT RUN: {x}" for x in not_run) if not_run else "Nothing. Every item ran and every file was read.")
    say()
    say(f"Dataset files changed during the run: {sum(before.get(k) != after.get(k) for k in before.keys() | after.keys())} "
        f"of {len(before)} checked (size and modification time).")
    (OUT / "audit_results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
