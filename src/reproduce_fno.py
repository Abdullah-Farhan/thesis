"""Reduced-cost reproduction of the FNO / FNO+ baseline of FloodCastBench (Xu et al. 2025, Scientific Data 12:431).

  python reproduce_fno.py <dataset_root> --check                 # 1. a few minutes: tests data, memory and speed
  python reproduce_fno.py <dataset_root> --stride 4              # 2. first real run
  python reproduce_fno.py <dataset_root> --stride 2              # 3. closer to the paper (overnight)
Stopped or crashed? Run the same command again: it continues from the last finished epoch.

Same as the paper: 4 Fourier layers, 12 modes, width 20, Adam lr 1e-3 with cosine decay to 0, weight decay 1e-4,
batch 1, 100 epochs, 20-step samples, days 1-10 / 11-12 / 13-14 split, Mozambique never used for training.
Different: trained on every <stride>-th grid cell (random offset each step), scored on the FULL 480 m grid.
Not stated in the paper, chosen here: relative L2 loss, input scaling, padding, GELU, order of input channels.
The dataset folder is only read. Everything is written to the folder "runs" next to this script.
"""
import argparse, csv, json, math, time
from pathlib import Path
import numpy as np, rasterio, torch, torch.nn as nn, torch.nn.functional as F
import warnings; warnings.filterwarnings("ignore")
from torch.utils.checkpoint import checkpoint

CROP = {"Pakistan": (37, 33, 170, 57), "Mozambique": (150, 50, 50, 50)}     # 30 m cells cut off: top, bottom, left, right
PAPER = {"fno+": {"Pakistan": (.002107, .999994, .999997, .976716, .993993), "Mozambique": (.078633, .955450, .985521, .934028, .912712)},
         "fno": {"Pakistan": (.002232, .999993, .999997, .966631, .992669), "Mozambique": (.163300, .453167, .980383, .892473, .915509)}}
T = 20; OUT = Path(__file__).resolve().parent / "runs"

# ------------------------------------------------------------------ data
def read(p, **k):
    with rasterio.open(p) as s: return s.read(1, **k)
def sample(a, crop, H, W):
    t, b, l, r = crop; rr = np.linspace(t, a.shape[0] - b - 1, H); cc = np.linspace(l, a.shape[1] - r - 1, W)
    r0 = np.clip(rr.astype(int), 0, a.shape[0] - 2); c0 = np.clip(cc.astype(int), 0, a.shape[1] - 2); fr = (rr - r0)[:, None]; fc = (cc - c0)[None]
    g = lambda i, j: a[np.ix_(r0 + i, c0 + j)].astype("float64")
    return ((g(0, 0) * (1 - fr) + g(1, 0) * fr) * (1 - fc) + (g(0, 1) * (1 - fr) + g(1, 1) * fr) * fc).astype("float32")

def cached(path, shape, make, what):
    """Array file filled row by row; a finished file is reused."""
    done = path.with_suffix(".done")
    if not done.exists():
        a = np.lib.format.open_memmap(path, "w+", "float32", shape); t0 = time.time()
        for k in range(shape[0]):
            a[k] = make(k)
            if (k + 1) % max(1, shape[0] // 10) == 0: print(f"  {what}: {k + 1}/{shape[0]}  {time.time() - t0:.0f} s", flush=True)
        a.flush(); done.touch()
    return np.load(path, mmap_mode="r")

class Region:
    def __init__(s, root, name, tag=""):
        rel = root / "Relevant data"; d = root / "Low-fidelity flood forecasting" / "480m" / name; c = OUT / "cache"; c.mkdir(parents=True, exist_ok=True)
        files = sorted(d.glob("*.tif"), key=lambda p: int(p.stem)); H, W = read(files[0]).shape; s.name = name
        s.h = cached(c / f"{name}_depth.npy", (len(files), H, W), lambda k: read(files[k]), f"{name} depth maps")
        rf = sorted((rel / "Rainfall" / f"{name} flood").glob("*.tif")); z = c / f"{name}_dem.npy"
        s.rain = cached(c / f"{name}_rain.npy", (len(rf), H, W), lambda k: np.maximum(sample(read(rf[k]), CROP[name], H, W), 0), f"{name} rainfall maps")
        if not z.exists():
            a = read(rel / "DEM" / f"{name}_DEM.tif").astype("float32"); bad = ~(a > -2000); a[bad] = np.median(a[~bad]); np.save(z, sample(a, CROP[name], H, W))
        s.dem = np.load(z); s.H, s.W = H, W; s.n = len(files) // T
    def get(s, k, st=1, ox=0, oy=0):
        """Depth (X, Y, 20) and rain in mm/h (X, Y, 20) of sample k, on every st-th cell."""
        i = np.arange(k * T, (k + 1) * T); sl = (slice(ox, None, st), slice(oy, None, st))
        h = np.stack([np.asarray(s.h[j][sl]) for j in i], -1); r = {j: np.asarray(s.rain[min(j, len(s.rain) - 1)][sl]) for j in set(i // 6)}
        return h, np.stack([r[j // 6] for j in i], -1), s.dem[sl]

def tensors(R, k, norm, plus, dev, st=1, ox=0, oy=0):
    h, r, z = R.get(k, st, ox, oy); X, Y = h.shape[:2]; h = torch.tensor(h, device=dev)[None]
    gx = (torch.arange(X, device=dev) * st + ox) / (R.H - 1); gy = (torch.arange(Y, device=dev) * st + oy) / (R.W - 1); gt = torch.linspace(0, 1, T, device=dev)
    ch = [gx.view(-1, 1, 1).expand(X, Y, T), gy.view(1, -1, 1).expand(X, Y, T), gt.view(1, 1, -1).expand(X, Y, T), h[0, :, :, :1].expand(X, Y, T) / norm["h"]]
    if plus: ch += [((torch.tensor(z, device=dev) - norm["z0"]) / norm["z1"])[..., None].expand(X, Y, T), torch.tensor(r, device=dev) / norm["r"]]
    return torch.stack(ch)[None].float(), h                                 # (1, C, X, Y, T), (1, X, Y, T)

# ------------------------------------------------------------------ model
class Spectral(nn.Module):
    def __init__(s, w, m):
        super().__init__(); s.m = m; s.w = nn.Parameter(torch.rand(4, w, w, m, m, m, 2) / (w * w))
    def forward(s, x):
        m = s.m; sz = x.shape[-3:]; f = torch.fft.rfftn(x, dim=(-3, -2, -1)); o = torch.zeros_like(f); w = torch.view_as_complex(s.w)
        for i, (a, b) in enumerate(((slice(m), slice(m)), (slice(-m, None), slice(m)), (slice(m), slice(-m, None)), (slice(-m, None), slice(-m, None)))):
            o[:, :, a, b, :m] = torch.einsum("bixyz,ioxyz->boxyz", f[:, :, a, b, :m], w[i])
        del f; return torch.fft.irfftn(o, s=sz, dim=(-3, -2, -1))
class FNO3d(nn.Module):
    def __init__(s, cin, w=20, m=12, layers=4):
        super().__init__(); s.lift = nn.Conv3d(cin, w, 1); s.sp = nn.ModuleList(Spectral(w, m) for _ in range(layers))
        s.co = nn.ModuleList(nn.Conv3d(w, w, 1) for _ in range(layers)); s.p1 = nn.Conv3d(w, 128, 1); s.p2 = nn.Conv3d(128, 1, 1)
    def block(s, i, x):
        y = s.sp[i](x) + s.co[i](x); return F.gelu(y) if i < len(s.sp) - 1 else y
    def head(s, x):                                                          # in slices along X, to save memory
        return torch.cat([s.p2(F.gelu(s.p1(c))) for c in x.split(64, 2)], 2)
    def forward(s, x):
        x = F.pad(s.lift(x), (0, 6)); ck = s.training
        for i in range(len(s.sp)): x = checkpoint(s.block, i, x, use_reentrant=False) if ck else s.block(i, x)
        x = x[..., :-6]; return (checkpoint(s.head, x, use_reentrant=False) if ck else s.head(x))[:, 0]

# ------------------------------------------------------------------ scoring
def score(p, y):
    p, y = p.astype("float64"), y.astype("float64"); e = ((p - y) ** 2).sum(); yc = y - y.mean(); pc = p - p.mean(); o = [math.sqrt(e / max((y ** 2).sum(), 1e-30)), 1 - e / max((yc ** 2).sum(), 1e-30),
        (pc * yc).sum() / max(math.sqrt((pc ** 2).sum() * (yc ** 2).sum()), 1e-30)]
    for g in (.001, .01): a, b = p >= g, y >= g; o.append((a & b).sum() / max((a | b).sum(), 1))
    return o + [math.sqrt(e / y.size)]
def evaluate(net, R, ks, norm, a, st=1):
    """Mean over samples of: relative L2, NSE, r, CSI 0.001 m, CSI 0.01 m, RMSE in m; for the model and for persistence."""
    net.eval(); M, P = [], []; dev = next(net.parameters()).device
    for k in ks:
        with torch.no_grad():
            x, y = tensors(R, k, norm, a.model == "fno+", dev, st); q = net(x) * norm["h"]
            if a.target == "change": q = q + y[..., :1]
            q = q.clamp(min=0)[0, ..., 1:].cpu().numpy(); y = y[0].cpu().numpy(); del x
        M.append(score(q, y[..., 1:])); P.append(score(np.repeat(y[..., :1], T - 1, -1), y[..., 1:]))
    net.train(); return np.mean(M, 0), np.mean(P, 0)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--model", default="fno+", choices=["fno", "fno+"])
    ap.add_argument("--stride", type=int, default=4); ap.add_argument("--epochs", type=int, default=100); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--target", default="depth", choices=["depth", "change"], help="depth = as in the paper; change = predict the change from the first map (own variant)")
    ap.add_argument("--device", default="auto"); ap.add_argument("--check", action="store_true"); ap.add_argument("--no-mozambique", action="store_true"); a = ap.parse_args()
    root = Path(a.root); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    dev = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if a.device == "auto" else a.device)
    print("PyTorch", torch.__version__, "| device", dev, torch.cuda.get_device_name(0) if dev.type == "cuda" else "", flush=True)
    if dev.type == "cuda": torch.zeros(1, device=dev) + 1                     # fails here if this PyTorch build does not support the card
    R = Region(root, "Pakistan"); ntr, nva = round(R.n * 145 / 201), round(R.n * 28 / 201)
    tr, va, te = range(ntr), range(ntr, ntr + nva), range(ntr + nva, R.n)
    norm = {"h": float(np.sqrt(np.mean([np.square(R.h[k * T], dtype="float64").mean() for k in tr]))), "z0": float(R.dem.mean()), "z1": float(R.dem.std()), "r": float(max(np.max(R.rain[j]) for j in range(ntr * T // 6)))}
    net = FNO3d(6 if a.model == "fno+" else 4).to(dev); print(f"{a.model}, {sum(p.numel() for p in net.parameters()):,} real parameters; samples {len(tr)} train / {len(va)} validation / {len(te)} test; grid {R.H} x {R.W}, trained on every {a.stride} cells", flush=True)
    opt = torch.optim.Adam(net.parameters(), 1e-3, betas=(.9, .999), weight_decay=1e-4); steps = a.epochs * len(tr)
    lr = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    def step(k):
        ox, oy = rng.integers(a.stride, size=2); x, y = tensors(R, k, norm, a.model == "fno+", dev, a.stride, ox, oy); q = net(x) * norm["h"]
        if a.target == "change": q = q + y[..., :1]
        loss = ((q[..., 1:] - y[..., 1:]) ** 2).sum().sqrt() / (y[..., 1:] ** 2).sum().sqrt()
        opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); return loss.item()
    if a.check:
        ts = []
        for i in range(8): t0 = time.time(); l = step(tr[i]); ts.append(time.time() - t0); print(f"  step {i + 1}: loss {l:.4f}, {ts[-1]:.2f} s", flush=True)
        s = float(np.median(ts[2:])); print(f"About {s * len(tr) / 60:.1f} min per epoch, {s * steps / 3600:.1f} h for {a.epochs} epochs, plus scoring")
        if dev.type == "cuda": print(f"Peak GPU memory {torch.cuda.max_memory_allocated() / 2 ** 30:.2f} GB")
        cpu = net.cpu(); t0 = time.time(); evaluate(cpu, R, [te[0]], norm, a); print(f"Scoring one full-grid sample on the processor: {time.time() - t0:.0f} s"); return
    name = f"{a.model.replace('+', 'plus')}_{a.target}_stride{a.stride}_ep{a.epochs}_seed{a.seed}"; D = OUT / name; D.mkdir(parents=True, exist_ok=True); ck = D / "last.pt"; e0 = 0; used = 0.
    if ck.exists():
        c = torch.load(ck, map_location=dev, weights_only=False); net.load_state_dict(c["net"]); opt.load_state_dict(c["opt"]); lr.load_state_dict(c["lr"]); e0 = c["epoch"]; used = c["time"]; rng.bit_generator.state = c["rng"]; print("continuing after epoch", e0)
    for e in range(e0, a.epochs):
        t0 = time.time(); L = []
        for k in rng.permutation(len(tr)): L.append(step(tr[k])); lr.step()
        if not np.isfinite(L).all(): raise SystemExit("Training became unstable (loss is not a number). Send this message back.")
        used += time.time() - t0; v = evaluate(net, R, va, norm, a, a.stride)[0][0] if (e + 1) % 5 == 0 or e + 1 == a.epochs else None
        print(f"epoch {e + 1}/{a.epochs}  train error {np.mean(L):.5f}" + (f"  validation error {v:.5f}" if v is not None else "") + f"  {time.time() - t0:.0f} s", flush=True)
        with open(D / "log.csv", "a", newline="") as f: csv.writer(f).writerow([e + 1, np.mean(L), "" if v is None else v, round(time.time() - t0, 1)])
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), lr=lr.state_dict(), epoch=e + 1, time=used, rng=rng.bit_generator.state), D / "tmp.pt"); (D / "tmp.pt").replace(ck)
    print("Scoring on the full 480 m grid (on the processor, this takes a while)", flush=True); net = net.cpu()
    if dev.type == "cuda": torch.cuda.empty_cache()
    sets = [("Pakistan", "days 11-12", R, va), ("Pakistan", "days 13-14", R, te)]
    if not a.no_mozambique: M = Region(root, "Mozambique"); sets.append(("Mozambique", "all", M, range(M.n)))
    hd = ["Relative L2 (paper: RMSE)", "NSE", "r", "CSI 0.001 m", "CSI 0.01 m", "RMSE (m)"]; o = [f"# Reproduction of {a.model.upper()}", "", f"Run `{name}`, {used / 3600:.2f} h of training on {torch.cuda.get_device_name(0) if dev.type == 'cuda' else 'CPU'}, PyTorch {torch.__version__}.", "",
        f"Trained on every {a.stride} grid cells, scored on the full grid. Values are means over 20-step samples (frames 2 to 20).", "", "| Data | Forecast | " + " | ".join(hd) + " |", "|---|---|" + "---|" * 6]; J = {}
    for reg, days, Q, ks in sets:
        m, p = evaluate(net, Q, ks, norm, a); J[f"{reg} {days}"] = dict(model=list(m), persistence=list(p)); fm = lambda v: " | ".join(f"{x:.6f}" for x in v)
        o += [f"| {reg}, {days} | This run | {fm(m)} |", f"| {reg}, {days} | Persistence | {fm(p)} |"]
        if days != "days 11-12": o.append(f"| {reg} | Paper, {a.model.upper()} | {fm(PAPER[a.model][reg])} | not given |")
        print("\n".join(o[-3:]), flush=True)
    (D / "results.md").write_text("\n".join(o) + "\n", encoding="utf-8"); (D / "results.json").write_text(json.dumps(dict(args=vars(a), norm=norm, results=J, train_hours=used), indent=1))
    print("Saved", D / "results.md")
if __name__ == "__main__": main()
