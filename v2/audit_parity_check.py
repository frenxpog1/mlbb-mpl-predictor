"""One-off parity check after the linkage fix. Fits fixed models in memory; writes one JSON; no selection outputs touched."""
import sys, json
sys.path.insert(0, sys.argv[1])
import numpy as np, pandas as pd
import merged_training as M, merged_training_round2 as R
V = M.V; out = {}
obs = pd.read_csv(M.CUR / 'player_hero_observations.csv', keep_default_na=False)
linked = M.linked_observations(M.populations()['frozen_s7_s18'], obs)
out['hero_obs_rows'] = len(obs); out['hero_obs_linked_to_frozen_fixtures'] = len(linked)
pops = M.populations()
saved1 = pd.read_csv(V / 'outputs/merged_training/predictions.csv')
saved_set = pd.read_csv(V / 'outputs/merged_training/merged_training_set.csv')
for pop in ['frozen_s7_s18', 'merged_s6_s18']:
    fr = M.build(pops[pop], obs)
    z = []
    for season in range(12, 19):
        tr, te = fr[fr.season < season], fr[fr.season == season]
        te = te[te.match_id.isin(saved1.match_id)]
        r = te[['match_id']].copy()
        for name, feats in M.GROUPS.items(): r[name] = M.fit_predict(tr, te, feats)
        z.append(r)
    z = pd.concat(z).set_index('match_id')
    s = saved1[saved1.population == pop].set_index('match_id').loc[z.index]
    out[f'round1_{pop}_max_abs_pred_diff'] = {k: float(np.abs(z[k] - s[k]).max()) for k in M.GROUPS}
# feature parity on the frozen population against the old saved S5-S18 set (S6+ rows share history only if S5 unchanged, so compare frozen build vs round2 features.csv)
fr = M.build(pops['frozen_s7_s18'], obs).merge(R.round2_features(pops['frozen_s7_s18']), on='match_id')
f2 = pd.read_csv(V / 'outputs/merged_training/round2/features.csv').set_index('match_id').loc[fr.match_id]
cols = [c for c in f2.columns if c in fr.columns and fr[c].dtype.kind in 'fi' and c not in ('season',)]
out['round2_frozen_feature_max_abs_diff'] = float(np.nanmax(np.abs(fr.set_index('match_id')[cols].to_numpy(float) - f2[cols].to_numpy(float))))
saved2 = pd.read_csv(V / 'outputs/merged_training/round2/predictions.csv').set_index('match_id')
z = []
for season in range(12, 19):
    tr, te = fr[fr.season < season], fr[fr.season == season]
    r = te[['match_id']].copy()
    for name, feats in R.GROUPS.items(): r[name] = M.fit_predict(tr, te, feats)
    for name, feats in R.BOOST.items(): r[name] = R.boost_predict(tr, te, feats)
    z.append(r)
z = pd.concat(z).set_index('match_id')
out['round2_max_abs_pred_diff'] = {k: float(np.abs(z[k] - saved2.loc[z.index, k]).max()) for k in list(R.GROUPS) + list(R.BOOST)}
print(json.dumps(out, indent=1))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
