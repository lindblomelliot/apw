"""Testar signaler som använder open/high/low/volume, inte bara close. Bara train.
1) varje ny signal för sig (med historik, 2016-22 + halvor) och korrelation med nuvarande medelsignal
2) nuvarande strategi + en ny signal i taget, ett år i taget utan historik (som hemliga datan)
Kör från slutprojekt/: python -m experiments.test_ohlcv"""
import warnings
import numpy as np, pandas as pd, polars as pl
import evaluation as ev
import signals as S

warnings.simplefilter("ignore", RuntimeWarning)
bars = pl.read_csv("train.csv", try_parse_dates=True)
W = {f: bars.pivot(on="asset", index="date", values=f).sort("date").to_pandas().set_index("date").astype(float)
     for f in ["open", "high", "low", "close", "volume"]}
A = list(W["close"].columns)
close_pl = pl.from_pandas(W["close"].reset_index().rename(columns={"date": ev.DATE})).with_columns(pl.col(ev.DATE).cast(pl.Date))


def ewm(x, n): return x.ewm(span=n, min_periods=S.MIN_DAYS).mean()


def z(x):
    """Fast skala: dela med medel av |x| över hela train. (Fusk-fritt nog för att jämföra tecken/styrka;
    vid ev. införande skattas den en gång och hårdkodas som SCALE i signals.py.)"""
    return (x / x.abs().stack().mean()).clip(-2, 2)


# ---------- nya signaler (positivt = long) ----------
def clv(w, n=20):
    """Var stänger dagen i dagens spann? +1 = på high, -1 = på low. Snitt över n dagar."""
    c, h, l = w["close"], w["high"], w["low"]
    return ewm((2 * (c - l) / (h - l) - 1).fillna(0), n)


def intraday_mom(w, n=20):
    """Summa av open->close-rörelser (i vol-enheter)."""
    return z(ewm((w["close"] - w["open"]) / S.vol(w["close"]), n))


def overnight_mom(w, n=20):
    """Summa av close->nästa open (gap) i vol-enheter."""
    return z(ewm((w["open"] - w["close"].shift()) / S.vol(w["close"]), n))


def donchian(w, n=50):
    """Breakout på high/low i stället för close."""
    hi = w["high"].rolling(n, min_periods=S.MIN_DAYS).max(); lo = w["low"].rolling(n, min_periods=S.MIN_DAYS).min()
    return (2 * (w["close"] - lo) / (hi - lo) - 1).clip(-1, 1)


def obv_trend(w, fast=16, slow=64):
    """On-balance volume: volym med tecknet på dagens rörelse, sen trend på den."""
    rv = w["volume"] / w["volume"].rolling(60, min_periods=S.MIN_DAYS).mean()
    obv = (np.sign(w["close"].diff()) * rv).cumsum()
    return z(ewm(obv, fast) - ewm(obv, slow))


def vol_weighted_mom(w, n=20):
    """Momentum där dagar med hög volym väger mer."""
    rv = (w["volume"] / w["volume"].rolling(60, min_periods=S.MIN_DAYS).mean()).clip(0, 4)
    return z(ewm(w["close"].diff() / S.vol(w["close"]) * rv, n))


def volume_spike_rev(w, n=5):
    """Hög volym + stor rörelse brukar backa? (kortsiktig reversal)"""
    rv = (w["volume"] / w["volume"].rolling(60, min_periods=S.MIN_DAYS).mean()).clip(0, 4)
    return z(-ewm(w["close"].diff() / S.vol(w["close"]) * (rv > 1.5), n))


def range_vol(w, span=60):
    """Parkinson-vol från high/low, i prisenheter. Alternativ till close-till-close-vol för sizing."""
    hl2 = np.log(w["high"] / w["low"]) ** 2
    return np.sqrt(hl2.ewm(span=span, min_periods=S.MIN_DAYS).mean() / (4 * np.log(2))) * w["close"]


NEW = {"clv_20": clv, "intraday_mom_20": intraday_mom, "overnight_mom_20": overnight_mom, "donchian_50": donchian,
       "obv_trend": obv_trend, "vol_w_mom_20": vol_weighted_mom, "vol_spike_rev": volume_spike_rev}


# ---------- strategi (samma som strategy.py, plus extra signaler) ----------
def strategy(w, extra=(), flip=(), sizing="close"):
    p = w["close"]
    sigs = [S.SIGNALS[k](p) for k in S.SIGNALS if k != "mean_rev_5"]
    sigs += [(-1 if k in flip else 1) * NEW[k](w) for k in extra]
    comb = pd.DataFrame(np.nanmean(np.stack([s.to_numpy() for s in sigs]), axis=0), index=p.index, columns=A)
    comb = comb * (S.vol(p, 250) / S.vol(p, 20)).clip(upper=1)
    v = S.vol(p) if sizing == "close" else range_vol(w)
    return (comb / v).fillna(0)


def to_pl(pos):
    d = pos.reset_index().rename(columns={"date": ev.DATE, "index": ev.DATE}); d[ev.DATE] = pd.to_datetime(d[ev.DATE]).dt.date
    return pl.from_pandas(d).with_columns(pl.col(A).fill_nan(0).fill_null(0))


def sharpe(pos, prices=close_pl):
    return ev.calc_key_figures(to_pl(pos), prices, key_figures=["sharpe"])["sharpe"]


def periods(pos):
    ix = pos.index.astype("datetime64[ns]")
    return [sharpe(pos[(ix >= lo) & (ix < hi)]) for lo, hi in
            [("2016", "2023"), ("2016", "2020"), ("2020", "2023")]]


def no_history(**kw):
    """Snitt-Sharpe 2016-22, strategin körd på ett år i taget utan historik."""
    out = []
    for y in range(2016, 2023):
        m = W["close"].index.year == y
        wy = {f: x[m] for f, x in W.items()}
        out.append(sharpe(strategy(wy, **kw), close_pl.filter(pl.col(ev.DATE).dt.year() == y)))
    return np.mean(out), np.mean(out[:4]), np.mean(out[4:])


if __name__ == "__main__":
    base = strategy(W)
    base_sig = base * S.vol(W["close"])
    print("== 1) nya signaler för sig (med historik) ==")
    print(f"{'':20s} {'16-22':>6s} {'16-19':>6s} {'20-22':>6s}  korr. m. nuvarande")
    for k, f in NEW.items():
        s = f(W)
        sr = periods((s / S.vol(W["close"])).fillna(0))
        corr = pd.concat([s.stack(), base_sig.stack()], axis=1).dropna().corr().iloc[0, 1]
        print(f"{k:20s} {sr[0]:6.2f} {sr[1]:6.2f} {sr[2]:6.2f}  {corr:5.2f}")

    print("\n== 2) nuvarande + en signal, utan historik (snitt per år) ==")
    print(f"{'':28s} {'16-22':>6s} {'16-19':>6s} {'20-22':>6s}")
    r = no_history(); print(f"{'nuvarande':28s} {r[0]:6.2f} {r[1]:6.2f} {r[2]:6.2f}")
    r = no_history(sizing="range"); print(f"{'nuvarande, range-vol sizing':28s} {r[0]:6.2f} {r[1]:6.2f} {r[2]:6.2f}")
    for k in NEW:
        for fl in [(), (k,)]:
            r = no_history(extra=(k,), flip=fl)
            print(f"{'+ ' + ('-' if fl else '') + k:28s} {r[0]:6.2f} {r[1]:6.2f} {r[2]:6.2f}")
