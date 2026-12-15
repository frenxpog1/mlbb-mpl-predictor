"""Build the data behind site/bracket.html (season-by-season bracket + forecast review page).

Read-only inputs:
  research/2026-12-05_why_teams_win/out_rolling_predictions.csv  rolling-origin, out-of-sample pre-match forecasts
      (settings for year Y tuned on Y-2..Y-1 only, walk-forward by day). 2019-2026 = DEVELOPMENT data.
  mlbbpred.load_series() / mlbbpred.load()                        series, stages, dates, rosters (main stages)

Writes site/data/brackets/index.json and one JSON per tournament. The "why" context (record, form, head-to-head,
roster carry-over) uses only series played on EARLIER days than the forecast, so nothing here peeks at the result.
Those context numbers describe the situation; the forecast itself is the mean logit of the Elo and EB-Kalman parts.

Usage (from v2/): python3 tools/build_bracket_page.py [out_dir]   (default ../site/data/brackets)
"""
import collections, csv, datetime as dt, json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mlbbpred as mp  # noqa: E402

PRED = mp.RD / 'out_rolling_predictions.csv'
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else mp.V.parent / 'site' / 'data' / 'brackets'
MNL = dt.timezone(dt.timedelta(hours=8))
LEAGUE_NAME = {'MPL PH': 'Philippines', 'MPL ID': 'Indonesia', 'MPL MY': 'Malaysia', 'MPL SG': 'Singapore'}


def ll(p, y):
    p = min(max(p, 1e-9), 1 - 1e-9); return -math.log(p if y else 1 - p)


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def when(row):
    d = row['date']
    if not d: return None, None
    if row.get('date_precision') == 'minute_utc' and 'T' in d:
        t = dt.datetime.fromisoformat(d.replace('Z', '+00:00')).astimezone(MNL)
        return t.strftime('%Y-%m-%d'), t.strftime('%H:%M')
    return d[:10], None


def main():
    preds = {r['sid']: r for r in csv.DictReader(open(PRED))}
    rows = mp.load_series(); B = {s['series_id']: s for s in rows}
    ev = mp.load(); E = {e['sid']: e for e in ev}
    tours = sorted({r['tournament'] for r in preds.values()})

    # display names: most common key per (tournament, card); prefer mixed case
    names = collections.defaultdict(collections.Counter)
    for s in rows:
        for c, k in zip(s['cards'], (s['team1_key'], s['team2_key'])):
            names[(s['tournament'], (c or k).casefold())][k] += 1
    def disp(team_id):
        t, c = team_id.split('|', 1); cnt = names.get((t, c))
        if not cnt: return c.title()
        best = max(cnt.items(), key=lambda kv: (kv[1], kv[0] != kv[0].lower()))[0]
        if best == best.lower():  # old seasons list lowercase short tags: 'evos ph' -> 'EVOS PH', 'arkangel' -> 'Arkangel'
            best = ' '.join(w.upper() if len(w) <= 4 else w.title() for w in best.split())
        return best

    # league tournament order (for roster carry-over from the previous season)
    first_day = {}
    for e in ev: first_day.setdefault(e['tournament'], e['day'])
    league_tours = collections.defaultdict(list)
    for t, d in sorted(first_day.items(), key=lambda kv: kv[1]):
        lg = next((e['league'] for e in ev if e['tournament'] == t), None)
        league_tours[lg].append(t)
    prev_tour = {}
    for lg, ts in league_tours.items():
        for a, b in zip(ts, ts[1:]): prev_tour[b] = a
    roster = collections.defaultdict(lambda: collections.defaultdict(set))  # tournament -> team -> players
    for e in ev:
        for i in (0, 1): roster[e['tournament']][e['teams'][i]].update(e['players'][i])

    # walk-forward context: only earlier days are visible
    hist = collections.defaultdict(list)    # team -> [(day, won, opp)]
    ctx = {}
    by_day = collections.defaultdict(list)
    for e in ev: by_day[e['day']].append(e)
    for day in sorted(by_day):
        for e in by_day[day]:
            if e['sid'] not in preds: continue
            c = []
            for i in (0, 1):
                tm, op = e['teams'][i], e['teams'][1 - i]
                h = hist[tm]; w = sum(x[1] for x in h)
                last5 = ''.join('W' if x[1] else 'L' for x in h[-5:])
                h2h = [x[1] for x in h if x[2] == op]
                carry, carry_from = 0, None
                pt = prev_tour.get(e['tournament'])
                if pt:
                    mine = set(e['players'][i])
                    best = max(roster[pt].items(), key=lambda kv: len(kv[1] & mine), default=(None, set()))
                    if best[0]: carry, carry_from = len(best[1] & mine), disp(best[0])
                c.append(dict(w=w, l=len(h) - w, f=last5, hw=sum(h2h), hl=len(h2h) - sum(h2h),
                              rc=carry, rf=carry_from, n=len(e['players'][i])))
            ctx[e['sid']] = c
        for e in by_day[day]:
            if e['s1'] == e['s2']: continue
            y = e['s1'] > e['s2']
            hist[e['teams'][0]].append((day, y, e['teams'][1])); hist[e['teams'][1]].append((day, not y, e['teams'][0]))

    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for t in tours:
        series = sorted([s for s in rows if s['tournament'] == t and s['stage_type'] == 'main'],
                        key=lambda s: (E[s['series_id']]['day'] if s['series_id'] in E else s['date'], E.get(s['series_id'], {}).get('order', 0)))
        matches = []
        for s in series:
            sid = s['series_id']; p = preds.get(sid); e = E.get(sid)
            d, hm = when(s)
            m = dict(id=sid, stage=s['stage'], block=s['container'], slot=s['slot'], date=d, time=hm,
                     t1=disp(f"{t}|{(s['cards'][0] or s['team1_key']).casefold()}"),
                     t2=disp(f"{t}|{(s['cards'][1] or s['team2_key']).casefold()}"),
                     s1=int(s['score1'] or 0), s2=int(s['score2'] or 0), bo=(e or {}).get('bo') or int(s['best_of'] or 0))
            if p:
                m.update(p=round(float(p['ensemble']), 4), pe=round(float(p['elo']), 4), pk=round(float(p['eb_kalman']), 4),
                         ph=p['phase'], c=ctx.get(sid))
            matches.append(m)
        P = [m for m in matches if 'p' in m]
        y = lambda m: m['s1'] > m['s2']
        summ = lambda key: dict(acc=round(sum((m[key] > .5) == y(m) for m in P) / len(P), 4),
                                ll=round(sum(ll(m[key], y(m)) for m in P) / len(P), 4))
        conf = [m for m in P if max(m['p'], 1 - m['p']) >= .7]
        po = [m for m in matches if m['stage'] == 'Playoffs']
        champ = None
        if po:
            gf = po[-1]; champ = gf['t1'] if gf['s1'] > gf['s2'] else gf['t2'] if gf['s2'] > gf['s1'] else None
        info = dict(id=slug(t), tournament=t, league=next(iter({r['league'] for r in preds.values() if r['tournament'] == t})),
                    season=t.rsplit(' ', 1)[-1], year=preds[P[0]['id']]['year'],
                    start=min(m['date'] for m in matches if m['date']), end=max(m['date'] for m in matches if m['date']),
                    n=len(P), n_all=len(matches), model=summ('p'), elo=summ('pe'),
                    conf_n=len(conf), conf_acc=round(sum((m['p'] > .5) == y(m) for m in conf) / len(conf), 4) if conf else None,
                    champion=champ, teams=len({m['t1'] for m in matches} | {m['t2'] for m in matches}))
        info['name'] = t.replace('MPL/', 'MPL ').replace('/Season ', ' Season ').replace('MYSG', 'MY/SG')
        index.append(info)
        (OUT / f"{info['id']}.json").write_text(json.dumps(dict(info=info, matches=matches), separators=(',', ':')))
    index.sort(key=lambda i: (i['start']), reverse=True)
    allp = [r for r in preds.values()]
    meta = dict(generated=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d'), source=str(PRED.relative_to(mp.V.parent)),
                n=len(allp), acc=round(sum((float(r['ensemble']) > .5) == (r['y'] == '1') for r in allp) / len(allp), 4),
                ll=round(sum(ll(float(r['ensemble']), r['y'] == '1') for r in allp) / len(allp), 4),
                note='Rolling-origin out-of-sample forecasts. 2019-2026 is development data (reused during research).')
    (OUT / 'index.json').write_text(json.dumps(dict(meta=meta, tournaments=index), separators=(',', ':')))
    print(json.dumps(meta), len(index), 'tournaments ->', OUT)


if __name__ == '__main__':
    main()
