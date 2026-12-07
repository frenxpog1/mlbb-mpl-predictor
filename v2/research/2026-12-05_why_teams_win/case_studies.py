"""Case studies Frenx raised: Kelra and Kairi. Team strength (hindsight BT, centred per tournament) and rank for
every domestic team they were rostered on, plus map record. Liquipedia redirects already merge IGN changes."""
import collections, json
from common import HERE, events
from portability import strengths


def main():
    ev = events(); S, start, league, roster = strengths(ev)
    rec = collections.defaultdict(lambda: [0, 0])
    for e in ev:
        if e['kind'] == 'domestic':
            for w in e['maps']:
                for i in (0, 1):
                    rec[e['teams'][i]][0] += (w == i + 1); rec[e['teams'][i]][1] += 1
    out = {}
    for who in ('page:Kelra', 'page:Kairi'):
        rows = []
        for x in sorted(S, key=lambda x: start[x.split('|')[0]]):
            if who in roster[x]:
                t = x.split('|')[0]
                peers = sorted((v for y, v in S.items() if y.split('|')[0] == t), reverse=True)
                rows.append(dict(tournament=t, team=x.split('|')[1], strength=round(S[x], 2),
                                 rank=f"{peers.index(S[x]) + 1}/{len(peers)}", maps=f"{rec[x][0]}-{rec[x][1] - rec[x][0]}"))
        out[who] = rows
    (HERE / 'out_case_studies.json').write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k)
        for r in v: print('  ', r)


if __name__ == '__main__':
    main()
