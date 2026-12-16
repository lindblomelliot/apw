"""Testar vikter och storlek ovanpå signalerna. Bara train, ett år i taget utan historik.
1) vol-styrning av hela portföljen   2) hänsyn till korrelation mellan tillgångar   3) vikter mellan signalgrupper
Kör från slutprojekt/: python -m experiments.test_sizing"""
import warnings
import numpy as np, pandas as pd, polars as pl
import evaluation as ev
import signals as S
from strategy import load_prices

warnings.simplefilter("ignore", RuntimeWarning)
train = load_prices("train.csv")
P = train.to_pandas().set_index(ev.DATE); P.index = pd.to_datetime(P.index); A = list(P.columns)
NAMES = [k for k in S.SIGNALS if k != "mean_rev_5"]
GROUPS = {"trend": ["trend_8_32", "trend_16_64", "trend_32_128", "trend_64_256"],
          "nivå": ["breakout_50", "ma200_dist", "rsi_14"],
          "momentum": ["mom_20", "mom_250_skip20", "xs_mom_60"],
          "long": ["long_bias"]}


def nanmean(frames):
    return pd.DataFrame(np.nanmean(np.stack([f.to_numpy() for f in frames]), axis=0), index=frames[0].index, columns=A)


def vol_filter(p):
    return (S.vol(p, 250) / S.vol(p, 20)).clip(upper=1)


def pnl(pos, p):
    """Daglig pnl per tillgång med evaluations fördröjning (position dag t handlas t+2). Bara bakåt."""
    return pos.shift(2) * p.diff()


# ---------- 3) hur signalerna vägs ihop (ger kombinerad signal i risk-enheter) ----------
def comb_equal(p, sig):
    return nanmean([sig[k] for k in NAMES])


def comb_groups(p, sig):
    return nanmean([nanmean([sig[k] for k in g]) for g in GROUPS.values()])


def comb_inv_risk(p, sig, span=120):
    """Vikt per signal = 1 / hur mycket dess pnl svänger (skattat bakåt). Tills skattning finns: lika vikt."""
    v = S.vol(p)
    risk = {k: pnl(sig[k] / v, p).sum(axis=1).ewm(span=span, min_periods=40).std() for k in NAMES}
    w = pd.DataFrame({k: 1 / risk[k] for k in NAMES}); w = w.div(w.sum(axis=1), axis=0).fillna(1 / len(NAMES))
    return sum(sig[k].fillna(0).mul(w[k], axis=0) for k in NAMES) / (sum((~sig[k].isna()).mul(w[k], axis=0) for k in NAMES))


# ---------- 2) korrelation mellan tillgångar ----------
def corr_adjust(risk, p, shrink, span=120):
    """pos = D^-1 R_λ^-1 s, där R_λ = shrink*I + (1-shrink)*R. shrink=1 -> vanliga s/vol."""
    if shrink >= 1: return risk
    z = (p.diff() / S.vol(p).shift()).clip(-5, 5)
    C = z.ewm(span=span, min_periods=40).corr()
    out = risk.copy() * np.nan; I = np.eye(len(A))
    for i, d in enumerate(risk.index):
        R = C.loc[d].to_numpy()
        s = risk.iloc[i].to_numpy()
        if np.isnan(R).any() or np.isnan(s).all(): out.iloc[i] = s; continue
        Rl = shrink * I + (1 - shrink) * R
        x = np.linalg.solve(Rl, np.nan_to_num(s))
        x *= np.abs(np.nan_to_num(s)).sum() / max(np.abs(x).sum(), 1e-12)   # samma brutto-risk, bara omfördelad
        out.iloc[i] = x
    return out


# ---------- 1) vol-styrning på portföljnivå ----------
def port_target(pos, p, kind, span=60):
    if kind is None: return pos
    if kind == "kov":      # ex ante: sqrt(w' Σ w) från ewm-kovarians
        Sg = p.diff().ewm(span=span, min_periods=20).cov()
        r = pd.Series([np.sqrt(max(pos.loc[d].fillna(0) @ Sg.loc[d].fillna(0).to_numpy() @ pos.loc[d].fillna(0), 0))
                       for d in pos.index], index=pos.index)
    else:                  # realiserad: hur mycket strategins egen pnl har svängt
        r = pnl(pos, p).sum(axis=1).ewm(span=span, min_periods=20).std()
    target = r.expanding(min_periods=20).median()     # skala mot sin egen typiska risk -> ingen fast nivå behövs
    scale = (target / r).clip(0.33, 3).fillna(1)
    return pos.mul(scale, axis=0)


def strategy(p, comb=comb_equal, shrink=1.0, port=None, port_span=60):
    sig = {k: S.SIGNALS[k](p) for k in NAMES}
    risk = comb(p, sig) * vol_filter(p)
    risk = corr_adjust(risk, p, shrink)
    pos = (risk / S.vol(p)).fillna(0)
    return port_target(pos, p, port, port_span).fillna(0)


def to_pl(pos):
    d = pos.reset_index(); d[ev.DATE] = d[ev.DATE].dt.date
    return pl.from_pandas(d).with_columns(pl.col(A).fill_nan(0).fill_null(0))


def run(label, **kw):
    out = []
    for y in range(2016, 2023):
        py = P[P.index.year == y]
        prices = train.filter(pl.col(ev.DATE).dt.year() == y)
        out.append(ev.calc_key_figures(to_pl(strategy(py, **kw)), prices, key_figures=["sharpe"])["sharpe"])
    print(f"{label:30s} {np.mean(out):5.2f} {np.mean(out[:4]):5.2f} {np.mean(out[4:]):5.2f} | "
          + " ".join(f"{x:5.2f}" for x in out))


if __name__ == "__main__":
    print(f"{'(ett år i taget utan historik)':30s} 16-22 16-19 20-22 | " + " ".join(f"{y:>5d}" for y in range(2016, 2023)))
    run("nuvarande")
    print("== 1) vol-styrning av portföljen ==")
    for k in ["kov", "realiserad"]:
        for span in [20, 60]:
            run(f"{k} span {span}", port=k, port_span=span)
    print("== 2) korrelation mellan tillgångar (shrink 1 = nuvarande) ==")
    for sh in [0.75, 0.5, 0.25]: run(f"shrink {sh}", shrink=sh)
    print("== 3) vikter mellan signaler ==")
    run("lika per grupp", comb=comb_groups)
    run("1 / risk per signal", comb=comb_inv_risk)
