"""Third layer: every other Liquipedia MLBB tournament (other national leagues, regional cups, women's leagues,
qualifiers ...) -> data/multi_league/liquipedia_more/ (2026-12-06).

Same series/maps/rosters/checks/coverage schema as the core and extra layers, kept separate so nothing built on
them changes. Two parts:
  select_titles(roots.json, all_titles.json, done) -> titles to queue: tournament root pages listed in the tier
    categories (TIER_CATEGORIES) plus their subpages ("<root>/..."), minus pages the core/extra layers already
    cover, minus Statistics pages; newest year first.
  main(cache, roots.json) -> parse every fetched page in that set that has Match2 matches.
kind = 'other'; league = first title segment of the tournament root;
tier = the category the root came from. Nothing is admitted to training.

Usage:  python -I liquipedia_more_import.py select roots.json all_titles.json /path/to/cache > more_titles.txt
        python -I liquipedia_more_import.py parse /path/to/cache roots.json
"""
import json
import re
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
sys.path.insert(0, str(V))
import liquipedia_import as li  # noqa: E402
import liquipedia_extra_import as le  # noqa: E402
import liquipedia_wikitext as lw  # noqa: E402

OUT = V / 'data/multi_league/liquipedia_more'
TIER_CATEGORIES = ['Tournaments', 'S-Tier Tournaments', 'A-Tier Tournaments', 'B-Tier Tournaments',
                   'C-Tier Tournaments', 'D-Tier Tournaments', 'Qualifier Tournaments', 'Monthly Tournaments',
                   'Weekly Tournaments', 'Misc Tournaments', 'Showmatch Tournaments', 'Female Tournaments']
COVERED_PREFIXES = ('Player Transfers/',)


def year_of(title):
    ys = re.findall(r'\b(20[12]\d)\b', title)
    return int(ys[0]) if ys else 0


def is_stats(title):
    return any(s.lower().startswith('statistics') for s in title.split('/')[1:])


def covered(title):
    return (li.classify(title) is not None or le.classify_extra(title) is not None or is_stats(title)
            or title.startswith(COVERED_PREFIXES))


def root_of(title, roots):
    p = title.split('/')
    for k in range(len(p), 0, -1):
        r = '/'.join(p[:k])
        if r in roots:
            return r
    return None


def select_titles(roots, all_titles, done):
    want = [t for t in set(roots) | {t for t in all_titles if root_of(t, roots)} if not covered(t) and t not in done]
    return sorted(want, key=lambda t: (-year_of(t), t))


def classify_more(title, roots):
    if covered(title):
        return None
    r = root_of(title, roots)
    if r is None:
        return None
    stage = title[len(r) + 1:] if title != r else ''
    tiers = [c for c in roots[r] if c != 'Tournaments']
    st = 'qualifier' if 'qualifier' in title.lower() or 'Qualifier Tournaments' in tiers else (
        'main' if not stage or stage.lower() in le.STAGE_WORDS else 'other_stage')
    return dict(tournament=r, league=r.split('/')[0], kind='other', season=year_of(r) or '', stage=stage,
                stage_type=st, tier='|'.join(tiers))


class MoreRun(li.Run):
    def __init__(self, pages, roots):
        super().__init__(pages); self.roots = roots; self.tier = {}

    def run(self):
        for title, d in sorted(self.pages.items()):
            meta = classify_more(title, self.roots)
            if meta is None:
                continue
            text = d.get('wikitext') or ''
            matches, stray = lw.page_matches(text)
            if not matches:
                continue
            self.tier[meta['tournament']] = meta.pop('tier')
            self.read_rosters(title, d, meta)
            self.check('every_match_in_a_container', title, stray == 0, f'{stray} stray', keep_pass=False)
            for kind, cid, ctitle, slot, m in matches:
                self.add(title, d, meta, kind, cid, ctitle, slot, m)
        self.duplicates()
        for s in self.series:
            s['tier'] = self.tier.get(s['tournament'], '')


def main(cache, roots_path):
    roots = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    r = MoreRun(li.load_pages(cache), roots)
    r.run()
    cov = li.coverage(r.series, r.maps)
    for name, rows in [('series', r.series), ('maps', r.maps), ('rosters', r.rosters), ('checks', r.checks),
                       ('coverage', cov)]:
        li.write_csv(OUT / f'{name}.csv', rows)
    with_draft = {m['series_id'] for m in r.maps if m['team1_picks'].replace('|', '')}
    by_year = {}
    for s in r.series:
        if s['status'] == 'played':
            y = (s['date'] or '')[:4] or 'undated'
            by_year[y] = by_year.get(y, 0) + 1
    summary = dict(created='2026-12-06', source="Liquipedia api.php (CC BY-SA 3.0), fetched on Frenx's Mac",
                   tournaments=len(r.tier), series_rows=len(r.series),
                   played=sum(s['status'] == 'played' for s in r.series), maps=len(r.maps),
                   maps_with_drafts=sum(m['series_id'] in with_draft for m in r.maps),
                   roster_rows=len(r.rosters), played_by_year=dict(sorted(by_year.items())),
                   checks={f'{k[0]}:{k[1]}': v for k, v in sorted(r.flag_counts.items())},
                   admitted_to_training=False)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')
    return summary


def done_titles(cache):
    p = Path(cache) / 'state.json'
    st = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    return set(st.get('done', {})) | set(st.get('queue', []))


if __name__ == '__main__':
    if sys.argv[1] == 'select':
        roots = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
        allt = json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'))
        print('\n'.join(select_titles(roots, allt, done_titles(sys.argv[4]))))
    else:
        print(json.dumps(main(sys.argv[2], sys.argv[3]), indent=1))
