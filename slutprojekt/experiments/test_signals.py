"""Testar varje signal för sig, medelvärden och ExtraTrees/Ridge walk-forward. Kör från slutprojekt/: python -m experiments.test_signals"""
import time
import numpy as np, pandas as pd, polars as pl, evaluation as ev, signals as S
from strategy import load_prices
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
D=""
train=load_prices(D+"train.csv"); val=load_prices(D+"open_validation.csv")
full=pl.concat([train,val]); vs=val[ev.DATE][0]
P=full.to_pandas().set_index(ev.DATE); P.index=pd.to_datetime(P.index); A=list(P.columns)
V=S.vol(P)
WF_START=pd.Timestamp("2017-01-01"); VS=pd.Timestamp(vs)
def to_pl(pos): 
    d=pos.reset_index().rename(columns={"index":ev.DATE}); d[ev.DATE]=d[ev.DATE].dt.date
    return pl.from_pandas(d).with_columns(pl.col(A).fill_nan(0).fill_null(0))
def score(name, comb, smooth=1):
    pos=(comb/V); pos=pos.ewm(span=smooth).mean() if smooth>1 else pos
    pos=pos.fillna(0)
    out=[]
    for lo,hi in [(WF_START,VS),(VS,None)]:
        m=(pos.index>=lo)&((pos.index<hi) if hi is not None else True)
        k=ev.calc_key_figures(to_pl(pos[m]), full, key_figures=["sharpe","sharpe_ex_slippage","av_holding"])
        out.append(k)
    print(f"{name:30s} train17-22 SR {out[0]['sharpe']:5.2f} (ex-cost {out[0]['sharpe_ex_slippage']:5.2f}, hold {out[0]['av_holding']:5.1f}) | val23 SR {out[1]['sharpe']:5.2f}")
    return out
sig={k:f(P) for k,f in S.SIGNALS.items()}
print("== enskilda signaler ==")
tr_sr={}
for k,s in sig.items(): tr_sr[k]=score(k,s)[0]['sharpe']
good=[k for k in sig if tr_sr[k]>0]
print("\n== kombinationer ==  (positiva på train:", good, ")")
score("medel alla", sum(sig.values())/len(sig))
score("medel positiva (train)", sum(sig[k] for k in good)/len(good))
score("medel positiva, smooth 5", sum(sig[k] for k in good)/len(good), 5)

# ---- walk-forward ML ----
feats={**sig, **{k:f(P) for k,f in S.FEATURES_EXTRA.items()}}
X=pd.concat({k:v.stack() for k,v in feats.items()},axis=1)   # (date,asset) x feature
H=10; LAG=ev.POSITION_LAG
fwd=((P.shift(-(LAG+H))-P.shift(-LAG))/(V*np.sqrt(H))).clip(-3,3)   # target, bara för träning
y=fwd.stack().reindex(X.index)
known_at = pd.Series(P.index, index=P.index).shift(-(LAG+H))        # datum när target är känt
dates=P.index; refit=[d for d in dates[dates>=WF_START]][::63]
def walk(model_fn, name):
    t0=time.time(); pred=pd.Series(np.nan,index=X.index)
    di=X.index.get_level_values(0)
    for i,d in enumerate(refit):
        end=refit[i+1] if i+1<len(refit) else dates[-1]+pd.Timedelta(days=1)
        tr_dates=known_at[known_at<=d].index      # bara rader där target var känt dag d
        m=di.isin(tr_dates) & y.notna().values & X.notna().all(axis=1).values
        mdl=model_fn().fit(X[m].values,y[m].values)
        te=(di>=d)&(di<end)&X.notna().all(axis=1).values
        pred[te]=mdl.predict(X[te].values)
    comb=pred.unstack().reindex(index=P.index,columns=A)
    comb=comb/comb.abs().expanding(min_periods=50).mean()
    print(f"  ({name}: {time.time()-t0:.0f}s)")
    return comb, mdl
et=lambda: ExtraTreesRegressor(n_estimators=200,min_samples_leaf=300,max_features=0.5,n_jobs=-1,random_state=0)
comb_et, mdl=walk(et,"extratrees")
for s in [1,5,10]: score(f"ExtraTrees h={H} smooth {s}", comb_et, s)
comb_r,_=walk(lambda: Ridge(alpha=100),"ridge")
for s in [1,5]: score(f"Ridge h={H} smooth {s}", comb_r, s)
print("\nET feature importance (sista fit):")
for k,v in sorted(zip(feats,mdl.feature_importances_),key=lambda x:-x[1]): print(f"  {k:16s} {v:.3f}")

# ---- ExtraTrees som klassare (upp/ned) på 20 dagar: bäst av ML-varianterna ----
from sklearn.ensemble import ExtraTreesClassifier
class Cls:
    def __init__(s, **k): s.m = ExtraTreesClassifier(**k)
    def fit(s, X, y): s.m.fit(X, y > 0); return s
    def predict(s, X): return s.m.predict_proba(X)[:, 1] - 0.5
H = 20
y = (((P.shift(-(LAG+H)) - P.shift(-LAG)) / (V*np.sqrt(H))).clip(-3, 3)).stack().reindex(X.index)
known_at = pd.Series(P.index, index=P.index).shift(-(LAG+H))
comb_c, _ = walk(lambda: Cls(n_estimators=200, min_samples_leaf=1000, max_features=0.3, n_jobs=-1, random_state=0), "et cls")
score("ET klassare h=20 smooth 5", comb_c, 5)
pos = (comb_c/V).ewm(span=5).mean().fillna(0); pos = pos[pos.index >= WF_START]
print("  position_bias", round(ev.calc_key_figures(to_pl(pos), full, key_figures=["position_bias"])["position_bias"], 2))
