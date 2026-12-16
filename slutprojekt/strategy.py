"""Algo trading hackathon: strategy skeleton.

Put this file in the same folder as evaluation.py, train.csv and open_validation.csv, then run:

    pip install polars numpy matplotlib
    python strategy.py
"""

import warnings

import numpy as np
import pandas as pd
import polars as pl

import evaluation as ev
from signals import SIGNALS, vol

DATE = ev.DATE  # "AsOfDate"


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

    # Enheter = signal / volatilitet, så alla tillgångar tar ungefär lika mycket risk
    positions = (combined / vol(p)).fillna(0.0)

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
