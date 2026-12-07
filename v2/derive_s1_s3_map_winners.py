"""Derive S1-S3 map winners that are forced by the declared series score.
Usage: python3 v2/derive_s1_s3_map_winners.py . v2/data/curated/s1_s3_score_derived_map_winners.csv
Reads legacy matches.csv/games.csv; writes a NEW csv. Never edits inputs."""
import itertools, sys, pandas as pd
root, out = sys.argv[1], sys.argv[2]
m = pd.read_csv(f"{root}/csv_data/matches.csv"); g = pd.read_csv(f"{root}/csv_data/games.csv")
m = m[m.season <= 3]
rows = []
for _, r in m.iterrows():
    a, b, sa, sb = r.team_a_name, r.team_b_name, int(r.series_score_a), int(r.series_score_b)
    n = sa + sb
    known = {int(x.game_number): x.map_winner for x in g[g.match_id == r.match_id].itertuples()}
    missing = [k for k in range(1, n + 1) if k not in known]
    if not missing: continue
    target = max(sa, sb); stops = sa != sb  # 1-1 (BO2) has no early stop
    valid = []
    for seq in itertools.product([a, b], repeat=n):
        if seq.count(a) != sa: continue
        if stops:  # nobody may reach the target before the last map
            pre = seq[:-1]
            if pre.count(a) >= target or pre.count(b) >= target: continue
        if any(seq[k-1] != w for k, w in known.items()): continue
        valid.append(seq)
    for k in missing:
        winners = {s[k-1] for s in valid}
        if len(valid) == 0:
            status, w, basis = "inconsistent_with_existing_maps", "", "no sequence fits score + existing maps"
        elif len(winners) == 1:
            w = winners.pop(); status = "forced_by_series_score"
            loser = min(sa, sb)
            basis = ("sweep: every map won by series winner" if loser == 0 else
                     "deciding map is always won by series winner" if k == n and stops else
                     "only sequence consistent with score and existing maps")
        else:
            w, status, basis = "", "order_unknown", f"{len(valid)} sequences fit"
        rows.append(dict(match_id=r.match_id, season=r.season, stage=r.stage, legacy_date=str(r.match_timestamp)[:10],
                         team_a=a, team_b=b, series_score=f"{sa}-{sb}", game_number=k, inferred_map_winner=w,
                         status=status, basis=basis, evidence_grade="derived_from_legacy_series_score_not_observed",
                         sides_duration_draft="unknown", training_admitted=False))
df = pd.DataFrame(rows); df.to_csv(out, index=False)
print(df.groupby(["season", "status"]).size()); print("total", len(df))
