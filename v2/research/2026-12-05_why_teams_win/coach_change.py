"""Round 5b: when a team keeps its core (>=3 of the same players) into the next season, does changing the head coach
change its strength? Compare next-season strength minus previous strength for 'same coach' vs 'new coach'."""
import collections, json, random
import numpy as np
from common import HERE, events
from portability import strengths
from coaches import staff_map


def main():
    ev = events(); S, start, league, roster = strengths(ev); st = staff_map()
    order = sorted(S, key=lambda x: start[x.split('|')[0]]); last = {}; rows = []
    def head(x):
        t, c = x.split('|', 1); s = st.get((t, c), [])
        h = [p for p, k in s if k == 'head'] or [p for p, k in s if k == 'assistant']
        return h[0] if h else None
    for x in order:
        ps = [p for p in roster[x] if p]
        prev = collections.Counter(last[p] for p in ps if p in last)
        if prev:
            y, n = prev.most_common(1)[0]
            if n >= 3 and league[y.split('|')[0]] == league[x.split('|')[0]] and head(x) and head(y) and start[x.split('|')[0]][:4] >= '2019':
                rows.append(dict(delta=S[x] - S[y], prev=S[y], changed=head(x) != head(y), league=league[x.split('|')[0]]))
        for p in ps: last[p] = x
    out = {}
    # regression delta ~ prev (mean reversion) + changed
    X = np.array([[r['prev'], float(r['changed']), 1.] for r in rows]); Y = np.array([r['delta'] for r in rows])
    b = np.linalg.lstsq(X, Y, rcond=None)[0]; rng = random.Random(9); bs = []
    for _ in range(2000):
        idx = [rng.randrange(len(rows)) for _ in rows]; bs.append(np.linalg.lstsq(X[idx], Y[idx], rcond=None)[0][1])
    bs.sort()
    ch = [r for r in rows if r['changed']]; same = [r for r in rows if not r['changed']]
    out = dict(teams_keeping_core=len(rows), new_coach=len(ch), same_coach=len(same),
               mean_change_new_coach=round(float(np.mean([r['delta'] for r in ch])), 3),
               mean_change_same_coach=round(float(np.mean([r['delta'] for r in same])), 3),
               new_coach_effect_after_mean_reversion=round(float(b[1]), 3), ci95=[round(bs[49], 3), round(bs[1949], 3)],
               prev_strength_of_teams_that_changed=round(float(np.mean([r['prev'] for r in ch])), 3),
               prev_strength_of_teams_that_kept=round(float(np.mean([r['prev'] for r in same])), 3))
    (HERE / 'out_coach_change.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
