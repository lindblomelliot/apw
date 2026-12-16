"""Som den hemliga perioden: kör strategin på ett år i taget UTAN historik före.
Jämför med samma strategi med full historik och med benchmark (long-only, skalad med vol).
Kör: python test_no_history.py"""
import numpy as np
import pandas as pd
import polars as pl

import evaluation as ev
from signals import vol
from strategy import load_prices, my_strategy

full = pl.concat([load_prices("train.csv"), load_prices("open_validation.csv")])
A = [c for c in full.columns if c != ev.DATE]
year = pl.col(ev.DATE).dt.year()


def benchmark(prices):
    p = prices.to_pandas().set_index(ev.DATE)[A]
    return pl.from_pandas((1 / vol(p)).fillna(0).reset_index()).with_columns(pl.col(ev.DATE).cast(pl.Date))


def sharpe(pos, prices):
    return ev.calc_key_figures(pos, prices, key_figures=["sharpe"])["sharpe"]


with_hist = my_strategy(full)
rows = []
for y in range(2016, 2024):
    prices = full.filter(year == y)                          # bara det här året
    pos = my_strategy(prices)
    active = int((pos.select(A).to_numpy() != 0).any(axis=1).argmax())
    rows.append({
        "år": y,
        "utan historik": sharpe(pos, prices),
        "med historik": sharpe(with_hist.filter(year == y), full),
        "benchmark utan hist.": sharpe(benchmark(prices), prices),
        "första dag med position": active,
    })

pd.set_option("display.width", 200)
df = pd.DataFrame(rows).set_index("år")
print(df.round(2).to_string())
print("\nsnitt 2016-22:\n", df.loc[2016:2022].drop(columns="första dag med position").mean().round(2))
