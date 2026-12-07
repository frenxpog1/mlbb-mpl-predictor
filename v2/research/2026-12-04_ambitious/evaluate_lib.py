"""Shared helpers (same definitions as evaluate.py) for follow-up tests."""
import pandas as pd, numpy as np, json
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
S=pd.read_csv('data/series_scores.csv')
def ll(y,p): p=np.clip(p,1e-6,1-1e-6); return -(y*np.log(p)+(1-y)*np.log(1-p))
def fit_predict(train,test,cols,C=0.2):
    X=train[cols].values; y=train.y.values
    Xm=np.vstack([X,-X]); ym=np.concatenate([y,1-y]); sc=StandardScaler(with_mean=False).fit(Xm)
    m=LogisticRegression(C=C,fit_intercept=False,max_iter=2000).fit(sc.transform(Xm),ym)
    Xt=sc.transform(test[cols].values); return (m.predict_proba(Xt)[:,1]+1-m.predict_proba(-Xt)[:,1])/2
def boot(delta,seasons,reps=4000,seed=1):
    rng=np.random.default_rng(seed); n=len(delta)
    iid=np.array([delta[rng.integers(0,n,n)].mean() for _ in range(reps)])
    return iid,None
_c=json.load(open('out_chosen_configs.json')); chosen_kalman={s:_c[f'kalman|S{s}'] for s in range(12,19)}
