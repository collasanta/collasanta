"""The profile card: commits.exe — status: exponential.

Reads stats.json (written by fetch.py) and writes rsi-card.svg. Animations are CSS
inside the SVG, which GitHub renders (no JavaScript).
"""
import datetime as dt, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "stats.json")))

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
INK, MUTED, FAINT, LINE = "#e6edf3", "#8b949e", "#6e7681", "#21262d"
G1, G2 = "#39d353", "#2ee6c5"
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

M, V = S["months"], S["monthly"]
N = len(V)
YEARS = sorted((int(y), c) for y, c in S["yearly"].items())
CUR = int(S["today"][:4])
TODAY = dt.date.fromisoformat(S["today"])
MA3 = [sum(V[max(0, i - 2):i + 1]) / len(V[max(0, i - 2):i + 1]) for i in range(N)]


def fmt(n): return f"{int(round(n)):,}"
def P(xs, ys): return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))


def status():
    g = S["growth_per_year"]
    return "status: exponential" if g > 1.3 else "status: linear-ish" if g > 1 else "status: compiling..."


# ---- counters: this week, last week, this month ----
w0 = dt.date.fromisoformat(S["week_start"])
lw0, lw1 = w0 - dt.timedelta(7), w0 - dt.timedelta(1)
pm = TODAY.replace(day=1) - dt.timedelta(1)
COUNTERS = [
    ("this week", S["this_week"], "today (Mon)" if w0 == TODAY else f"Mon {w0.day} → today"),
    ("last week", S["last_week"], f"{MON[lw0.month-1]} {lw0.day}–{lw1.day}" if lw0.month == lw1.month
     else f"{MON[lw0.month-1]} {lw0.day}–{MON[lw1.month-1]} {lw1.day}"),
    ("this month", S["this_month"], f"×{S['this_month']/S['last_month_same']:.1f} vs {MON[pm.month-1]} 1–{min(TODAY.day, pm.day)}"
     if S["last_month_same"] else f"{MON[TODAY.month-1]} 1–{TODAY.day}"),
]


def counters(x, y, gap=84):
    out = f'<text x="{x}" y="{y}" class="lab">COMMITS</text>'
    for i, (a, b, c) in enumerate(COUNTERS):
        cx = x + i * gap
        out += (f'<g class="fade" style="animation-delay:{.3+i*.15:.2f}s">'
                f'<text x="{cx}" y="{y+20}" class="lab" style="fill:{FAINT};letter-spacing:.8px">{a.upper()}</text>'
                f'<text x="{cx}" y="{y+46}" class="big">{fmt(b)}</text>'
                f'<text x="{cx}" y="{y+63}" class="sub">{c}</text></g>')
    return out


# ---- monthly chart: 3-month average, best of each past year marked ----
def chart(x0, x1, y0, y1):
    mx = max(MA3)
    xs = [x0 + (x1 - x0) * i / (N - 1) for i in range(N)]
    ys = [y0 - (y0 - y1) * v / mx for v in MA3]
    ex, ey = xs[-1], ys[-1]
    line = P(xs, ys)
    area = line + f" L{ex:.1f},{y0} L{x0},{y0} Z"
    out = (f'<line x1="{x0}" x2="{x1}" y1="{y0}" y2="{y0}" stroke="{LINE}"/>'
           f'<path d="{area}" fill="url(#ar)" class="area"/>'
           f'<path d="{line}" pathLength="1" stroke="url(#ln)" stroke-width="2.5" fill="none" stroke-linejoin="round" stroke-linecap="round" class="draw" filter="url(#glow)"/>'
           f'<g class="fade" style="animation-delay:2.3s">'
           f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="none" stroke="{G2}" stroke-width="2" class="ring"/>'
           f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4.5" fill="{G2}"/>'
           f'<text x="{ex-10:.1f}" y="{ey+4:.1f}" class="val" text-anchor="end">{fmt(MA3[-1])}/mo</text></g>')
    out += "".join(f'<text x="{xs[i]:.1f}" y="{y0+18}" class="ax" text-anchor="middle">{k[:4]}</text>'
                   for i, k in enumerate(M) if k.endswith("-01"))
    for yr in sorted({k[:4] for k in M}):
        if int(yr) >= CUR:
            continue
        idx = [i for i, k in enumerate(M) if k[:4] == yr]
        i = max(idx, key=lambda j: MA3[j])
        if MA3[i] > 0 and len(idx) > 2:
            out += (f'<g class="fade" style="animation-delay:2.5s"><circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="2.5" fill="{G1}"/>'
                    f'<text x="{xs[i]:.1f}" y="{ys[i]-8:.1f}" class="pv" text-anchor="middle">{fmt(MA3[i])}</text></g>')
    return out


# ---- yearly bars ----
def bars():
    """Thicker bars; between rows a curved red arrow from one year's number to the next, with the % in green."""
    top = max(c for _, c in YEARS)
    out = '<text x="560" y="146" class="lab">COMMITS PER YEAR</text>'
    BW, BH, GAP, X = 108, 27, 36, 604
    ends = []  # (x right after the value label, row centre y)
    for i, (y, c) in enumerate(YEARS):
        yc = 168 + i * GAP
        bw = max(6, BW * c / top)
        last = i == len(YEARS) - 1
        live = last and y == CUR
        label = fmt(c)
        out += (f'<text x="560" y="{yc+4.5}" style="font:{"700 " if last else ""}13px {MONO};fill:{INK if last else MUTED}">{y}</text>'
                f'<rect x="{X}" y="{yc-BH/2}" width="{bw:.1f}" height="{BH}" rx="5" fill="{"url(#barh)" if last else G1}" opacity="{1 if last else .25+.55*c/top:.2f}" class="growx{" live" if live else ""}" style="animation-delay:{.9+i*.18:.2f}s{f", 2.4s" if live else ""}"/>'
                f'<text x="{X+bw+8:.1f}" y="{yc+4.5}" class="val fade" style="animation-delay:{1.2+i*.18:.2f}s{";font-weight:700" if last else ""}">{label}</text>'
                + (f'<text x="{X+bw+14+len(label)*7.3:.1f}" y="{yc+4}" class="ongo"><tspan class="pulse">●</tspan> ongoing</text>' if live else ""))
        ends.append((X + bw + 8 + len(label) * 7.3, yc))
    import math as _m
    for i in range(len(YEARS) - 1):
        (x1, y1), (x2, y2) = ends[i], ends[i + 1]
        # a loose marker swoop: out to the right of this number, hooking down onto the next one
        x1, y1, x2, y2 = x1 + 4, y1 - 3, x2 + 7, y2 - 9
        bx = max(x1, x2) + 18
        c1 = (bx + 2, y1 - 4)
        c2 = (bx + 6, y2 - 8)
        path = f"M{x1:.1f},{y1:.1f} C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {x2:.1f},{y2:.1f}"
        dx, dy = x2 - c2[0], y2 - c2[1]
        n = _m.hypot(dx, dy) or 1
        ux, uy = dx / n, dy / n
        head = ""
        for ang in (.5, -.5):  # two short strokes = hand-drawn arrow head
            ca, sa = _m.cos(ang), _m.sin(ang)
            hx, hy = -(ux * ca - uy * sa) * 8, -(ux * sa + uy * ca) * 8
            head += f" M{x2:.1f},{y2:.1f} l{hx:.1f},{hy:.1f}"
        pct = (YEARS[i + 1][1] / YEARS[i][1] - 1) * 100
        out += (f'<g class="fade" style="animation-delay:{1.5+i*.2:.2f}s">'
                f'<g filter="url(#rough)" stroke="#ff4433" fill="none" stroke-linecap="round" stroke-linejoin="round">'
                f'<path d="{path}{head}" stroke-width="2.3"/>'
                f'<path d="{path}" stroke-width="1" opacity=".45" transform="translate(.8,.6)"/></g>'
                f'<text x="{bx+10:.1f}" y="{(y1+y2)/2+3:.1f}" style="font:700 11px {MONO};fill:{G1}">+{pct:.0f}%</text></g>')
    g = YEARS[-1][1] / YEARS[-2][1]
    out += f'<text x="808" y="352" class="sub fade" text-anchor="end" style="font-size:12px;font-weight:700;animation-delay:2s">{CUR} so far: ×{g:.1f} vs {CUR-1}</text>'
    return out


# ---- footer: 2022 ─+36%→ 2023 ─+74%→ … ⇒ RSI factor: ON ----
def growth_chain(x, y):
    parts = [f'<tspan fill="{MUTED}">growth/yr  </tspan>']
    for i, (yr, c) in enumerate(YEARS):
        cur = yr == CUR
        parts.append(f'<tspan fill="{INK if cur else MUTED}" font-weight="{700 if cur else 400}">{yr}{"*" if cur else ""}</tspan>')
        if i + 1 < len(YEARS):
            pct = (YEARS[i + 1][1] / c - 1) * 100
            parts.append(f'<tspan fill="{FAINT}"> ─</tspan><tspan fill="{G1}" font-weight="700">+{pct:.0f}%</tspan><tspan fill="{FAINT}">→ </tspan>')
    on = S["accelerating"]
    parts.append(f'<tspan fill="{MUTED}">  ⇒ RSI factor: </tspan><tspan fill="{G2}" font-weight="700">{"ON" if on else "warming up"}</tspan>')
    return f'<text x="{x}" y="{y}" class="fade" style="font:12px {MONO};animation-delay:2.2s">{"".join(parts)}</text>'


# ---- the little agent from the GIF, recoloured green, twice (one mirrored) ----
MASCOT = json.load(open(os.path.join(HERE, "mascot.json")))
_COL = {"b": G1, "e": "#8b949e", "l": "#3d444d"}
_T = MASCOT["ms"] * len(MASCOT["seq"]) / 1000


def _keyframes():
    n = len(MASCOT["seq"])
    css = ""
    for u in range(len(MASCOT["frames"])):
        steps = "".join(f"{i*100/n:.3f}%{{opacity:{1 if f == u else 0}}}" for i, f in enumerate(MASCOT["seq"]))
        css += f"@keyframes mf{u}{{{steps}100%{{opacity:{1 if MASCOT['seq'][0] == u else 0}}}}}"
    return css


def mascot(ox, oy, scale, mirror, delay):
    w = MASCOT["w"]
    tf = (f"translate({ox + w*scale:.1f},{oy}) scale({-scale},{scale})" if mirror
          else f"translate({ox},{oy}) scale({scale})")
    out = f'<g transform="{tf}" shape-rendering="crispEdges">'
    for u, rects in enumerate(MASCOT["frames"]):
        first = MASCOT["seq"][0] == u
        # keep the agent (and the little grey bits above the lid); drop the GIF's cropped laptop lid
        body = "".join(f'<rect x="{x}" y="{y}" width="{ww}" height="{h}" fill="{_COL[c]}"/>'
                       for c, x, y, ww, h in rects if c == "b" or (c == "e" and y + h <= LID_Y))
        out += (f'<g style="opacity:{1 if first else 0};animation:mf{u} {_T:.2f}s step-end {delay:.2f}s infinite">{body}</g>')
    return out + "</g>"


LID_Y = 64  # where the agents' feet meet the lid, in GIF pixels
_S = .95
_desk_y = 57 + LID_Y * _S
DESK = (f'<rect x="318" y="{_desk_y:.1f}" width="214" height="7" rx="3.5" fill="#3d444d"/>'
        f'<rect x="322" y="{_desk_y:.1f}" width="206" height="1.5" rx=".75" fill="#8b949e"/>')
MASCOTS = DESK + mascot(318, 57, _S, False, 0) + mascot(318 + MASCOT["w"] * _S, 57, _S, True, -_T / 2)

# ---- easter egg: a small eye of Horus in the top-left corner, with the page views ----
# The numbers are filled in by the views counter (worker/), which serves this card and
# replaces VIEWS_MARK. Opened straight from the repo, the card shows the eye alone.
VIEWS_MARK = "<!--commits-exe:views-->"
HORUS = [
    "...###############....",
    "......................",
    ".....#########........",
    "...##.........##......",
    "..#.....ooo.....#.....",
    ".#.....ooooo.....#####",
    "..#.....ooo.....#.....",
    "...##.........##......",
    ".....#########........",
    "........#.....##......",
    "........#.......##....",
    "........#.........#.##",
    ".......##.........#..#",
    ".......##..........##.",
]
EYE = (f'<g class="fade" style="animation-delay:2.2s;opacity:.55">'
       f'<g transform="translate(32,15) scale(.5)" shape-rendering="crispEdges"><g class="horus">'
       + "".join(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{G2 if ch == "o" else G1}"/>'
                 for y, row in enumerate(HORUS) for x, ch in enumerate(row) if ch != ".")
       + f'</g></g><text x="46" y="22" class="horus-v" style="font:9px {MONO};fill:{MUTED}">{VIEWS_MARK}</text></g>')

W, H = 840, 370
LABEL = f"commits.exe — {status()}. {fmt(S['total'])} commits since {S['created'][:4]}, updated daily."
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{LABEL}">
<defs>
  <filter id="rough" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".06" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="2.2"/></filter>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0f14"/><stop offset="1" stop-color="#0d1a14"/></linearGradient>
  <radialGradient id="halo" cx=".6" cy=".8" r=".55"><stop offset="0" stop-color="{G1}" stop-opacity=".14"/><stop offset="1" stop-color="{G1}" stop-opacity="0"/></radialGradient>
  <linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G1}" stop-opacity=".55"/><stop offset=".75" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient>
  <linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G1}" stop-opacity=".28"/><stop offset="1" stop-color="{G1}" stop-opacity="0"/></linearGradient>
  <linearGradient id="barh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient>
  <linearGradient id="txt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient>
  <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#fff" opacity=".05"/></pattern>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  .ax{{font:11px {SANS};fill:{FAINT}}}
  .lab{{font:600 10px {SANS};fill:{MUTED};letter-spacing:1.2px}}
  .big{{font:700 22px {MONO};fill:{INK}}}
  .sub{{font:10px {SANS};fill:{G1}}}
  .val{{font:12px {MONO};fill:{INK}}}
  .pv{{font:700 11px {MONO};fill:{MUTED}}}
  .draw{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.2s cubic-bezier(.6,0,.2,1) .2s forwards}}
  .area{{animation:fade 1.2s ease 1.6s both}}
  .fade{{animation:rise .7s ease both}}
  .growx{{transform-box:fill-box;transform-origin:left;animation:growx .9s cubic-bezier(.2,.8,.2,1) both}}
  .ring{{transform-box:fill-box;transform-origin:center;animation:ping 2s ease-out 2.4s infinite}}
  .live{{animation:growx .9s cubic-bezier(.2,.8,.2,1) both,live 2.2s ease-in-out infinite}}
  .pulse{{animation:live 2.2s ease-in-out infinite}}
  .ongo{{font:9px {SANS};fill:{G2};letter-spacing:.5px}}
  @keyframes live{{50%{{opacity:.45}}}}
  .blink{{animation:blink 1.4s steps(2,start) infinite}}
  @keyframes draw{{to{{stroke-dashoffset:0}}}}
  @keyframes fade{{from{{opacity:0}}}}
  @keyframes rise{{from{{opacity:0;transform:translateY(6px)}}}}
  @keyframes growx{{from{{transform:scaleX(0)}}}}
  @keyframes ping{{0%{{transform:scale(1);opacity:.8}}100%{{transform:scale(3.2);opacity:0}}}}
  @keyframes blink{{to{{visibility:hidden}}}}
  .horus{{transform-box:fill-box;transform-origin:center;animation:horus 6s ease-in-out 2.6s infinite}}
  .horus-v{{animation:horusv 6s ease-in-out 2.6s infinite}}
  @keyframes horus{{0%,92%,100%{{transform:scaleY(1)}}96%{{transform:scaleY(.1)}}}}
  @keyframes horusv{{0%,92%,100%{{opacity:1}}96%{{opacity:0}}}}
  {_keyframes()}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important;stroke-dashoffset:0!important}}}}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#bg)" stroke="#30363d"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#dots)"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#halo)"/>
<g class="fade"><text x="32" y="44" class="lab">NOT FINANCIAL ADVICE · BUT THE CHART ONLY GOES UP</text>
<text x="32" y="78" style="font:800 30px {MONO};fill:{INK}">commits.exe</text>
<text x="32" y="108" style="font:700 22px {MONO}" fill="url(#txt)">{status()}<tspan class="blink" fill="{G2}">▍</tspan></text></g>
{MASCOTS}
<line x1="540" x2="540" y1="34" y2="112" stroke="{LINE}"/>
{counters(560, 40)}
<text x="32" y="146" class="lab">COMMITS PER MONTH · 3-MONTH AVERAGE · SINCE {S["created"][:4]}</text>
{chart(32, 500, 300, 160)}
{bars()}
<text x="32" y="352" style="font:10px {MONO};fill:{FAINT}">accelerating every year ⇒ RSI factor: <tspan fill="{G2}" font-weight="700">{"ON" if S["accelerating"] else "warming up"}</tspan></text>
{EYE}
<text x="808" y="22" style="font:9px {SANS};fill:{FAINT}" text-anchor="end">get yours ↗ github.com/collasanta/commits-exe · live · {S["today"]}</text>
</svg>'''

open(os.path.join(HERE, "rsi-card.svg"), "w").write(svg)
print("ok")
