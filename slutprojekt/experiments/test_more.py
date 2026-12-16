"""Fler tester ovanpå nuvarande strategy.py. Bara train, ett år i taget utan historik.
1) trend-hastigheter och vikt snabb/långsam   2) momentum mellan tillgångarna, mer vikt
3) krympning av korrelationen + long-tilt     4) stresstest (per tillgång, halvår, drawdown)
Kör från slutprojekt/: python -m experiments.test_more"""
import warnings
import numpy as np, pandas as pd, polars as pl
import evaluation as ev
import signals as S
from strategy import load_prices, corr_adjust, risk_target

warnings.simplefilter("ignore", RuntimeWarning)
train = load_prices("train.csv")
P = train.to_pandas().set_index(ev.DATE); P.index = pd.to_datetime(P.index); A = list(P.columns)
BASE = [k for k in S.SIGNALS if k != "mean_rev_5"]

# Nya trend-hastigheter: skala skattad en gång på train, som SCALE i signals.py
for f, s in [(4, 16), (128, 512)]:
    raw = (P.ewm(span=f).mean() - P.ewm(span=s).mean()) / S.vol(P)
    S.SCALE[f"trend_{f}_{s}"] = float(raw.abs().stack().mean())
# Momentum mellan tillgångarna på fler horisonter
EXTRA = {"trend_4_16": lambda p: S.trend(p, 4, 16), "trend_128_512": lambda p: S.trend(p, 128, 512),
         **{f"xs_mom_{n}": (lambda p, n=n: S.xs_momentum(p, n)) for n in [20, 120, 250]}}
ALL = {**S.SIGNALS, **EXTRA}


def build(p, weights=None, shrink=0.5, tilt=0.0):
    """Som my_strategy, men med vikt per signal, valfri krympning och extra long-tilt (efter korrelationen)."""
    weights = weights or {k: 1.0 for k in BASE}
    num = sum(ALL[k](p).fillna(0) * w for k, w in weights.items() if w)
    den = sum((~ALL[k](p).isna()) * w for k, w in weights.items() if w)
    comb = (num / den) * (S.vol(p, 250) / S.vol(p, 20)).clip(upper=1)
    comb = corr_adjust(comb, p, shrink) + tilt
    return risk_target((comb / S.vol(p)).fillna(0), p).fillna(0)


def to_pl(pos):
    d = pos.reset_index(); d[ev.DATE] = d[ev.DATE].dt.date
    return pl.from_pandas(d).with_columns(pl.col(list(pos.columns)).fill_nan(0).fill_null(0))


def sharpe(pos, prices):
    return ev.calc_key_figures(to_pl(pos), prices, key_figures=["sharpe"])["sharpe"]


def run(label, **kw):
    out = []
    for y in range(2016, 2023):
        out.append(sharpe(build(P[P.index.year == y], **kw), train.filter(pl.col(ev.DATE).dt.year() == y)))
    print(f"{label:34s} {np.mean(out):5.2f} {np.mean(out[:4]):5.2f} {np.mean(out[4:]):5.2f} | "
          + " ".join(f"{x:5.2f}" for x in out))
    return out


def w(**changes):
    base = {k: 1.0 for k in BASE}; base.update(changes); return base


if __name__ == "__main__":
    hdr = f"{'(ett år i taget utan historik)':34s} 16-22 16-19 20-22 | " + " ".join(f"{y:>5d}" for y in range(2016, 2023))
    print(hdr); run("nuvarande")
    T = ["trend_8_32", "trend_16_64", "trend_32_128", "trend_64_256"]
    print("== 1) trend-hastigheter ==")
    run("+ trend 4/16", weights=w(trend_4_16=1))
    run("+ trend 128/512", weights=w(trend_128_512=1))
    run("bara snabba trender (8/32,16/64)", weights=w(trend_32_128=0, trend_64_256=0))
    run("bara långsamma (32/128,64/256)", weights=w(trend_8_32=0, trend_16_64=0))
    run("långsamma x2", weights=w(trend_32_128=2, trend_64_256=2))
    run("snabba x2", weights=w(trend_8_32=2, trend_16_64=2))
    run("trend x2 (alla fyra)", weights=w(**{k: 2 for k in T}))
    print("== 2) momentum mellan tillgångarna ==")
    for x in [2, 4]: run(f"xs_mom_60 x{x}", weights=w(xs_mom_60=x))
    run("+ xs 20/120/250", weights=w(xs_mom_20=1, xs_mom_120=1, xs_mom_250=1))
    run("+ xs 120/250", weights=w(xs_mom_120=1, xs_mom_250=1))
    run("bara xs (20/60/120/250)", weights={k: 1 for k in ["xs_mom_20", "xs_mom_60", "xs_mom_120", "xs_mom_250"]})
    print("== 3) krympning + long-tilt ==")
    for sh in [0.25, 0.5, 0.75]:
        for t in [0, 0.1, 0.2]:
            if (sh, t) != (0.5, 0): run(f"krympning {sh}, tilt {t}", shrink=sh, tilt=t)

    print("== 4) stresstest (nuvarande strategi, utan historik) ==")
    # a) halvår i taget utan historik
    hs = []
    for y in range(2015, 2023):
        for h in [1, 2]:
            m = (P.index.year == y) & ((P.index.month <= 6) if h == 1 else (P.index.month > 6))
            pr = train.filter((pl.col(ev.DATE).dt.year() == y) & ((pl.col(ev.DATE).dt.month() <= 6) == (h == 1)))
            hs.append((f"{y}H{h}", sharpe(build(P[m]), pr)))
    v = np.array([x for _, x in hs])
    print(f"halvår: snitt {v.mean():.2f}, median {np.median(v):.2f}, andel > 0 {np.mean(v > 0):.0%}, "
          f"sämst {min(hs, key=lambda t: t[1])}, bäst {max(hs, key=lambda t: t[1])}")
    # b) år 2016-22 utan historik, ihopklistrat: per tillgång, drawdown, kostnad
    pos = pd.concat([build(P[P.index.year == y]) for y in range(2016, 2023)])
    k = ev.calc_key_figures(to_pl(pos), train, key_figures=["sharpe_per_instrument", "returns", "sharpe"])
    print("per tillgång:", " ".join(f"{a}:{x:.2f}" for a, x in k["sharpe_per_instrument"].items()))
    r = np.nan_to_num(k["returns"]["returns"].to_numpy()); eq = np.cumsum(r); dd = eq - np.maximum.accumulate(eq)
    print(f"max drawdown = {-dd.min() / r.std() / np.sqrt(260):.1f} års-std, längsta tid under topp "
          f"{max(np.diff(np.flatnonzero(dd == 0)))} dagar")
    for c in [-0.04, -0.06]:
        print(f"kostnad x{c / -0.02:.0f}: Sharpe {ev.calc_key_figures(to_pl(pos), train, costs=c, key_figures=['sharpe'])['sharpe']:.2f}"
              f" (normal {k['sharpe']:.2f})")
    # c) tappa en tillgång i taget, och slumpade 10 av 15
    def run_assets(cols):
        return np.mean([sharpe(build(P.loc[P.index.year == y, cols]),
                               train.filter(pl.col(ev.DATE).dt.year() == y).select(ev.DATE, *cols)) for y in range(2016, 2023)])
    loo = {a: run_assets([c for c in A if c != a]) for a in A}
    print("utan en tillgång:", f"min {min(loo.values()):.2f} ({min(loo, key=loo.get)}), max {max(loo.values()):.2f} ({max(loo, key=loo.get)})")
    rng = np.random.default_rng(0)
    sub = [run_assets(list(rng.choice(A, 10, replace=False))) for _ in range(10)]
    print(f"slumpade 10 av 15 (10 ggr): snitt {np.mean(sub):.2f}, min {min(sub):.2f}, max {max(sub):.2f}")
