"""The profile card: 'commits.exe' — D1, styled + animated (CSS inside the SVG,
which GitHub renders; no JS). Reads stats.json from fetch.py, writes rsi/rsi-card.svg."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "stats.json")))
OUT = HERE
os.makedirs(OUT, exist_ok=True)

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
INK, MUTED, FAINT, LINE = "#e6edf3", "#8b949e", "#6e7681", "#21262d"
G1, G2 = "#39d353", "#2ee6c5"  # green -> aqua

W, H = 840, 380
M, V = S["months"], S["monthly"]
N = len(V)
YEARS = sorted((int(y), c) for y, c in S["yearly"].items())
FACT = S["year_factors"]
CUR = int(S["today"][:4])


def fmt(n): return f"{n:,}"


def P(xs, ys): return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))


def verdict():
    g = S["growth_per_year"]
    if g > 1.3: return "status: exponential"
    if g > 1.0: return "status: linear-ish"
    return "status: compiling..."


# ---- monthly chart (left) ----
x0, x1, y0, y1 = 32, 500, 300, 150
mx = max(V)
xs = [x0 + (x1 - x0) * i / (N - 1) for i in range(N)]
ys = [y0 - (y0 - y1) * v / mx for v in V]
line = P(xs, ys)
area = line + f" L{x1},{y0} L{x0},{y0} Z"
yt = "".join(f'<text x="{xs[i]:.1f}" y="{y0+20}" class="ax" text-anchor="middle">{k[:4]}</text>'
             for i, k in enumerate(M) if k.endswith("-01"))
grid = "".join(f'<line x1="{x0}" x2="{x1}" y1="{y0-(y0-y1)*f:.1f}" y2="{y0-(y0-y1)*f:.1f}" stroke="{LINE}" stroke-dasharray="2 5"/>' for f in (.5, 1))
ex, ey = xs[-1], ys[-1]

# ---- past peaks: the best month of each finished year, + the previous record line ----
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
peaks = []
for yr in sorted({k[:4] for k in M}):
    if int(yr) >= CUR:
        continue
    idx = [i for i, k in enumerate(M) if k[:4] == yr]
    i = max(idx, key=lambda j: V[j])
    if V[i] > 0 and len(idx) > 1:
        peaks.append(i)
pk = ""
for n, i in enumerate(peaks):
    px, py = xs[i], ys[i]
    near_next = n + 1 < len(peaks) and xs[peaks[n + 1]] - px < 58
    near_prev = n > 0 and px - xs[peaks[n - 1]] < 58
    anc, tx = ("end", px + 3) if near_next else ("start", px - 3) if near_prev else ("middle", px)
    ty = py - 12
    d = 2.3 + n * .15
    pk += (f'<g class="fade" style="animation-delay:{d:.2f}s">'
           f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="#0b0f14" stroke="{G1}" stroke-width="2"/>'
           f'<text x="{tx:.1f}" y="{ty-11:.1f}" class="pv" text-anchor="{anc}">{fmt(V[i])}</text>'
           f'<text x="{tx:.1f}" y="{ty:.1f}" class="pm" text-anchor="{anc}">{MON[int(M[i][5:])-1]} \'{M[i][2:4]}</text></g>')
rec = ""
if peaks:
    r = max(peaks, key=lambda j: V[j])
    if V[-1] > V[r]:
        ry = ys[r]
        rec = (f'<g class="fade" style="animation-delay:{2.3+len(peaks)*.15:.2f}s">'
               f'<line x1="{xs[r]:.1f}" x2="{ex:.1f}" y1="{ry:.1f}" y2="{ry:.1f}" stroke="{G2}" stroke-width="1" stroke-dasharray="3 4" opacity=".7"/>'
               f'<text x="{ex-26:.1f}" y="{ry-6:.1f}" class="rec" text-anchor="end">×{V[-1]/V[r]:.1f} the old record</text></g>')

# ---- yearly bars (right) ----
top = max(c for _, c in YEARS)
bx, bw_max = 612, 98
rows = []
for i, (y, c) in enumerate(YEARS):
    yy = 160 + i * 28
    bw = max(4, bw_max * c / top)
    last = i == len(YEARS) - 1
    d = 0.9 + i * 0.18
    fill = "url(#bar)" if last else G1
    glow = ' filter="url(#glow)"' if last else ""
    op = 1 if last else .25 + .55 * c / top
    rows.append(
        f'<text x="560" y="{yy+4}" class="yr{" hot" if last else ""}">{y}{"*" if y == CUR else ""}</text>'
        f'<rect x="{bx}" y="{yy-8}" width="{bw:.1f}" height="14" rx="4" fill="{fill}" opacity="{op:.2f}" class="bar" style="animation-delay:{d:.2f}s"'
        f'{glow}/>'
        f'<text x="{bx+bw+8:.1f}" y="{yy+4}" class="val fade" style="animation-delay:{d+.3:.2f}s">{fmt(c)}</text>'
        + (f'<text x="812" y="{yy+4}" class="fac{" hotf" if last else ""} fade" text-anchor="end" style="animation-delay:{d+.45:.2f}s">×{FACT[i-1]:.1f}</text>' if i else ""))
rows = "".join(rows)

# ---- live counters (top right) ----
tm, lm = S["this_month"], S["last_month_same"]
mom = tm / lm if lm else None
import datetime as _dt
_MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
_t = _dt.date.fromisoformat(S["today"]); _w = _dt.date.fromisoformat(S["week_start"])
_pm = (_t.replace(day=1) - _dt.timedelta(1))
week_sub = "today (Mon)" if _w == _t else f"Mon {_w.day} → today"
month_sub = f"×{S['this_month']/S['last_month_same']:.1f} vs {_MON[_pm.month-1]} 1–{min(_t.day, _pm.day)}" if S["last_month_same"] else f"{_MON[_t.month-1]} 1–{_t.day}"
chips = [("commits this week", fmt(S["this_week"]), week_sub),
         ("commits this month", fmt(tm), month_sub)]
ch = ""
for i, (a, b, c) in enumerate(chips):
    cx = 560 + i * 140
    ch += (f'<g class="fade" style="animation-delay:{.3+i*.15:.2f}s">'
           f'<text x="{cx}" y="52" class="lab" style="letter-spacing:.6px">{a.upper()}</text>'
           f'<text x="{cx}" y="82" class="big">{b}</text>'
           f'<text x="{cx}" y="100" class="sub">{c}</text></g>')

chain = " → ".join(f"×{f:.1f}" for f in FACT)
on = S["accelerating"]

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="commits.exe {verdict()} {fmt(S['total'])} commits since {S['created'][:4]}.">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0f14"/><stop offset="1" stop-color="#0d1a14"/></linearGradient>
  <radialGradient id="halo" cx=".62" cy=".75" r=".5"><stop offset="0" stop-color="{G1}" stop-opacity=".16"/><stop offset="1" stop-color="{G1}" stop-opacity="0"/></radialGradient>
  <linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G1}" stop-opacity=".55"/><stop offset=".75" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient>
  <linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G1}" stop-opacity=".28"/><stop offset="1" stop-color="{G1}" stop-opacity="0"/></linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient>
  <linearGradient id="txt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient>
  <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#ffffff" opacity=".05"/></pattern>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  .ax{{font:11px {SANS};fill:{FAINT}}}
  .lab{{font:600 10px {SANS};fill:{MUTED};letter-spacing:1.5px}}
  .big{{font:700 26px {MONO};fill:{INK}}}
  .sub{{font:11px {SANS};fill:{G1}}}
  .yr{{font:13px {MONO};fill:{MUTED}}} .hot{{fill:{INK};font-weight:700}}
  .pv{{font:700 11px {MONO};fill:{INK}}} .pm{{font:9px {SANS};fill:{MUTED}}} .rec{{font:600 10px {SANS};fill:{G2}}}
  .val{{font:12px {MONO};fill:{INK}}}
  .fac{{font:700 12px {MONO};fill:{G1}}} .hotf{{fill:{G2};font-size:14px}}
  .draw{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.2s cubic-bezier(.6,0,.2,1) .2s forwards}}
  .area{{animation:fade 1.2s ease 1.6s both}}
  .fade{{animation:rise .7s ease both}}
  .bar{{transform-box:fill-box;transform-origin:left;animation:grow .9s cubic-bezier(.2,.8,.2,1) both}}
  .tip{{animation:fade .4s ease 2.3s both}}
  .ring{{transform-box:fill-box;transform-origin:center;animation:ping 2s ease-out 2.4s infinite}}
  .blink{{animation:blink 1.4s steps(2,start) infinite}}
  @keyframes draw{{to{{stroke-dashoffset:0}}}}
  @keyframes fade{{from{{opacity:0}}}}
  @keyframes rise{{from{{opacity:0;transform:translateY(6px)}}}}
  @keyframes grow{{from{{transform:scaleX(0)}}}}
  @keyframes ping{{0%{{transform:scale(1);opacity:.8}}100%{{transform:scale(3.2);opacity:0}}}}
  @keyframes blink{{to{{visibility:hidden}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important;stroke-dashoffset:0!important}}}}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#bg)" stroke="#30363d"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#dots)"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#halo)"/>

<g class="fade">
  <text x="32" y="44" class="lab">NOT FINANCIAL ADVICE · BUT THE CHART ONLY GOES UP</text>
  <text x="32" y="78" style="font:800 30px {MONO};fill:{INK}">commits.exe</text>
  <text x="32" y="110" style="font:700 22px {MONO}" fill="url(#txt)">{verdict()}<tspan class="blink" fill="{G2}">▍</tspan></text>
</g>
<line x1="540" x2="540" y1="36" y2="108" stroke="{LINE}"/>
{ch}

{grid}
<path d="{area}" fill="url(#ar)" class="area"/>
<path d="{line}" pathLength="1" stroke="url(#ln)" stroke-width="2.5" fill="none" stroke-linejoin="round" stroke-linecap="round" class="draw" filter="url(#glow)"/>
{rec}
{pk}
<g class="tip">
  <circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="none" stroke="{G2}" stroke-width="2" class="ring"/>
  <circle cx="{ex:.1f}" cy="{ey:.1f}" r="4.5" fill="{G2}"/>
  <text x="{ex-10:.1f}" y="{ey+4:.1f}" class="val" text-anchor="end">{fmt(V[-1])} this month</text>
</g>
{yt}
<text x="{x0}" y="{y1-12}" class="lab">COMMITS PER MONTH · SINCE {S["created"][:7]}</text>

<text x="560" y="{y1-12}" class="lab">COMMITS / YEAR</text>
<text x="812" y="{y1-12}" class="lab" text-anchor="end">GROWTH</text>
{rows}

<g class="fade" style="animation-delay:2s">
  <rect x="24" y="330" width="{W-48}" height="32" rx="8" fill="#0f1712" stroke="#1f3a28"/>
  <text x="40" y="351" style="font:12px {MONO};fill:{INK}">growth {chain}  ⇒  <tspan fill="{G1}" font-weight="700">d²/dt² {"&gt; 0" if on else "≤ 0"}</tspan>  ⇒  RSI factor: <tspan fill="{G2}" font-weight="700">{"ON" if on else "warming up"}</tspan></text>
  <circle cx="{W-150}" cy="346" r="4" fill="{G1}" class="blink"/>
  <text x="{W-140}" y="350" style="font:10px {SANS};fill:{FAINT}">live · {S["today"]}</text>
</g>
</svg>'''

open(os.path.join(OUT, "rsi-card.svg"), "w").write(svg)
print("ok")
