"""FloodCastBench 480 m audit (Pakistan 2022 and Mozambique 2019).

Reads the dataset, changes nothing in it, and writes one report:
floodcast_audit_report.md, in the folder you run it from.

    pip install numpy rasterio
    python floodcast_audit.py "D:/path/to/FloodCastBench"

Options
    --rain-unit   mm/h (default) or mm/30min : unit assumed for the rainfall files
    --quick       read every 10th depth file (fast look; skips the 20-step test)
"""
import argparse
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject

STEP = 300  # seconds between depth files
# Simulation start times. Pakistan follows the paper. Mozambique is the start
# implied by the dates in the file inventory; the lag test below checks both.
REGIONS = {
    "Pakistan": datetime(2022, 8, 18, 0, 0),
    "Mozambique": datetime(2019, 3, 14, 3, 0),
}
EXPECTED = {"Pakistan": 4033, "Mozambique": 1729}
PAPER_RMSE = {"Pakistan": 0.002107, "Mozambique": 0.078633}  # FNO+, metres
TEST_WINDOWS = {"Pakistan": 28, "Mozambique": None}  # last 28 windows = paper's test set
FLOW_WORDS = re.compile(
    r"veloc|discharg|inflow|outflow|hydrograph|flux|momentum|(^|[_\-\s])(qx|qy|hu|hv|vx|vy|u|v|q)([_\-\s.]|$)", re.I)
RAIN_NAME = re.compile(r"^(\d{8})-S(\d{6})", re.I)
TIF = {".tif", ".tiff"}

out = []


def say(line=""):
    print(line)
    out.append(line)


def table(header, rows):
    say("| " + " | ".join(header) + " |")
    say("|" + "---|" * len(header))
    for r in rows:
        say("| " + " | ".join(str(x) for x in r) + " |")
    say()


def fmt(x, n=4):
    return "n/a" if x is None or not np.isfinite(x) else f"{x:.{n}f}"


def read(path):
    """First band as float, with nodata and non-finite values set to NaN."""
    with rasterio.open(path) as s:
        a = s.read(1).astype("float64")
        if s.nodata is not None:
            a[a == s.nodata] = np.nan
    a[~np.isfinite(a)] = np.nan
    a[np.abs(a) > 1e20] = np.nan
    return a


def cell_area(src):
    """Cell area in m2, one value per row."""
    t, h = src.transform, src.height
    if src.crs is not None and src.crs.is_geographic:
        lat = np.radians(t.f + t.e * (np.arange(h) + 0.5))
        per_row = (111320.0 * abs(t.a) * np.cos(lat)) * (110574.0 * abs(t.e))
    else:
        per_row = np.full(h, abs(t.a * t.e))
    return per_row[:, None]


def find(files, region):
    r = region.lower()
    mine = [p for p in files if r in str(p).lower()]
    depth = {}
    for p in mine:
        low = str(p).lower()
        if p.suffix.lower() in TIF and "480" in low and p.stem.isdigit():
            depth[int(p.stem)] = p
    rain = {}
    for p in mine:
        m = RAIN_NAME.match(p.name)
        if m and p.suffix.lower() in TIF:
            rain[datetime.strptime(m[1] + m[2], "%Y%m%d%H%M%S")] = p

    def pick(name):
        c = [p for p in mine if p.name.lower() == name.lower()]
        return c[0] if c else None

    static = {"Terrain": pick(f"{region}_DEM.tif"), "Land cover": pick(f"{region}.tif"),
              "Initial condition": pick(f"{region}_480m.tif")}
    return depth, rain, static


def on_grid(path, ref, method):
    """Resample a raster to the depth grid. Returns None when it has no usable projection."""
    with rasterio.open(path) as s:
        if (s.height, s.width) == (ref.height, ref.width) and (s.crs is None or ref.crs is None or s.crs == ref.crs):
            return read(path)
        if s.crs is None or ref.crs is None:
            return None
        dst = np.full((ref.height, ref.width), np.nan)
        reproject(read(path), dst, src_transform=s.transform, src_crs=s.crs, src_nodata=np.nan,
                  dst_transform=ref.transform, dst_crs=ref.crs, dst_nodata=np.nan, resampling=method)
        return dst


def audit(region, files, args):
    say(f"## {region}\n")
    depth, rain, static = find(files, region)
    if not depth:
        say(f"No 480 m depth files found for {region}. Check the folder names.\n")
        return None
    start, secs = REGIONS[region], sorted(depth)

    # --- Check 6: time steps
    want = set(range(secs[0], secs[-1] + STEP, STEP))
    missing = sorted(want - set(secs))
    say("### Time steps\n")
    rows = [["Depth files", f"{len(secs)} (inventory said {EXPECTED[region]})"],
            ["First and last name", f"{secs[0]} and {secs[-1]} seconds"],
            ["Missing steps", len(missing) if missing else "none"],
            ["Assumed simulation start", start],
            ["Implied end", start + timedelta(seconds=secs[-1])]]
    if rain:
        rt = sorted(rain)
        gaps = sum((b - a) != timedelta(minutes=30) for a, b in zip(rt, rt[1:]))
        rows += [["Rainfall files", len(rt)], ["Rainfall first and last", f"{rt[0]} and {rt[-1]}"],
                 ["Rainfall gaps", gaps]]
    table(["Item", "Value"], rows)

    # --- Check 5: grids, units, missing values
    say("### Grids and values\n")
    items = [("Depth, first", depth[secs[0]]), ("Depth, middle", depth[secs[len(secs) // 2]])]
    items += [(k, v) for k, v in static.items()]
    if rain:
        items.append(("Rainfall, middle", rain[sorted(rain)[len(rain) // 2]]))
    ref = rasterio.open(depth[secs[0]])
    rows = []
    for name, p in items:
        if p is None:
            rows.append([name, "NOT FOUND"] + [""] * 8)
            continue
        with rasterio.open(p) as s:
            a = read(p)
            ok = np.isfinite(a)
            same = (s.height, s.width) == (ref.height, ref.width) and s.crs == ref.crs and \
                s.transform.almost_equals(ref.transform, 1e-6)
            rows.append([name, f"{s.height}x{s.width}", s.count, s.crs or "none",
                         f"{abs(s.transform.a):.6g} x {abs(s.transform.e):.6g}", s.nodata,
                         f"{100 * (1 - ok.mean()):.1f}%",
                         f"{np.nanmin(a):.4g} to {np.nanmax(a):.4g}" if ok.any() else "empty",
                         int((a < 0).sum()), "yes" if same else "no"])
    table(["File", "Rows x cols", "Bands", "Projection", "Cell size", "Nodata", "Missing", "Range",
           "Negative cells", "Same grid as depth"], rows)
    if static["Land cover"]:
        v, c = np.unique(read(static["Land cover"]), return_counts=True)
        k = np.isfinite(v)
        order = np.argsort(-c[k])[:12]
        say("Land-cover values (share of valid cells): " +
            ", ".join(f"{v[k][i]:g} ({100 * c[k][i] / c[k].sum():.1f}%)" for i in order) + "\n")
    first = read(depth[secs[0]])
    if static["Initial condition"]:
        ic = read(static["Initial condition"])
        if ic.shape == first.shape:
            say(f"Largest difference between the initial condition and the first depth file: "
                f"{fmt(np.nanmax(np.abs(ic - first)))} m\n")
        else:
            say("The initial condition is not on the depth grid.\n")

    # --- Pass over all depth files: checks 3, 4 and 7
    area = np.broadcast_to(cell_area(ref), first.shape)
    horizons = {} if args.quick else {20: [], 288: [], 576: []}
    base, acc, vol, wet = {}, {}, [], []
    use = secs[::10] if args.quick else secs
    for i, s in enumerate(use):
        a = read(depth[s])
        if a.shape != first.shape:
            say(f"File {depth[s].name} has a different shape and was skipped.\n")
            vol.append(np.nan)
            wet.append(np.nan)
            continue
        vol.append(np.nansum(a * area))
        wet.append(np.nanmean(np.where(np.isfinite(a), a >= 0.05, np.nan)))
        for h, done in horizons.items():
            j = i % h
            if j == 0:
                base[h], acc[h] = a, [0.0, 0, 0.0, 0]
            else:
                d2 = (a - base[h]) ** 2
                ok = np.isfinite(d2)
                w = ok & ((a >= 0.01) | (base[h] >= 0.01))
                q = acc[h]
                q[0] += d2[ok].sum()
                q[1] += int(ok.sum())
                q[2] += d2[w].sum()
                q[3] += int(w.sum())
                if j == h - 1:
                    done.append(tuple(q))
        if i % 500 == 0:
            print(f"   {region}: {i}/{len(use)} depth files read", file=sys.stderr)
    vol, wet = np.array(vol), np.array(wet)

    say("### Does the depth change enough to forecast?\n")
    if horizons:
        def pooled(ws):
            if not ws:
                return None, None
            q = np.array(ws, dtype=float).sum(axis=0)
            return np.sqrt(q[0] / q[1]) if q[1] else None, np.sqrt(q[2] / q[3]) if q[3] else None
        rows = []
        for h, ws in horizons.items():
            r, w = pooled(ws)
            rows.append([f"{h} steps ({h * 5 / 60:.1f} h)", len(ws), fmt(r, 5), fmt(w, 5)])
        n = TEST_WINDOWS[region]
        if n:
            r, w = pooled(horizons[20][-n:])
            rows.append([f"20 steps, last {n} windows (paper's test set)", len(horizons[20][-n:]), fmt(r, 5), fmt(w, 5)])
        table(["Error from repeating the first map", "Windows", "RMSE, all cells (m)", "RMSE, wet cells (m)"], rows)
        say(f"For comparison, the paper reports {PAPER_RMSE[region]} m for its best model over 20 steps. "
            "A persistence error close to or below this means the task is too easy.\n")
    else:
        say("Skipped in quick mode.\n")

    # --- Check 4: water balance
    say("### Water balance\n")
    t = np.array(use, dtype=float)
    dv = np.diff(vol) / np.diff(t)  # m3/s
    rows = [["Water volume, first file", f"{vol[0] / 1e6:.2f} million m3"],
            ["Water volume, last file", f"{vol[-1] / 1e6:.2f} million m3"],
            ["Largest volume", f"{np.nanmax(vol) / 1e6:.2f} million m3"]]
    rain_rate = None
    if rain:
        per_hour = 1.0 if args.rain_unit == "mm/h" else 2.0
        valid = np.isfinite(first)
        series, used_mean = {}, False
        for k, p in rain.items():
            g = on_grid(p, ref, Resampling.bilinear)
            if g is None:  # no projection: fall back to the plain average
                used_mean = True
                q = np.nanmean(read(p)) * area[valid].sum()
            else:
                q = np.nansum(np.where(valid, g, np.nan) * area)
            series[k] = q * per_hour / 1000 / 3600  # m3/s

        def rain_at(offset_h):
            r = []
            for s0 in t[:-1]:
                x = start + timedelta(seconds=float(s0), hours=offset_h)
                x = x.replace(minute=0 if x.minute < 30 else 30, second=0)
                r.append(series.get(x, np.nan))
            return np.array(r)

        rain_rate = rain_at(0)
        have = np.isfinite(rain_rate) & np.isfinite(dv)
        dt = np.diff(t)
        rain_v, change = (rain_rate[have] * dt[have]).sum(), (dv[have] * dt[have]).sum()
        hours = dt[have].sum()
        rows += [["Steps with matching rainfall", f"{int(have.sum())} of {len(dv)}"],
                 [f"Rain volume, assuming {args.rain_unit}", f"{rain_v / 1e6:.2f} million m3"],
                 ["Volume change over the same steps", f"{change / 1e6:.2f} million m3"],
                 ["Change not explained by rain", f"{(change - rain_v) / 1e6:.2f} million m3"],
                 ["Same, as an average flow", f"{(change - rain_v) / hours:.1f} m3/s" if hours else "n/a"]]
    table(["Quantity", "Value"], rows)
    say("The unexplained part should equal river inflow minus outflow and infiltration. A positive value needs an "
        "inflow; Pakistan has one (the Indus), while Mozambique should not be clearly positive.\n")
    if rain:
        if used_mean:
            say("Some rainfall files had no projection, so their plain average was used. Treat the totals as rough.\n")
        rows = []
        for off in (-6, -3, -1, 0, 1, 3, 6):
            r = rain_at(off)
            k = np.isfinite(r) & np.isfinite(dv)
            c = np.corrcoef(r[k], dv[k])[0, 1] if k.sum() > 10 and np.std(r[k]) > 0 and np.std(dv[k]) > 0 else np.nan
            rows.append([f"{off:+d} h", (start + timedelta(hours=off)), fmt(c, 3)])
        say("Start-time test. The highest correlation between rain and volume change suggests the true start.\n")
        table(["Shift", "Start time", "Correlation"], rows)

    # --- Check 7: region description
    mid = read(depth[secs[len(secs) // 2]])
    w = mid[mid >= 0.05]
    dem = on_grid(static["Terrain"], ref, Resampling.average) if static["Terrain"] else None
    res = {"Valid cells": int(np.isfinite(first).sum()),
           "Valid area (km2)": f"{np.nansum(np.where(np.isfinite(first), area, 0)) / 1e6:.1f}",
           "Flooded share at start, middle, end (0.05 m or more)":
               ", ".join(f"{100 * wet[i]:.1f}%" for i in (0, len(wet) // 2, -1)),
           "Depth in flooded cells, median and 95th percentile (m)":
               f"{np.median(w):.2f}, {np.percentile(w, 95):.2f}" if w.size else "n/a"}
    if dem is not None and np.isfinite(dem).any():
        cy, cx = np.sqrt(np.nanmean(area)), np.sqrt(np.nanmean(area))
        gy, gx = np.gradient(dem, cy, cx)
        res["Elevation, mean and spread (m)"] = f"{np.nanmean(dem):.1f}, {np.nanstd(dem):.1f}"
        res["Median slope (m per km)"] = f"{1000 * np.nanmedian(np.hypot(gx, gy)):.2f}"
    if rain_rate is not None and np.isfinite(rain_rate).any():
        a_tot = np.nansum(np.where(np.isfinite(first), area, 0))
        mmh = rain_rate / a_tot * 1000 * 3600
        res["Average and peak area rainfall (mm/h)"] = f"{np.nanmean(mmh):.2f}, {np.nanmax(mmh):.2f}"
    ref.close()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--rain-unit", choices=["mm/h", "mm/30min"], default="mm/h")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    root = Path(args.root)
    if not root.is_dir():
        sys.exit(f"Folder not found: {root}")
    files = [p for p in root.rglob("*") if p.is_file()]

    say("# FloodCastBench audit report\n")
    say(f"Files found: {len(files)}. Rainfall unit assumed: {args.rain_unit}. "
        f"Mode: {'quick' if args.quick else 'full'}.\n")

    say("## Velocity, discharge and inflow files\n")
    hits = [p for p in files if FLOW_WORDS.search(str(p.relative_to(root)))]
    other = [p for p in files if p.suffix.lower() not in TIF]
    say("Names that suggest flow data: " +
        (", ".join(str(p.relative_to(root)) for p in hits[:20]) if hits else "none") + "\n")
    say("Files that are not TIFFs: " +
        (", ".join(str(p.relative_to(root)) for p in other[:30]) if other else "none") +
        (f" and {len(other) - 30} more" if len(other) > 30 else "") + "\n")

    results = {r: audit(r, files, args) for r in REGIONS}
    if all(results.values()):
        say("## How different are the two regions?\n")
        a, b = results["Pakistan"], results["Mozambique"]
        table(["Measure", "Pakistan", "Mozambique"], [[k, a.get(k, "n/a"), b.get(k, "n/a")] for k in a])

    Path("floodcast_audit_report.md").write_text("\n".join(out), encoding="utf-8")
    print("\nSaved floodcast_audit_report.md", file=sys.stderr)


if __name__ == "__main__":
    main()