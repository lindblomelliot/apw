# Final project – algo trading hackathon

**Group:** Elliot Lindblom, Emil Wiwen-Nilsson

Run: `pip install polars pandas numpy matplotlib`, put `train.csv` and `open_validation.csv` in this folder, then `python strategy.py`. The strategy is `my_strategy()` in `strategy.py`. It uses `signals.py`.

| File | What it is |
|---|---|
| `strategy.py` | The strategy (`my_strategy`) |
| `signals.py` | The 11 signals it averages |
| `evaluation.py` | The course scoring file, unchanged |
| `test_no_history.py` | Main test: one year at a time without history |
| `experiments/` | Everything else we tried. Run from this folder, e.g. `python -m experiments.test_signals` (needs scikit-learn) |

## Idea

A diversified trend-following strategy with risk-based sizing:

1. **Signals.** Average of 11 simple signals per asset (`signals.py`): four EWMA trend crossovers (8/32 to 64/256), 50-day breakout, distance to the 200-day mean, 20- and 250-day momentum, cross-sectional momentum, RSI and a small constant long bias. Averaging instead of picking the best one makes overfitting less likely.
2. **Volatility filter.** Scale positions down when 20-day vol is above 250-day vol (turbulent markets).
3. **Correlation adjustment.** Assets that move together get less weight (signal × inverse correlation matrix, shrunk 50 % towards identity).
4. **Risk parity per asset.** Units = signal / volatility, so every asset carries about the same risk.
5. **Portfolio vol targeting.** The whole book is scaled each day so its estimated risk √(w'Σw) stays near its typical level.

**No history is needed.** Every signal is defined from day 10, and the normalisation scales are fixed (estimated once on `train.csv`). The hidden period can start cold.

## How it was tested

- All choices were made on `train.csv` only. `open_validation.csv` (2023) was checked once at the end of each step.
- The main test (`test_no_history.py`) runs the strategy on **one year at a time without any history**, like on the hidden data.
- Sharpe includes costs and the 2-day lag from `evaluation.py`.

| | Sharpe |
|---|---|
| 2016–22, one year at a time, no history (mean) | 1.22 |
| Benchmark (long only, vol-scaled), same test | 0.71 |
| 2023 validation, no history | 0.17 (benchmark 0.17) |

Things that did **not** help: mean reversion, ML on the signals (ExtraTrees and Ridge, walk-forward), smoothing positions to cut costs (costs are only about 0.05 Sharpe), signals from open/high/low/volume and candle patterns. See `experiments/` (scripts and our notes in Swedish, `PLAN.md`).

## When it can fail

- **Choppy, trendless markets** with sharp reversals. Trend signals get whipsawed. 2016, 2021 and 2023 were weak years.
- **Sudden crashes after calm periods.** The vol filter and vol targeting react only after volatility has already gone up.
- **A strong market-wide rally.** The correlation adjustment removes most of the common long exposure, so we earn less than a long-only portfolio.
- **The first ~10 days** of the hidden period have no positions, and estimates are noisy during the first months.
- **A short period.** Sharpe over one year is very noisy. Our yearly results range from about −0.1 to 2.4, and only half of all half-years are positive.
- **A few assets drive the result.** Without A11 the 2016–22 Sharpe drops from 1.22 to 0.68. If the hidden period has fewer clear trends in a few assets, it will be weaker.
