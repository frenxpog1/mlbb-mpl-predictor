"""Round 274: forfeits, walkovers and remakes audit of the series that feed events() (bt.load: status played,
main stage). Counts by layer; checks: non-played statuses, score-only series (no maps), maps shorter than 6/5 min,
duplicate or gapped game numbers, map winners vs series score, scores impossible for best_of. Report only.
"""
import collections, json
from common import HERE, events
from draft_features import rd
ML = HERE.parents[1] / 'data/multi_league'
LAY = dict(core=ML / 'mac_update_2026-12-05/liquipedia_2026-12-05', extra=ML / 'mac_update_2026-12-06/liquipedia_extra',
           more=ML / 'mac_update_2026-12-06b/liquipedia_more')
def mins(x):
    try: a, b = x.split(':'); return int(a) + int(b) / 60
    except Exception: return None
EV = {e['sid']: e for e in events()}
out = {}
for name, p in LAY.items():
    S = rd(p / 'series.csv'); M = collections.defaultdict(list)
    for m in rd(p / 'maps.csv'): M[m['series_id']].append(m)
    st = collections.Counter(s['status'] for s in S); played = [s for s in S if s['status'] == 'played']
    o = dict(series=len(S), status=dict(st))
    noemaps = [s for s in played if not M[s['series_id']]]
    short6 = [(m['series_id'], m['game_number'], m['duration']) for s in played for m in M[s['series_id']] if (mins(m['duration']) or 99) < 6]
    short5 = [x for x in short6 if mins(x[2]) < 5]
    gaps = [s['series_id'] for s in played if M[s['series_id']] and sorted(int(m['game_number']) for m in M[s['series_id']]) != list(range(1, len(M[s['series_id']]) + 1))]
    mism = []
    imposs = []
    for s in played:
        w = [m['winner'] for m in M[s['series_id']] if m['winner'] in ('1', '2')]
        try: s1, s2, bo = int(s['score1']), int(s['score2']), int(s['best_of'] or 0)
        except ValueError: imposs.append(s['series_id']); continue
        if w and (w.count('1'), w.count('2')) != (s1, s2): mism.append(s['series_id'])
        if bo and (max(s1, s2) > bo // 2 + 1 or (bo % 2 == 1 and max(s1, s2) != bo // 2 + 1 and s1 + s2 < bo)): imposs.append(s['series_id'])
    o.update(played=len(played), score_only=len(noemaps), maps_under6=len(short6), maps_under5=len(short5),
             under5_examples=short5[:8], gapped_game_numbers=len(gaps), map_vs_score_mismatch=len(mism),
             mismatch_examples=mism[:6], impossible_scores=len(imposs), impossible_examples=imposs[:8])
    if name == 'core':
        o['in_events'] = dict(short5=sum(x[0] in EV for x in short5), mismatch=sum(x in EV for x in mism),
                              impossible=sum(x in EV for x in imposs), walkover_or_noresult=sum(s['series_id'] in EV for s in S if s['status'] != 'played'),
                              score_only=sum(s['series_id'] in EV for s in noemaps))
        o['impossible_detail'] = [(s['series_id'], s['best_of'], s['score1'], s['score2'], s['stage_type']) for s in played if s['series_id'] in set(imposs)][:12]
    out[name] = o
(HERE / 'out_forfeit_audit.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
