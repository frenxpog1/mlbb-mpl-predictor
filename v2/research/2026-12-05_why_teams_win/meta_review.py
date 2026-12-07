"""Round 122 meta-review: classify README findings 1-169 by information source and outcome.
Hand classification (one judgement per finding, written down here so it can be audited).
Sources: R results remix (ratings, schedules of results, box-score totals of results), P roster & people,
S schedule & context, D draft & heroes, L in-game / live (score, box scores, map length), X external text,
biometrics, outside rankings. Outcomes: A adopted, C candidate (pre-registered/weak), N null, W worse,
F descriptive fact, T tool/data/audit (not a test)."""
import json, collections
CODE = """
1FR 2FR 3FR 4FR 5FR 6FR 7WP 8FP 9FP 10NP 11NP 12FP 13AR 14AR 15NS 16FL 17NS 18NS 19NS 20NP 21NP 22NP 23FD 24WR
25NR 26NR 27WR 28NR 29NP 30NL 31NP 32CP 33NL 34FS 35NS 36NS 37NL 38FL 39CS 40NL 41AD 42AD 43AD 44WD 45AD 46ND
47ND 48ND 49ND 50FD 51WD 52ND 53ND 54FD 55NP 56NP 57TL 58FL 59ND 60WD 61NR 62FR 63FR 64FR 65WR 66TP 67ND 68NR
69TR 70NP 71NS 72NP 73WR 74NP 75ND 76ND 77NR 78ND 79NP 80NS 81NR 82NR 83NP 84TP 85NR 86NS 87NX 88WR 89NR 90NX
91WD 92AD 93ND 94FD 95NX 96FD 97FR 98FR 99FD 100TD 101TD 102ND 103FX 104FL 105TS 106AR 107CR 108NR 109NR 110NR
111NR 112FR 113NS 114NS 115NR 116NP 117NS 118TR 119TR 120AD 121ND 122NR 123NS 124NR 125TR 126WR 127TS 128ND
129TD 130FD 131NR 132CR 133CR 134TR 135CP 136NP 137NP 138FP 139NP 140FS 141AP 142TR 143NP 144NR 145NP 146NS
147NR 148CP 149CL 150AL 151NR 152ND 153TR 154CP 155NX 156NP 157CS 158FR 159FR 160ND 161NR 162CP 163ND 164CP
165NR 166NP 167ND 168CP 169NS"""
# log-loss gains of adopted/candidate items (negative = better), from README
EFFECT = {13: ('EB-Kalman+Elo ensemble, rolling pre-match', -0.0020), 41: ('hero form, live map', -0.0053),
          43: ('form+counters, live map', -0.0055), 45: ('draft in live series', -0.0029),
          92: ('extra-event draft data', -0.0013), 120: ('draft shrink 40/10', -0.0011),
          150: ('previous-map stomp, live map', -0.0020), 141: ('intl name-link data fix', None),
          106: ('title-sim rating noise sd150', None), 107: ('intl series noise sd75', -0.0046),
          132: ('in-event K', -0.0078), 135: ('transfer prior (first 5 series)', -0.0025),
          148: ('newcomer discount', -0.0003), 149: ('stomp (first test)', -0.0013), 154: ('champion share', -0.0021),
          157: ('team1 intercept', -0.0013), 162: ('familiarity', -0.0015), 164: ('experienced-core index', -0.0030),
          168: ('index given org', -0.0028), 32: ('gold-margin prior', None), 39: ('team1 bias', None)}
NAMES = dict(R='results remix', P='roster & people', S='schedule & context', D='draft & heroes',
             L='in-game / live', X='external text, rankings, biometrics')
rows = [(int(t[:-2]), t[-2], t[-1]) for t in CODE.split()]
assert [r[0] for r in rows] == list(range(1, 170)), 'every finding classified once'
tab = collections.defaultdict(collections.Counter)
for n, o, s in rows: tab[s][o] += 1
out = {'per_source': {}, 'effects': {str(k): v for k, v in EFFECT.items()}}
print('source                               tests  adopted cand  null worse  hit%  (facts/tools)')
for s in 'RPSDLX':
    c = tab[s]; tests = c['A'] + c['C'] + c['N'] + c['W']
    hit = 100 * c['A'] / tests if tests else 0
    out['per_source'][NAMES[s]] = dict(c, tests=tests, adopted_rate=round(hit, 1))
    print(f"{NAMES[s]:36s} {tests:5d} {c['A']:7d} {c['C']:5d} {c['N']:5d} {c['W']:5d} {hit:5.1f}  ({c['F']}/{c['T']})")
tot = collections.Counter(o for _, o, _ in rows)
print('all', dict(tot))
json.dump(out, open('out_meta_review.json', 'w'), indent=1)
