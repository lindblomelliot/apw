"""Testar long-bias-vikt, vol-filter och mindre handel ovanpå medelsignalen. Bara train-data.
Kör från slutprojekt/: python -m experiments.test_tweaks"""
import numpy as np, pandas as pd, polars as pl, evaluation as ev, signals as S
from strategy import load_prices

train = load_prices("train.csv")
P = train.to_pandas().set_index(ev.DATE); P.index = pd.to_datetime(P.index); A = list(P.columns)
V = S.vol(P)
names = [k for k in S.SIGNALS if k not in ("mean_rev_5", "long_bias")]
sig = {k: S.SIGNALS[k](P) for k in names}
trend_mean = sum(sig.values()) / len(sig)          # 10 riktningssignaler
ratio = S.vol(P, 20) / S.vol(P, 250)                # kort vol / lång vol
PERIODS = [("2016-22", "2016-01-01", None), ("2016-19", "2016-01-01", "2020-01-01"), ("2020-22", "2020-01-01", None)]


def to_pl(pos):
    d = pos.reset_index().rename(columns={"index": ev.DATE}); d[ev.DATE] = d[ev.DATE].dt.date
    return pl.from_pandas(d).with_columns(pl.col(A).fill_nan(0).fill_null(0))


def buffer(risk, b):
    """Handla bara när målet (i risk-enheter) skiljt sig mer än b från nuvarande, och då bara till kanten av bandet."""
    x = risk.to_numpy(); out = np.zeros_like(x); cur = np.zeros(x.shape[1])
    for i in range(len(x)):
        t = np.nan_to_num(x[i]); d = t - cur
        cur = np.where(d > b, t - b, np.where(d < -b, t + b, cur)); out[i] = cur
    return pd.DataFrame(out, index=risk.index, columns=risk.columns)


def build(lb=1 / 11, filt=None, soft=False, span=1, buf=0.0):
    risk = (1 - lb) * trend_mean + lb                  # lb = andel long-bias (1/11 = nuvarande strategy.py)
    if filt:
        risk = risk * ((filt / ratio).clip(upper=1) if soft else (ratio <= filt))
    if span > 1: risk = risk.ewm(span=span).mean()
    if buf: risk = buffer(risk, buf)
    return (risk / V).fillna(0)


def score(label, **kw):
    pos = build(**kw); row = []
    for _, lo, hi in PERIODS:
        m = (pos.index >= lo) & ((pos.index < hi) if hi else True)
        k = ev.calc_key_figures(to_pl(pos[m]), train, key_figures=["sharpe", "sharpe_ex_slippage", "av_holding", "adjusted_sharpe"])
        row.append(k)
    a = row[0]
    print(f"{label:22s} SR {a['sharpe']:5.2f}  adj {a['adjusted_sharpe']:5.2f}  ex-kost {a['sharpe_ex_slippage']:5.2f}  "
          f"hold {a['av_holding']:5.1f} | 16-19 {row[1]['sharpe']:5.2f}  20-22 {row[2]['sharpe']:5.2f}")


print(" " * 23 + "(train 2016-22, sen två halvor)")
print("== bas (som strategy.py) =="); score("bas")
print("== long-bias-vikt ==")
for lb in [0, 0.2, 0.3, 0.4, 0.5]: score(f"lb {lb}", lb=lb)
print("== vol-filter (kort/lång vol) ==")
for f in [1.5, 2, 2.5]: score(f"hårt > {f}", filt=f)
for f in [1, 1.5, 2]: score(f"mjukt {f}/ratio", filt=f, soft=True)
print("== smoothing (ewm span) ==")
for s in [3, 5, 10, 20]: score(f"span {s}", span=s)
print("== buffer (risk-enheter) ==")
for b in [0.1, 0.2, 0.3, 0.5]: score(f"buffer {b}", buf=b)
