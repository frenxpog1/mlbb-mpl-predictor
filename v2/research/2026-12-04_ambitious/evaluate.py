import pandas as pd, numpy as np, json, re, warnings
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPClassifier
warnings.filterwarnings('ignore')
S=pd.read_csv('data/series_scores.csv'); M=pd.read_csv('data/map_scores.csv')
scols=[c for c in S.columns if c.startswith('S:')]; fcols=[c for c in S.columns if c.startswith('F:') and c!='F:week']
def ll(y,p): p=np.clip(p,1e-6,1-1e-6); return -(y*np.log(p)+(1-y)*np.log(1-p))
def fit_predict(train,test,cols,C=0.2,kind='lr'):
    X=train[cols].values; y=train.y.values
    Xm=np.vstack([X,-X]); ym=np.concatenate([y,1-y])
    sc=StandardScaler(with_mean=False).fit(Xm)
    if kind=='lr': m=LogisticRegression(C=C,fit_intercept=False,max_iter=2000).fit(sc.transform(Xm),ym)
    else: m=MLPClassifier((8,),alpha=1.0,max_iter=3000,random_state=0).fit(sc.transform(Xm),ym)
    Xt=sc.transform(test[cols].values)
    p=m.predict_proba(Xt)[:,1]; pm=m.predict_proba(-Xt)[:,1]
    return (p+1-pm)/2
def calibrated(col,first_train=7,seasons=range(9,19),extra=(),kind='lr',C=0.2):
    out=pd.Series(np.nan,index=S.index)
    for s in seasons:
        tr=S[(S.season>=first_train)&(S.season<s)]; te=S[S.season==s]
        out[te.index]=fit_predict(tr,te,[col]+list(extra),C,kind)
    return out
# ---- calibrate every config
P={c:calibrated(c) for c in scols}
L={c:ll(S.y,P[c]) for c in scols}
fam=lambda c: ('elo_series' if 'elo_series' in c else 'elo_map_mov' if ('elo_map' in c and not c.endswith('_m0')) else 'elo_map' if 'elo_map' in c
     else 'kalman_roster' if 'roster' in c else 'kalman' if 'kalman' in c else 'bladechest' if 'bladechest' in c else 'bt_decay')
fams=sorted(set(map(fam,scols)))
def tuned(family,s):
    cands=[c for c in scols if fam(c)==family]
    if len(cands)==1: return cands[0]
    hist=S.season.between(9,s-1)
    return min(cands,key=lambda c: L[c][hist].mean())
pred={};chosen={}
for f in fams:
    p=pd.Series(np.nan,index=S.index)
    for s in range(12,19):
        c=tuned(f,s); chosen[(f,s)]=c; p[S.season==s]=P[c][S.season==s]
    pred[f]=p
# ---- feature models on top of tuned kalman (pre-chosen base, decided before looking: research rank A1)
groups={'style_matchup':['F:hero_matchup','F:style_resid'],
        'how_they_win':['F:late_diff','F:tempo_diff','F:late_x_tempo','F:resilience_diff','F:game1_diff'],
        'meta_draft':['F:meta_align_diff','F:hero_strength_diff','F:pool_depth_diff'],
        'roster_events':['F:roster_cont_diff','F:roster_cont_early'],
        'all_features':fcols}
for g,cols in groups.items():
    p=pd.Series(np.nan,index=S.index)
    for s in range(12,19):
        c=chosen[('kalman',s)]; tr=S[(S.season>=8)&(S.season<s)]; te=S[S.season==s]
        p[te.index]=fit_predict(tr,te,[c]+cols)
    pred['kalman+'+g]=p
# MLP on everything (small, strongly regularised)
p=pd.Series(np.nan,index=S.index)
for s in range(12,19):
    c=chosen[('kalman',s)]; tr=S[(S.season>=8)&(S.season<s)]; te=S[S.season==s]
    p[te.index]=fit_predict(tr,te,[c]+fcols,kind='mlp')
pred['mlp_all']=p
# ensemble: mean logit of tuned rating families
lg=lambda p: np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
pred['ensemble_ratings']=1/(1+np.exp(-np.mean([lg(pred[f]) for f in ['elo_map','kalman','bt_decay','bladechest']],axis=0)))
pred=pd.DataFrame(pred); pred['y']=S.y; pred['season']=S.season; pred['key']=S.key
pred.to_csv('out_predictions.csv',index=False)
# ---- metrics
def boot(delta,seasons,reps=10000,seed=1):
    rng=np.random.default_rng(seed); n=len(delta)
    iid=np.array([delta[rng.integers(0,n,n)].mean() for _ in range(reps)])
    us=np.unique(seasons); blocks=[delta[seasons==u] for u in us]
    blk=np.array([np.concatenate([blocks[i] for i in rng.integers(0,len(us),len(us))]).mean() for _ in range(reps)])
    return iid,blk
rows=[]
base='elo_series'
for w,mask in [('S12-17',S.season.between(12,17)),('S18',S.season==18)]:
    y=S.y[mask].values
    for c in [c for c in pred.columns if c not in('y','season','key')]:
        p=pred[c][mask].values; d=ll(y,p)-ll(y,pred[base][mask].values)
        iid,blk=boot(d,S.season[mask].values)
        rows.append(dict(window=w,model=c,n=len(y),accuracy=((p>0.5)==y).mean(),log_loss=ll(y,p).mean(),brier=((p-y)**2).mean(),
            d_logloss_vs_baseline=d.mean(),ci95_iid=[round(x,4) for x in np.quantile(iid,[.025,.975])],
            ci95_season_block=[round(x,4) for x in np.quantile(blk,[.025,.975])],p_one_sided=float((iid>=0).mean()),
            acc_se=np.sqrt(((p>0.5)==y).mean()*(1-((p>0.5)==y).mean())/len(y))))
R=pd.DataFrame(rows)
# Holm on S12-17 across all non-baseline candidates
dev=R[(R.window=='S12-17')&(R.model!=base)].sort_values('p_one_sided'); m=len(dev)
adj=[];run=0
for i,pv in enumerate(dev.p_one_sided): run=max(run,min(1,(m-i)*pv)); adj.append(run)
R.loc[dev.index,'p_holm']=adj
pd.set_option('display.width',250); pd.set_option('display.max_columns',20)
print(R.drop(columns=['acc_se']).round(4).to_string())
R.to_csv('out_metrics.csv',index=False)
json.dump({f"{k[0]}|S{k[1]}":v for k,v in chosen.items()},open('out_chosen_configs.json','w'),indent=1)
# map-level pre-match accuracy (maps predicted with pre-series ratings), tuned configs
mrows=[]
for f in fams:
    acc=[];lls=[]
    for s in range(12,18):
        c=chosen[(f,s)].replace('S:','P:'); mm=M[M.season==s]; acc+=list(((mm[c]>0.5)==mm.y)); lls+=list(ll(mm.y,mm[c]))
    mrows.append(dict(model=f,maps=len(acc),map_accuracy_S12_17=np.mean(acc),map_logloss_raw=np.mean(lls)))
print(pd.DataFrame(mrows).round(4).to_string()); pd.DataFrame(mrows).to_csv('out_map_metrics.csv',index=False)
