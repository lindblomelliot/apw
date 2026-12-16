"""Testar candle-/volymmönster (listan från 16 dec) som dagliga varianter. Bara train.
Intradagsgrejer (ORB, VWAP, slutet av sessionen) går inte med dagsdata, så de är dagliga proxies.
Varje mönster ger händelser (+1/-1) som hålls med ewm, så positionen klingar av efter några dagar.
Kör från slutprojekt/: python -m experiments.test_patterns"""
import numpy as np, pandas as pd
import signals as S
from experiments import test_ohlcv as T

W = T.W
f = lambda b: b.astype(float)


class D:
    """Allt mönstren behöver, räknat från w (så testet utan historik bara ser det årets data)."""
    def __init__(self, w):
        self.O, self.H, self.L, self.C, self.V = (w[k] for k in ["open", "high", "low", "close", "volume"])
        H, L, C, V = self.H, self.L, self.C, self.V
        self.vol = S.vol(C)
        self.rv = (V / V.rolling(60, min_periods=S.MIN_DAYS).mean().shift()).fillna(1)  # volym mot senaste snittet
        self.rng = H - L
        self.avg_rng = self.rng.rolling(20, min_periods=S.MIN_DAYS).mean().shift()
        self.clv = ((C - L) / self.rng).fillna(0.5)                                     # 0 = stängde på low, 1 = high
        r = lambda x, n, fn: getattr(x.rolling(n, min_periods=S.MIN_DAYS), fn)().shift()
        self.hi20, self.lo20, self.hi50, self.lo50 = r(H, 20, "max"), r(L, 20, "min"), r(H, 50, "max"), r(L, 50, "min")


def hold(events, n=10):
    """Gör om händelser till en position som klingar av (ewm), skalad runt ±1."""
    return T.z(events.ewm(span=n, min_periods=1).mean())


def oh_ol(w):
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    bull = (O - L < 0.1 * rng) & (C > O) & (rv > 1.2)       # öppnade på low, stängde upp, hög volym
    bear = (H - O < 0.1 * rng) & (C < O) & (rv > 1.2)
    return hold(f(bull) - f(bear))


def orb_daily(w):
    """Proxy: bryter gårdagens spann (i stället för öppningsintervallet) med stigande volym."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    return hold(f((C > H.shift()) & (rv > 1)) - f((C < L.shift()) & (rv > 1)))


def gap_and_go(w):
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    gap = (O - C.shift()) / vol
    up = (gap > 0.5) & (C > O) & (rv > 1.2); dn = (gap < -0.5) & (C < O) & (rv > 1.2)
    return hold(f(up) - f(dn))


def prior_hl_breakout(w):
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    return hold(f((C > hi20) & (rv > 1)) - f((C < lo20) & (rv > 1)), 20)


def fakeout(w):
    """Sticker över 20d-high men stänger under -> short; tvärtom vid low -> long."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    return hold(f((L < lo20) & (C > lo20)) - f((H > hi20) & (C < hi20)))


def sr_pullback(w):
    """Testar 50d-low (support) och studsar med volym -> long; tvärtom vid resistance."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    sup = (L - lo50 < 0.5 * vol) & (clv > 0.5) & (rv > 1); res = (hi50 - H < 0.5 * vol) & (clv < 0.5) & (rv > 1)
    return hold(f(sup) - f(res))


def close_location(w):
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    return hold(f(clv > 0.75) - f(clv < 0.25), 5)


def c2c_momentum(w):
    """Andel av de senaste 5 dagarna som stängt upp minus ned."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    return np.sign(C.diff()).rolling(5, min_periods=1).mean()


def volume_breakout(w):
    """Konsolidering (smalt 20d-spann i vol-enheter) och sen breakout med volym >= 1.5x."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    tight = ((hi20 - lo20) / (vol * np.sqrt(20))) < 2.5
    return hold(f(tight & (C > hi20) & (rv >= 1.5)) - f(tight & (C < lo20) & (rv >= 1.5)), 20)


def climax_reversal(w):
    """Lång trend + volymspik + brett spann eller avvisande veke -> handla mot trenden."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    tr = S.trend(C, 16, 64)
    wide = rng > 2 * avg_rng
    up_end = (tr > 1) & (rv > 2) & (wide | (clv < 0.3)); dn_end = (tr < -1) & (rv > 2) & (wide | (clv > 0.7))
    return hold(f(dn_end) - f(up_end))


def vwap_pullback(w):
    """Proxy: 20d-VWAP. Upptrend (över stigande VWAP), dagens low når ned till VWAP och close över -> long."""
    d = D(w); O, H, L, C, V, vol, rv, rng, avg_rng, clv = d.O, d.H, d.L, d.C, d.V, d.vol, d.rv, d.rng, d.avg_rng, d.clv
    hi20, lo20, hi50, lo50 = d.hi20, d.lo20, d.hi50, d.lo50
    vw = (C * V).rolling(20, min_periods=S.MIN_DAYS).sum() / V.rolling(20, min_periods=S.MIN_DAYS).sum()
    rising = vw > vw.shift(5)
    up = rising & (L <= vw) & (C > vw) & (rv > 1); dn = ~rising & (H >= vw) & (C < vw) & (rv > 1)
    return hold(f(up) - f(dn))


PATTERNS = {"oh_ol": oh_ol, "orb_daily": orb_daily, "gap_and_go": gap_and_go, "prior_hl_breakout": prior_hl_breakout,
            "fakeout": fakeout, "sr_pullback": sr_pullback, "close_location": close_location,
            "c2c_momentum": c2c_momentum, "volume_breakout": volume_breakout, "climax_reversal": climax_reversal,
            "vwap_pullback": vwap_pullback}

if __name__ == "__main__":
    vol = S.vol(W['close']); base_sig = T.strategy(W) * vol
    print(f"{'':18s} {'16-22':>6s} {'16-19':>6s} {'20-22':>6s} {'1d-lag':>6s} {'händ/år':>7s} {'korr':>5s} | "
          f"{'+i strategin utan historik 16-22 / 16-19 / 20-22'}")
    r = T.no_history(); print(f"{'(nuvarande)':18s} {'':>45s} | {r[0]:.2f} / {r[1]:.2f} / {r[2]:.2f}")
    for k, fn in PATTERNS.items():
        s = fn(W)
        pos = (s / vol).fillna(0)
        sr = T.periods(pos)
        lag = T.sharpe(pos.shift().fillna(0)[pos.index.year >= 2016])
        corr = pd.concat([s.stack(), base_sig.stack()], axis=1).dropna().corr().iloc[0, 1]
        ev_year = (s.diff().abs() > 0.05).sum().sum() / 8 / 15          # grovt: dagar med ny händelse per tillgång och år
        T.NEW[k] = fn                                 # så T.strategy kan lägga till den
        r = T.no_history(extra=(k,))
        print(f"{k:18s} {sr[0]:6.2f} {sr[1]:6.2f} {sr[2]:6.2f} {lag:6.2f} {ev_year:7.0f} {corr:5.2f} | "
              f"{r[0]:.2f} / {r[1]:.2f} / {r[2]:.2f}")
