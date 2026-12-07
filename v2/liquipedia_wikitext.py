"""Liquipedia Match2 wikitext -> match dicts (2026-12-05).

Built against the pages fetched on Frenx's Mac on 2026-12-04/05 (liquipedia_cache, 568 pages). Every page in that
cache uses Match2: {{Matchlist|id=..|M1={{Match ..}}}} and {{Bracket|..|id=..|R1M1={{Match ..}}}}, with
{{TeamOpponent|key|score=..}} and {{Map|winner=..|team1side=..|length=..|t1h1..t2h5|t1b1..t2b5}}.

Reads only; never guesses. Values it cannot read are returned as None with a reason so checks can count them.
"""
import datetime
import re

OPEN, CLOSE = '{{', '}}'
CONTAINERS = {'matchlist', 'bracket', 'singlematch', 'bracketgrouptoggle'}
MONTHS = {m: i for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
                                      'september', 'october', 'november', 'december'], 1)}
# Unambiguous for the regions in this cache. CST/PST/AST are ambiguous worldwide; mapped by MLBB context and flagged.
TZ = {'ICT': 7, 'WIB': 7, 'SGT': 8, 'MYT': 8, 'PHT': 8, 'ULAT': 8, 'JST': 9, 'KST': 9, 'MMT': 6.5,
      'CEST': 2, 'CET': 1, 'EEST': 3, 'TRT': 3, 'MSK': 3, 'GST': 4, 'BRT': -3, 'UTC': 0, 'GMT': 0}
TZ_CONTEXT = {'CST': 8, 'AST': 3, 'PST': 8}  # China / Arabia / Philippine standard time in MLBB usage


def spans(text):
    """All templates as (start, end, body), brace-balanced, in order of start."""
    out, stack, i = [], [], 0
    while i < len(text) - 1:
        two = text[i:i + 2]
        if two == OPEN:
            stack.append(i); i += 2; continue
        if two == CLOSE and stack:
            s = stack.pop(); out.append((s, i + 2, text[s + 2:i])); i += 2; continue
        i += 1
    return sorted(out)


def outer(raw):
    """Body of the first outermost template in raw, or None."""
    sp = spans(raw or '')
    return sp[0][2] if sp else None


def split_params(body):
    parts, depth, cur, i = [], 0, [], 0
    while i < len(body):
        two = body[i:i + 2]
        if two in (OPEN, '[['):
            depth += 1; cur.append(two); i += 2; continue
        if two in (CLOSE, ']]'):
            depth -= 1; cur.append(two); i += 2; continue
        if body[i] == '|' and depth == 0:
            parts.append(''.join(cur)); cur = []; i += 1; continue
        cur.append(body[i]); i += 1
    parts.append(''.join(cur))
    name, named, pos = parts[0].strip(), {}, []
    for p in parts[1:]:
        eq = p.find('=')
        if eq > 0 and OPEN not in p[:eq]:
            named[p[:eq].strip().lower()] = p[eq + 1:].strip()
        else:
            pos.append(p.strip())
    return name, named, pos


def strip_comments(text):
    return re.sub(r'<!--.*?-->', '', text or '', flags=re.S)


def parse_date(raw):
    """-> (iso, precision, flag). precision: minute_utc | day_local | unknown."""
    if not raw:
        return '', 'unknown', 'no_date'
    tz = re.search(r'\{\{\s*abbr/([A-Za-z_]+)', raw, re.I)
    text = re.sub(r'\{\{.*?\}\}', '', raw).replace(',', ' ').strip()
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})(?:\s*-?\s*(\d{1,2}):(\d{2}))?', text)
    if m:
        y, mo, d, hh, mm = m.groups()
    else:
        tail = r'\s+(\d{4})(?:\s*-\s*(\d{1,2}):(\d{2}))?'
        m = re.match(r'([A-Za-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?' + tail, text)        # October 17, 2024
        if m:
            mon, d, y, hh, mm = m.groups()
        else:
            m = re.match(r'(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\.?' + tail, text)    # 17th October 2024
            if m:
                d, mon, y, hh, mm = m.groups()
        month = [v for k, v in MONTHS.items() if m and len(mon) >= 3 and k.startswith(mon.lower())]
        if not m or len(month) != 1:
            return '', 'unknown', f'unparsed_date:{raw[:40]}'
        mo = month[0]
    try:
        day = datetime.date(int(y), int(mo), int(d))
    except ValueError:
        return '', 'unknown', f'invalid_date:{raw[:40]}'
    if hh is None or tz is None:
        return day.isoformat(), 'day_local', '' if hh is None else 'time_without_timezone'
    code = tz.group(1).upper()
    off, flag = (TZ[code], '') if code in TZ else (TZ_CONTEXT[code], f'ambiguous_tz_{code}') if code in TZ_CONTEXT \
        else (None, f'unknown_tz_{code}')
    if off is None:
        return day.isoformat(), 'day_local', flag
    local = datetime.datetime(day.year, day.month, day.day, int(hh), int(mm),
                              tzinfo=datetime.timezone(datetime.timedelta(hours=off)))
    return local.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'minute_utc', flag


def opponent(raw):
    """{{TeamOpponent|key|score=2}} -> dict(team, score, status)."""
    body = outer(raw)
    if body is None:
        return dict(team=(raw or '').strip() or None, score=None, status='no_template', kind='')
    name, named, pos = split_params(body)
    team = (named.get('template') or named.get('1') or (pos[0] if pos else '')).strip()
    s = named.get('score', '').strip()
    status = 'score' if re.fullmatch(r'-?\d+', s) else ('walkover_' + s.upper()) if s.upper() in ('W', 'FF', 'DQ', 'L') \
        else 'blank' if not s else 'other:' + s
    return dict(team=team or None, score=int(s) if status == 'score' else None, status=status, kind=name)


def read_map(raw, number):
    body = outer(raw)
    if body is None:
        return None
    _, n, _ = split_params(body)
    w = n.get('winner', '').strip()
    return dict(number=number, winner=int(w) if w in ('1', '2') else None, winner_raw=w,
                skipped=n.get('finished', '').lower() == 'skip',
                team1Side=n.get('team1side', ''), duration=n.get('length', ''), mapmode=n.get('mapmode', ''),
                picks=[[n.get(f't{t}h{k}', '') for k in range(1, 6)] for t in (1, 2)],
                bans=[[n[f't{t}b{k}'] for k in range(1, 8) if n.get(f't{t}b{k}')] for t in (1, 2)])


def read_match(body):
    _, n, _ = split_params(body)
    o1, o2 = opponent(n.get('opponent1')), opponent(n.get('opponent2'))
    maps = []
    for k in sorted((k for k in n if re.fullmatch(r'map\d+', k)), key=lambda k: int(k[3:])):
        g = read_map(n[k], int(k[3:]))
        if g and not g['skipped'] and (g['winner'] or any(g['picks'][0])):
            maps.append(g)
    date, precision, dflag = parse_date(n.get('date', ''))
    bo = n.get('bestof', '').strip()
    return dict(opp=[o1, o2], date_raw=n.get('date', ''), date=date, date_precision=precision, date_flag=dflag,
                bestOf=int(bo) if bo.isdigit() else None, maps=maps, mvp=n.get('mvp', ''),
                walkover=n.get('walkover', '').strip(), finished=n.get('finished', '').strip())


def page_matches(wikitext):
    """([(container_kind, container_id, container_title, slot, match)], stray_match_count)."""
    text = strip_comments(wikitext)
    out, inside = [], []
    all_spans = spans(text)
    for s, e, body in all_spans:
        name, named, _ = split_params(body)
        if name.strip().lower() not in CONTAINERS:
            continue
        cid, title = named.get('id', ''), named.get('title', '')
        for key, val in named.items():
            inner = outer(val) if OPEN in val else None
            if inner and split_params(inner)[0].strip().lower() == 'match':
                out.append((name.strip().lower(), cid, title, key, read_match(inner)))
        inside.append((s, e))
    stray = sum(1 for s, e, b in all_spans if split_params(b)[0].strip().lower() == 'match'
                and not any(cs < s and e <= ce for cs, ce in inside))
    return out, stray
