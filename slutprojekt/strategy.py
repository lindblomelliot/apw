"""Final project strategy: averaged trend signals, vol filter, correlation adjustment,
risk parity per asset and portfolio vol targeting. See README.md.

Put this file in the same folder as evaluation.py, signals.py, train.csv and open_validation.csv, then run:

    pip install polars pandas numpy matplotlib
    python strategy.py
"""

import warnings

import numpy as np
import pandas as pd
import polars as pl

import evaluation as ev
from signals import SIGNALS, vol

DATE = ev.DATE  # "AsOfDate"
CORR_SHRINK = 0.5  # hur mycket korrelationen dras mot noll (1 = ignorera korrelation)
RISK_SPAN = 60  # fönster för kovariansen i vol-styrningen


def corr_adjust(risk: pd.DataFrame, p: pd.DataFrame, shrink: float = CORR_SHRINK, span: int = 120) -> pd.DataFrame:
    """Ge mindre vikt åt tillgångar som rör sig ihop: s -> R^-1 s, där R är korrelationen
    (krympt mot I). Bruttorisken per dag behålls, den fördelas bara om."""
    z = (p.diff() / vol(p).shift()).clip(-5, 5)
    corr = z.ewm(span=span, min_periods=40).corr()
    eye = np.eye(p.shape[1])
    out = risk.to_numpy().copy()
    for i, d in enumerate(risk.index):
        R, s = corr.loc[d].to_numpy(), np.nan_to_num(out[i])
        if np.isnan(R).any() or not s.any():
            continue  # för lite historik än: behåll signalen som den är
        x = np.linalg.solve(shrink * eye + (1 - shrink) * R, s)
        out[i] = x * np.abs(s).sum() / max(np.abs(x).sum(), 1e-12)
    return pd.DataFrame(out, index=risk.index, columns=risk.columns)


def risk_target(pos: pd.DataFrame, p: pd.DataFrame, span: int = RISK_SPAN) -> pd.DataFrame:
    """Vol-styrning av hela portföljen: skatta risken sqrt(w' Σ w) varje dag och skala boken
    mot sin egen typiska (median-)risk, så risken blir jämn över tid."""
    cov = p.diff().ewm(span=span, min_periods=20).cov()
    w = pos.fillna(0).to_numpy()
    risk = pd.Series(
        [np.sqrt(max(w[i] @ np.nan_to_num(cov.loc[d].to_numpy()) @ w[i], 0)) for i, d in enumerate(pos.index)],
        index=pos.index,
    )
    scale = (risk.expanding(min_periods=20).median() / risk).clip(0.33, 3).fillna(1)
    return pos.mul(scale, axis=0)


def load_prices(path: str) -> pl.DataFrame:
    """Reads a long csv (date, asset, open, high, low, close, volume) and returns
    the format evaluation.py wants: AsOfDate + one close-price column per asset."""
    bars = pl.read_csv(path, try_parse_dates=True)
    prices = bars.pivot(on="asset", index="date", values="close").rename({"date": DATE})
    return prices.with_columns(pl.col(DATE).cast(pl.Date)).sort(DATE)


def my_strategy(prices: pl.DataFrame) -> pl.DataFrame:
    """Returns positions: AsOfDate + one column per asset, the number of units to hold each day.

    A position dated day t is traded on the close of day t+2, so only use data up to day t
    (rolling windows and shift(+n) are fine, shift(-n) looks into the future).
    """
    assets = [c for c in prices.columns if c != DATE]
    p = prices.to_pandas().set_index(DATE)[assets]

    # Medelvärde av 11 signaler (alla från signals.py utom mean reversion, som förlorade på train)
    names = [k for k in SIGNALS if k != "mean_rev_5"]
    # Medel av de signaler som har värden just den dagen, så en saknad signal inte nollar allt
    stacked = np.stack([SIGNALS[k](p).to_numpy() for k in names])
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # "mean of empty slice" de första dagarna
        combined = pd.DataFrame(np.nanmean(stacked, axis=0), index=p.index, columns=assets)

    # Mjukt vol-filter: skala ner när kort vol är högre än lång vol (oroliga perioder)
    combined = combined * (vol(p, 250) / vol(p, 20)).clip(upper=1)

    # Mindre vikt åt tillgångar som rör sig ihop
    combined = corr_adjust(combined, p)

    # Enheter = signal / volatilitet, så alla tillgångar tar ungefär lika mycket risk
    positions = (combined / vol(p)).fillna(0.0)

    # Vol-styrning: skala hela portföljen så den totala risken blir jämn över tid
    positions = risk_target(positions, p).fillna(0.0)

    out = positions.reset_index()
    return pl.from_pandas(out).with_columns(pl.col(DATE).cast(pl.Date)).select(DATE, *assets)


if __name__ == "__main__":
    train = load_prices("train.csv")
    val = load_prices("open_validation.csv")
    full = pl.concat([train, val])  # train is history for the rolling windows in validation
    val_start = val[DATE][0]

    print("Train:", ev.calc_key_figures(my_strategy(train), train))

    val_positions = my_strategy(full).filter(pl.col(DATE) >= val_start)
    print("Open validation:", ev.calc_key_figures(val_positions, full))

    # TODO (optional): save the evaluation dashboard
    # ev.plot_key_figures(val_positions, full).savefig("dashboard.png")
