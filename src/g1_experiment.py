"""G1 experiment: does a water-balance loss help a neural operator on 24 h flood forecasts, at home and in a new region?

  python g1_experiment.py <dataset_root> --check                      # a few minutes: speed, memory, baselines
  python g1_experiment.py <dataset_root> --weight 0 --seed 0          # data loss only
  python g1_experiment.py <dataset_root> --weight 1 --seed 0          # data loss + water-balance loss
  python g1_experiment.py <dataset_root> --summary                    # compares all finished runs
Keep this file in the same folder as reproduce_fno.py: it reuses the maps already prepared in runs/cache.
Stopped? Run the same command again: it continues from the last finished epoch.

Model: 2D Fourier neural operator on the FULL 480 m grid. Input: depth now, terrain, local relief (2 scales), hourly rain.
Output: change in depth after 1..H hours. Trained on Pakistan days 1-10 only (first 6 h left out, 6 h gap before validation).
Loss = E_data + weight * E_balance. Both are scaled so that a "nothing changes" forecast scores about 1 on training data.
E_balance compares the predicted gain in stored water with the rain that fell, over the whole region.
Test: Pakistan days 13-14, and Mozambique, which is never used for training or tuning.
"""
import argparse, csv, json, math, time, warnings
from pathlib import Path
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from torch.utils.checkpoint import checkpoint
from reproduce_fno import Region
warnings.filterwarnings("ignore"); OUT = Path(__file__).resolve().parent / "runs"

def box(a, k):
    """Local mean over a k x k window (edges repeated)."""
    t = F.pad(torch.tensor(a)[None, None], (k // 2,) * 4, mode="replicate"); return F.avg_pool2d(t, k, 1)[0, 0].numpy()
class Data:
    def __init__(s, root, name, H):
        s.R = Region(root, name); s.H = H; s.hours = (len(s.R.h) - 1) // 12; z = s.R.dem
        s.static = np.stack([z, z - box(z, 3), z - box(z, 15)])
    def get(s, i0):
        """Start map, true maps after 1..H hours (m), rain in each hour (m), for a start at 5-minute index i0."""
        R = s.R; w = np.zeros((s.H, len(R.rain)), "float32")
        for j in range(s.H * 12): w[j // 12, min((i0 + j) // 6, len(R.rain) - 1)] += 1 / 12000       # mm/h for 5 min -> m
        c = np.flatnonzero(w.any(0)); r = np.tensordot(w[:, c], np.asarray(R.rain[c[0]:c[-1] + 1]), 1)
        return np.asarray(R.h[i0]), np.asarray(R.h[i0 + 12:i0 + 12 * s.H + 1:12]), r

class Spectral(nn.Module):
    def __init__(s, w, m): super().__init__(); s.m = m; s.w = nn.Parameter(torch.rand(2, w, w, m, m, 2) / (w * w))
    def forward(s, x):
        m = s.m; f = torch.fft.rfft2(x); o = torch.zeros_like(f); w = torch.view_as_complex(s.w)
        o[:, :, :m, :m] = torch.einsum("bixy,ioxy->boxy", f[:, :, :m, :m], w[0]); o[:, :, -m:, :m] = torch.einsum("bixy,ioxy->boxy", f[:, :, -m:, :m], w[1])
        return torch.fft.irfft2(o, s=x.shape[-2:])
class FNO2d(nn.Module):
    def __init__(s, cin, cout, w=32, m=24, layers=4):
        super().__init__(); s.lift = nn.Conv2d(cin, w, 1); s.sp = nn.ModuleList(Spectral(w, m) for _ in range(layers)); s.co = nn.ModuleList(nn.Conv2d(w, w, 1) for _ in range(layers))
        s.p1 = nn.Conv2d(w, 128, 1); s.p2 = nn.Conv2d(128, cout, 1); nn.init.zeros_(s.p2.weight); nn.init.zeros_(s.p2.bias)       # starts as "nothing changes"
    def block(s, i, x): y = s.sp[i](x) + s.co[i](x); return F.gelu(y) if i < len(s.sp) - 1 else y
    def head(s, x): return torch.cat([s.p2(F.gelu(s.p1(c))) for c in x.split(128, 2)], 2)
    def forward(s, x):
        X, Y = x.shape[-2:]; up = lambda n: math.ceil((n + 16) / 32) * 32; x = F.pad(s.lift(x), (0, up(Y) - Y, 0, up(X) - X)); ck = s.training
        for i in range(len(s.sp)): x = checkpoint(s.block, i, x, use_reentrant=False) if ck else s.block(i, x)
        x = x[..., :X, :Y]; return checkpoint(s.head, x, use_reentrant=False) if ck else s.head(x)

def inputs(D, h0, r, nm, dev):
    c = [h0[None] / nm["h"], (D.static[:1] - nm["z0"]) / nm["z1"], D.static[1:] / nm["rel"], r / nm["r"]]
    return torch.tensor(np.concatenate(c).astype("float32"), device=dev)[None]
def evaluate(net, D, starts, nm, leads):
    """Pooled errors over all start times. Forecasts: model, nothing changes, nothing changes + rain where it falls."""
    net.eval(); dev = next(net.parameters()).device; K = ["model", "persistence", "persistence+rain"]; H = D.H
    sq = {k: np.zeros(H) for k in K}; bal = {k: np.zeros(H) for k in K + ["simulation itself"]}; tf = {k: np.zeros((H, 2)) for k in K}; n = 0; per = []
    for i0 in starts:
        h0, y, r = D.get(i0); cr = np.cumsum(r, 0, dtype="float64"); n += 1
        with torch.no_grad(): q = np.maximum(h0 + net(inputs(D, h0, r, nm, dev)) [0].cpu().numpy() * nm["s"], 0)
        for k, p in zip(K, (q, np.broadcast_to(h0, y.shape), h0 + cr)):
            e = ((p.astype("float64") - y) ** 2).mean((1, 2)); sq[k] += e; bal[k] += np.abs((p.astype("float64") - h0).mean((1, 2)) - cr.mean((1, 2)))
            a, b = p >= .05, y >= .05; tf[k] += np.stack([(a & b).sum((1, 2)), (a | b).sum((1, 2))], 1)
            if k == "model": m = e
            elif k == "persistence": per.append([int(i0), float(np.sqrt(m.mean())), float(np.sqrt(e.mean()))])
        bal["simulation itself"] += np.abs((y.astype("float64") - h0).mean((1, 2)) - cr.mean((1, 2)))
    net.train(); L = [l - 1 for l in leads]; o = {}
    for k in K: o[k] = dict(rmse=[float(math.sqrt(sq[k][l] / n)) for l in L], rmse_all=float(math.sqrt(sq[k].mean() / n)), csi=[float(tf[k][l, 0] / max(tf[k][l, 1], 1)) for l in L], balance_mm=[float(1000 * bal[k][l] / n) for l in L])
    o["simulation_balance_mm"] = [float(1000 * bal["simulation itself"][l] / n) for l in L]; o["windows"] = per; return o
def table(name, o, leads):
    t = [f"\n### {name} ({len(o['windows'])} overlapping start times)\n", "| Forecast | " + " | ".join(f"RMSE {l} h (m)" for l in leads) + " | RMSE all hours (m) | Skill over persistence | " + f"Flood extent CSI {leads[-1]} h | Water-balance error {leads[-1]} h (mm) |", "|---|" + "---|" * (len(leads) + 4)]
    for k in ("model", "persistence", "persistence+rain"):
        v = o[k]; t.append(f"| {k} | " + " | ".join(f"{x:.4f}" for x in v["rmse"]) + f" | {v['rmse_all']:.4f} | {1 - v['rmse_all'] / o['persistence']['rmse_all']:+.3f} | {v['csi'][-1]:.4f} | {v['balance_mm'][-1]:.2f} |")
    return t + [f"| simulation itself |" + " |" * (len(leads) + 3) + f" {o['simulation_balance_mm'][-1]:.2f} |"]

def summary():
    J = [json.loads(p.read_text()) for p in sorted(OUT.glob("g1_*/results.json"))]; o = ["# G1 summary", ""]
    for key in sorted({(j["args"]["hours"], j["args"]["epochs"]) for j in J}):
        S = [j for j in J if (j["args"]["hours"], j["args"]["epochs"]) == key]; o += [f"## {key[0]} h forecasts, {key[1]} epochs", ""]
        for reg in ("Pakistan test", "Mozambique test"):
            o += [f"### {reg}", "", "| Weight | Seeds | RMSE all hours (m), mean (min to max) | Skill over persistence, mean | Water-balance error at last hour (mm), mean |", "|---|---|---|---|---|"]; by = {}
            for w in sorted({j["args"]["weight"] for j in S}):
                Q = {j["args"]["seed"]: j["results"][reg] for j in S if j["args"]["weight"] == w}; by[w] = Q; e = [q["model"]["rmse_all"] for q in Q.values()]; p = next(iter(Q.values()))["persistence"]["rmse_all"]
                o.append(f"| {w:g} | {sorted(Q)} | {np.mean(e):.4f} ({min(e):.4f} to {max(e):.4f}) | {1 - np.mean(e) / p:+.3f} | {np.mean([q['model']['balance_mm'][-1] for q in Q.values()]):.2f} |")
            for w in by:
                c = sorted(set(by.get(0., {})) & set(by[w]))
                if w and c: d = [100 * (by[w][s]["model"]["rmse_all"] / by[0.][s]["model"]["rmse_all"] - 1) for s in c]; o.append(f"\nWeight {w:g} compared with weight 0, same seed: RMSE changes by " + ", ".join(f"{x:+.1f}%" for x in d) + f" (seeds {c})")
            o.append("")
    (OUT / "g1_summary.md").write_text("\n".join(o) + "\n", encoding="utf-8"); print("\n".join(o))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root", nargs="?"); ap.add_argument("--weight", type=float, default=0.); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--hours", type=int, default=24); ap.add_argument("--epochs", type=int, default=60); ap.add_argument("--steps", type=int, default=100, help="random start times per epoch")
    ap.add_argument("--device", default="auto"); ap.add_argument("--check", action="store_true"); ap.add_argument("--summary", action="store_true"); a = ap.parse_args()
    if a.summary: return summary()
    root = Path(a.root); H = a.hours; leads = sorted({1, max(1, H // 4), max(1, H // 2), H}); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    dev = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if a.device == "auto" else a.device); print("device", dev, flush=True)
    P = Data(root, "Pakistan", H); u = P.hours / 336; tr = (6 * 12, int((234 * u - H) * 12)); va = range(int(240 * u) * 12, int(282 * u - H) * 12 + 1, 36); te = range(int(288 * u) * 12, int(336 * u - H) * 12 + 1, 12)
    g = [P.get(int(i)) for i in np.linspace(*tr, 12)]; d = [y - h0 for h0, y, _ in g]
    nm = dict(h=float(np.sqrt(np.mean([(x[0] ** 2).mean() for x in g]))), s=float(np.sqrt(np.mean([(x ** 2).mean() for x in d]))), b=float(np.sqrt(np.mean([x.mean((1, 2)) ** 2 for x in d]))),
              r=float(np.sqrt(np.mean([(x[2] ** 2).mean() for x in g]))), z0=float(P.static[0].mean()), z1=float(P.static[0].std()), rel=P.static[1:].std((1, 2))[:, None, None].astype("float32")); del g, d
    net = FNO2d(4 + H, H).to(dev); opt = torch.optim.Adam(net.parameters(), 1e-3, weight_decay=1e-4); N = a.epochs * a.steps; lr = torch.optim.lr_scheduler.CosineAnnealingLR(opt, N)
    print(f"{sum(p.numel() for p in net.parameters()):,} parameters; train starts hour {tr[0] / 12:g} to {tr[1] / 12:g}, {len(va)} validation and {len(te)} test starts; scales: change {nm['s']:.4f} m, mean gain {1000 * nm['b']:.2f} mm", flush=True)
    def losses(i0):
        h0, y, r = P.get(i0); c = net(inputs(P, h0, r, nm, dev))[0]; h0 = torch.tensor(h0, device=dev); dy = torch.tensor(y, device=dev) - h0
        ed = ((c - dy / nm["s"]) ** 2).mean(); gain = ((h0 + c * nm["s"]).clamp(min=0) - h0).mean((1, 2)); rain = torch.tensor(np.cumsum(r.mean((1, 2), dtype="float64")).astype("float32"), device=dev)
        return ed, (((gain - rain) / nm["b"]) ** 2).mean()
    def step():
        ed, eb = losses(int(rng.integers(tr[0], tr[1] + 1))); l = ed + a.weight * eb; opt.zero_grad(set_to_none=True); l.backward(); opt.step(); lr.step(); return ed.item(), eb.item()
    if a.check:
        ts = []
        for i in range(8): t0 = time.time(); l = step(); ts.append(time.time() - t0); print(f"  step {i + 1}: data {l[0]:.3f}, balance {l[1]:.3f}, {ts[-1]:.2f} s", flush=True)
        s = float(np.median(ts[2:])); print(f"About {s * a.steps / 60:.1f} min per epoch, {s * N / 3600:.1f} h per run of {a.epochs} epochs")
        if dev.type == "cuda": print(f"Peak GPU memory {torch.cuda.max_memory_allocated() / 2 ** 30:.2f} GB")
        t0 = time.time(); o = evaluate(net, P, list(te)[::12], nm, leads); print(f"Scoring takes about {(time.time() - t0) / len(list(te)[::12]):.1f} s per start time"); print("\n".join(table("Baselines on a few Pakistan test starts (ignore the model row, it is untrained)", o, leads))); return
    D = OUT / f"g1_h{H}_w{a.weight:g}_ep{a.epochs}_seed{a.seed}"; D.mkdir(parents=True, exist_ok=True); ck = D / "last.pt"; e0 = 0; used = 0.
    if ck.exists(): c = torch.load(ck, map_location=dev, weights_only=False); net.load_state_dict(c["net"]); opt.load_state_dict(c["opt"]); lr.load_state_dict(c["lr"]); e0, used = c["epoch"], c["time"]; rng.bit_generator.state = c["rng"]; print("continuing after epoch", e0)
    for e in range(e0, a.epochs):
        t0 = time.time(); L = np.array([step() for _ in range(a.steps)])
        if not np.isfinite(L).all(): raise SystemExit("Training became unstable (loss is not a number). Send this message back.")
        used += time.time() - t0; v = ""
        if (e + 1) % 5 == 0 or e + 1 == a.epochs: o = evaluate(net, P, va, nm, leads); v = 1 - o["model"]["rmse_all"] / o["persistence"]["rmse_all"]
        print(f"epoch {e + 1}/{a.epochs}  data {L[:, 0].mean():.4f}  balance {L[:, 1].mean():.4f}" + (f"  validation skill {v:+.3f}" if v != "" else "") + f"  {time.time() - t0:.0f} s", flush=True)
        with open(D / "log.csv", "a", newline="") as f: csv.writer(f).writerow([e + 1, L[:, 0].mean(), L[:, 1].mean(), v, round(time.time() - t0, 1)])
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), lr=lr.state_dict(), epoch=e + 1, time=used, rng=rng.bit_generator.state), D / "tmp.pt"); (D / "tmp.pt").replace(ck)
    M = Data(root, "Mozambique", H); res = {"Pakistan validation": evaluate(net, P, va, nm, leads), "Pakistan test": evaluate(net, P, te, nm, leads), "Mozambique test": evaluate(net, M, range(0, (M.hours - H) * 12 + 1, 36), nm, leads)}
    o = [f"# {H} h forecasts, water-balance weight {a.weight:g}, seed {a.seed}", "", f"{a.epochs} epochs of {a.steps} start times, {used / 3600:.2f} h of training. Skill = 1 - RMSE / persistence RMSE, so 0 means no better than nothing changes."]
    for k, v in res.items(): o += table(k, v, leads)
    (D / "results.md").write_text("\n".join(o) + "\n", encoding="utf-8"); nm["rel"] = nm["rel"].ravel().tolist(); (D / "results.json").write_text(json.dumps(dict(args=vars(a), scales=nm, leads=leads, training_hours=used / 3600, results=res), indent=1)); print("\n".join(o)); print("Saved", D / "results.md")
if __name__ == "__main__": main()
