"""Score Frenx's pre-match picks against the model (2026-12-05). Usage: python -I score_picks.py frenx_picks.csv"""
import collections, csv, math, sys
from datetime import datetime


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def main(path):
    rows = list(csv.DictReader(open(path, newline='', encoding='utf-8')))
    done, late, open_ = [], 0, 0
    for r in rows:
        if not r['winner']:
            open_ += 1; continue
        if ts(r['logged_at_utc']) >= ts(r['match_start_utc']):
            late += 1; continue
        c = float(r['frenx_confidence']) / 100
        pf = c if r['frenx_pick'] == r['team_a'] else 1 - c          # Frenx's chance for team_a
        pm = float(r['model_prob_a']) if r['model_prob_a'] else None
        done.append(dict(y=int(r['winner'] == r['team_a']), pf=pf, pm=pm, tags=[t for t in r['reason_tags'].split('|') if t]))
    print(f'scored {len(done)} | still open {open_} | dropped (logged after start) {late}')
    if not done:
        return
    def stats(key):
        xs = [d for d in done if d[key] is not None]
        acc = sum((d[key] > .5) == d['y'] for d in xs if d[key] != .5) / max(1, sum(d[key] != .5 for d in xs))
        br = sum((d[key] - d['y']) ** 2 for d in xs) / len(xs)
        ll = -sum(math.log(max(1e-6, d[key] if d['y'] else 1 - d[key])) for d in xs) / len(xs)
        return len(xs), acc, br, ll
    for name, k in (('Frenx', 'pf'), ('Model', 'pm')):
        n, a, b, l = stats(k)
        if n: print(f'{name:6s} n={n:4d} accuracy {a:.1%} (+-{1.96 * math.sqrt(a * (1 - a) / n):.1%})  Brier {b:.3f}  log loss {l:.3f}')
    both = [d for d in done if d['pm'] is not None]
    dis = [d for d in both if (d['pf'] > .5) != (d['pm'] > .5)]
    f_right = sum((d['pf'] > .5) == d['y'] for d in dis); m_right = len(dis) - f_right
    if dis:
        # exact two-sided McNemar (binomial on disagreements)
        n = len(dis); k = min(f_right, m_right)
        p = min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
        print(f'disagreements {n}: Frenx right {f_right}, model right {m_right}, McNemar p={p:.3f}')
        tag = collections.defaultdict(lambda: [0, 0])
        for d in dis:
            for t in d['tags'] or ['(none)']:
                tag[t][0] += (d['pf'] > .5) == d['y']; tag[t][1] += 1
        for t, (w, n) in sorted(tag.items(), key=lambda x: -x[1][1]):
            print(f'   on disagreements tagged {t:10s}: Frenx right {w}/{n}')
    bins = collections.defaultdict(lambda: [0, 0, 0.])
    for d in done:
        c = max(d['pf'], 1 - d['pf']); b = min(9, int(c * 10))
        bins[b][0] += (d['pf'] > .5) == d['y'] if d['pf'] != .5 else .5; bins[b][1] += 1; bins[b][2] += c
    print('calibration (stated confidence -> actual hit rate):')
    for b in sorted(bins):
        w, n, c = bins[b]; print(f'   said ~{c / n:.0%}: right {w / n:.0%} of {n}')
    n_need = math.ceil(0.25 * (1.96 / 0.05) ** 2)
    print(f'about {n_need} scored matches pin accuracy to +-5 points; you have {len(done)}.')


if __name__ == '__main__':
    main(sys.argv[1])
