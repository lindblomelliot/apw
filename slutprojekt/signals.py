"""Signaler för slutprojektet. Alla tar en pandas-DataFrame med priser (datum x tillgång)
och använder bara data fram till och med dag t (inga shift(-n)).

Elias kör strategin på den hemliga perioden UTAN historik före, så varje signal ska ge
värden så tidigt som möjligt: korta min_periods, fasta skalor i stället för att skatta
dem på datan, och momentum som använder den historik som finns om fönstret inte är fullt."""

import numpy as np
import pandas as pd

# Typisk storlek (medel av |signal|) skattad en gång på train.csv, så att normaliseringen
# funkar från dag 1. Momentum delas med sqrt(fönster) först och har därför en gemensam skala.
SCALE = {
    "trend_8_32": 1.60,
    "trend_16_64": 2.30,
    "trend_32_128": 3.25,
    "trend_64_256": 4.37,
    "momentum": 0.85,
    "mean_rev_5": 0.86,
    "ma200_dist": 7.39,
}
MIN_DAYS = 10  # färre dagar än så ger för brusiga skattningar


def vol(p: pd.DataFrame, span: int = 60) -> pd.DataFrame:
    """Daglig volatilitet i prisenheter (samma enhet som evaluation.py använder)."""
    return p.diff().ewm(span=span, min_periods=MIN_DAYS).std()


def _norm(x: pd.DataFrame, scale: float) -> pd.DataFrame:
    """Skala signalen så den hamnar runt ±1."""
    return (x / scale).clip(-2, 2)


def _lagged(p: pd.DataFrame, n: int) -> pd.DataFrame:
    """Priset för n dagar sedan, eller första priset om det inte finns så mycket historik."""
    return p.shift(n).fillna(p.iloc[0])


def trend(p, fast, slow):
    raw = (p.ewm(span=fast).mean() - p.ewm(span=slow).mean()) / vol(p)
    return _norm(raw, SCALE[f"trend_{fast}_{slow}"])


def breakout(p, n=50):
    lo, hi = p.rolling(n, min_periods=MIN_DAYS).min(), p.rolling(n, min_periods=MIN_DAYS).max()
    return (2 * (p - lo) / (hi - lo) - 1).clip(-1, 1)


def momentum(p, n=20, skip=0):
    days = pd.Series(np.arange(len(p)), index=p.index)          # dagar av historik hittills
    window = (days.clip(upper=n) - skip).clip(lower=1)          # så långt fönster som finns
    raw = (p.shift(skip) - _lagged(p, n)).div(vol(p)).div(np.sqrt(window), axis=0)
    return _norm(raw, SCALE["momentum"])


def mean_reversion(p, n=5):
    return _norm(-(p - p.rolling(n).mean()) / vol(p), SCALE["mean_rev_5"])


def ma_distance(p, n=200):
    raw = (p - p.rolling(n, min_periods=MIN_DAYS).mean()) / vol(p)
    return _norm(raw, SCALE["ma200_dist"])


def xs_momentum(p, n=60):
    """Tvärsnitt: ranka tillgångarna mot varandra, bäst = +1, sämst = -1."""
    r = (p - _lagged(p, n)) / vol(p)
    return r.rank(axis=1, pct=True) * 2 - 1


def rsi(p, n=14):
    d = p.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n).mean()
    return (100 - 100 / (1 + up / down) - 50) / 50


def long_bias(p):
    return pd.DataFrame(1.0, index=p.index, columns=p.columns)


def vol_ratio(p):
    """Inte en riktning, bara en feature: kort vol / lång vol."""
    return (vol(p, 20) / vol(p, 250)).clip(0, 4)


SIGNALS = {
    "trend_8_32": lambda p: trend(p, 8, 32),
    "trend_16_64": lambda p: trend(p, 16, 64),
    "trend_32_128": lambda p: trend(p, 32, 128),
    "trend_64_256": lambda p: trend(p, 64, 256),
    "breakout_50": breakout,
    "mom_20": momentum,
    "mom_250_skip20": lambda p: momentum(p, 250, 20),
    "mean_rev_5": mean_reversion,
    "ma200_dist": ma_distance,
    "xs_mom_60": xs_momentum,
    "rsi_14": rsi,
    "long_bias": long_bias,
}

FEATURES_EXTRA = {"vol_ratio": vol_ratio}
