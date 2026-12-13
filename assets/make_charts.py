"""Generate static SVG charts for the public README (GitHub renders SVG images, no hover)."""
import json, sys, os

OUT = sys.argv[1]
RES = sys.argv[2]  # research dir
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
TXT, TXT2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, AQUA, ORANGE, GRAY, LBLUE = "#257de0", "#00b894", "#f47230", "#c9c9c9", "#9cc4f0"


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}" role="img" aria-label="{title}"><title>{title}</title>'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{SURF}" stroke="#e1e4e8"/>{body}</svg>')


def t(x, y, s, size=14, fill=TXT, anchor="start", weight="400"):
    s = str(s).replace("&", "&amp;")
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def hbar(x, y, w, h, color):
    # bar anchored at baseline (left), 4px rounded data end
    r = min(4, w / 2)
    return (f'<path d="M{x},{y} H{x+w-r} Q{x+w},{y} {x+w},{y+r} V{y+h-r} Q{x+w},{y+h} {x+w-r},{y+h} H{x} Z" fill="{color}"/>')


# 1. Accuracy ladder -------------------------------------------------------
rows = [("Coin flip", 50.0, "baseline"),
        ("Pre-match model", 65.5, "Elo + Kalman ensemble, 3,492 MPL series"),
        ("Live, once the draft is locked", 71.9, "series odds mid-match"),
        ("Confident pre-match picks (70%+)", 77.9, "35% of series it calls"),
        ("After game 1, draft-aware", 79.2, "2,577 series")]
W, H = 760, 330
L, R0, top, bh, gap = 250, 700, 78, 30, 16
scale = lambda v: (v - 40) / 50 * (R0 - L)  # axis 40..90
b = t(24, 38, "How often the model calls the winner", 20, weight="600")
b += t(24, 60, "Series accuracy, rolling out-of-sample tests, MPL 2019-26", 13, TXT2)
for g in (40, 50, 60, 70, 80, 90):
    gx = L + scale(g)
    b += f'<line x1="{gx}" y1="{top-6}" x2="{gx}" y2="{top+len(rows)*(bh+gap)-gap+6}" stroke="{GRID}" stroke-width="1"/>'
    b += t(gx, top + len(rows) * (bh + gap) + 14, f"{g}%", 12, TXT2, "middle")
for i, (lab, v, sub) in enumerate(rows):
    y = top + i * (bh + gap)
    col = GRAY if i == 0 else BLUE
    b += t(L - 12, y + 14, lab, 13.5, TXT, "end", "500")
    b += t(L - 12, y + 29, sub, 11, TXT2, "end")
    b += hbar(L, y, scale(v), bh, col)
    b += t(L + scale(v) + 8, y + 20, f"{v:.1f}%", 14, TXT, weight="600")
open(f"{OUT}/accuracy_ladder.svg", "w").write(svg(W, H, b, "Model accuracy ladder"))

# 2. Model vs hindsight ceiling by league -----------------------------------
cc = json.load(open(f"{RES}/out_ceiling_ci.json"))
lg = [("MPL PH", "Philippines"), ("MPL MY", "Malaysia"), ("MPL SG", "Singapore"), ("MPL ID", "Indonesia")]
W, H = 760, 300
L, R0, top, step = 170, 700, 96, 44
sc = lambda v: (v - 55) / 25 * (R0 - L)  # 55..80
b = t(24, 38, "How close the model is to the luck ceiling", 20, weight="600")
b += t(24, 60, "Series accuracy 2023-26 vs the best possible with perfect hindsight of each team's season strength", 13, TXT2)
# legend
b += f'<circle cx="{R0-250}" cy="{80}" r="6" fill="{BLUE}"/>' + t(R0 - 238, 85, "Model", 12.5, TXT)
b += f'<circle cx="{R0-170}" cy="{80}" r="6" fill="{SURF}" stroke="{ORANGE}" stroke-width="2.5"/>' + t(R0 - 158, 85, "Hindsight ceiling", 12.5, TXT)
for g in (55, 60, 65, 70, 75, 80):
    gx = L + sc(g)
    b += f'<line x1="{gx}" y1="{top}" x2="{gx}" y2="{top+len(lg)*step-10}" stroke="{GRID}"/>' + t(gx, top + len(lg) * step + 6, f"{g}%", 12, TXT2, "middle")
for i, (k, name) in enumerate(lg):
    y = top + 18 + i * step
    m, c = cc[k]["model"] * 100, cc[k]["ceiling"] * 100
    b += t(L - 14, y + 5, name, 14, TXT, "end", "500")
    b += f'<line x1="{L+sc(m)}" y1="{y}" x2="{L+sc(c)}" y2="{y}" stroke="#b5b5b5" stroke-width="2"/>'
    b += f'<circle cx="{L+sc(m)}" cy="{y}" r="8" fill="{BLUE}" stroke="{SURF}" stroke-width="2"/>'
    b += f'<circle cx="{L+sc(c)}" cy="{y}" r="7" fill="{SURF}" stroke="{ORANGE}" stroke-width="2.5"/>'
    if c - m > 1.5:
        b += t(L + sc(m) - 12, y + 5, f"{m:.1f}%", 12, TXT, "end") + t(L + sc(c) + 12, y + 5, f"{c:.1f}%", 12, TXT2)
    else:
        b += t(L + sc(c) + 12, y + 5, f"{m:.1f}% / {c:.1f}%", 12, TXT)
open(f"{OUT}/league_ceiling.svg", "w").write(svg(W, H, b, "Model vs hindsight ceiling by league"))

# 3. Idea families --------------------------------------------------------
mr = json.load(open(f"{RES}/out_meta_review.json"))["per_source"]
fam = [("draft & heroes", "Draft & heroes"), ("in-game / live", "In-game / live"), ("results remix", "Past results, remixed"),
       ("roster & people", "Rosters & people"), ("schedule & context", "Schedule & context"),
       ("external text, rankings, biometrics", "Outside data (rankings, biometrics)")]
segs = [("A", "Adopted", BLUE), ("C", "Promising, unproven", LBLUE), ("N", "No effect", GRAY), ("W", "Made it worse", ORANGE)]
W, H = 760, 380
L, R0, top, bh, gap = 272, 740, 104, 26, 16
mx = max(sum(mr[k].get(s, 0) for s, _, _ in segs) for k, _ in fam)
u = (R0 - L - 120) / mx
b = t(24, 38, "Where the gains came from", 20, weight="600")
b += t(24, 60, "Ideas tested in research rounds 1-122, by kind of information", 13, TXT2)
lx = 24
for s, lab, col in segs:
    b += f'<rect x="{lx}" y="{74}" width="12" height="12" rx="2" fill="{col}"/>' + t(lx + 18, 85, lab, 12.5, TXT)
    lx += 30 + len(lab) * 7.2
for i, (k, name) in enumerate(fam):
    y = top + i * (bh + gap)
    d = mr[k]
    b += t(L - 12, y + 18, name, 13.5, TXT, "end", "500")
    x = L
    for s, lab, col in segs:
        n = d.get(s, 0)
        if not n:
            continue
        w = n * u
        b += f'<rect x="{x}" y="{y}" width="{max(w-2,1)}" height="{bh}" rx="3" fill="{col}"/>'
        if s == "A" and w > 14:
            b += t(x + w / 2 - 1, y + 18, str(n), 12, "#ffffff", "middle", "600")
        x += w
    tot = sum(d.get(s, 0) for s, _, _ in segs)
    b += t(x + 8, y + 18, f"{d.get('A',0)} of {tot} adopted", 12, TXT2)
open(f"{OUT}/idea_families.svg", "w").write(svg(W, H, b, "Ideas tested by kind and outcome"))

# 4. Banner ---------------------------------------------------------------
W, H = 1200, 300
b = (f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1b3d"/>'
     f'<stop offset="1" stop-color="#1d4fa3"/></linearGradient></defs>'
     f'<rect width="{W}" height="{H}" rx="16" fill="url(#g)"/>')
# faint hex pattern as decoration
for i in range(14):
    for j in range(5):
        cx, cy = 760 + i * 34 + (j % 2) * 17, 30 + j * 58
        if cx < W - 10:
            b += f'<circle cx="{cx}" cy="{cy}" r="3" fill="#ffffff" opacity="{0.06 + 0.03*((i+j)%4)}"/>'
b += t(64, 112, "MLBB Pro Match Predictor", 52, "#ffffff", weight="700")
b += t(66, 156, "Who wins pro Mobile Legends matches, and why: an open research log", 22, "#c8d8f5")
stats = [("65.5%", "pre-match"), ("71.9%", "live, with draft"), ("300+", "research rounds"), ("12", "ideas adopted")]
for i, (v, l) in enumerate(stats):
    x = 66 + i * 250
    b += t(x, 226, v, 36, "#ffffff", weight="700") + t(x, 254, l, 16, "#c8d8f5")
open(f"{OUT}/banner.svg", "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}" role="img" aria-label="MLBB Pro Match Predictor"><title>MLBB Pro Match Predictor</title>{b}</svg>')
print("ok")
