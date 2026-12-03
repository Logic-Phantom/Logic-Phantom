"""Animated SVG scenes drawn from data.json (standard library only).

Each scene is a function (Ctx) -> svg string. Animation is CSS only, because GitHub shows SVGs
as <img>: no scripts run there. Everything random is seeded by the date, so one day = one drawing.
Pictures carry alt text in render.py; people who prefer reduced motion get a still frame.
"""

import math
import random
from datetime import date as Date
from html import escape

W = 840
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

# The mascot: a 12x12 pixel phantom. '#' body, 'o' eye.
GHOST = """
....####....
..########..
.##########.
.##########.
############
##oo###oo###
##oo###oo###
############
############
############
##.###.###.#
#...#...#..#
""".split()


class Ctx:
    def __init__(self, data, theme, mode, date, profile):
        self.weeks, self.repos = data["weeks"], data["repos"]
        self.mode, self.date, self.profile = mode, date, profile
        self.accent = "#" + theme["accent"][mode]
        self.board_accent = "#" + theme["accent"]["dark"]
        dark = mode == "dark"
        self.ink = "#d1d7e0" if dark else "#2b2f36"
        self.dim = "#8b949e" if dark else "#68707a"
        self.faint = "#262c36" if dark else "#e4e6ea"
        self.paper = "#0d1117" if dark else "#ffffff"

    def rng(self, salt):
        # The same drawing in dark and light mode, so the seed leaves the mode out.
        return random.Random(f"{salt}:{self.date}")

    def days_ago(self, iso):
        return max(0, (Date.fromisoformat(self.date) - Date.fromisoformat(iso)).days)

    @property
    def total(self):
        return sum(n for w in self.weeks for _, n in w)


def svg(h, body, css="", w=W):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
        f"<style>{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n"
    )


def ghost(px, fill, eye):
    """Pixel runs per row, as few rects as possible."""
    out = []
    for y, row in enumerate(GHOST):
        x = 0
        while x < len(row):
            end = x
            while end < len(row) and row[end] == row[x]:
                end += 1
            if row[x] != ".":
                color = fill if row[x] == "#" else eye
                out.append(f'<rect x="{x * px}" y="{y * px}" width="{(end - x) * px}" height="{px}" fill="{color}"/>')
            x = end
    return f'<g shape-rendering="crispEdges">{"".join(out)}</g>'


def text(x, y, s, size, fill, font=MONO, extra=""):
    return f'<text x="{x:g}" y="{y:g}" font-family="{font}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'


def clip(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- breakout

def breakout(c):
    """A year of contributions as bricks; the phantom is the paddle."""
    rng = c.rng("breakout")
    step, size, top, left, h = 15.6, 12.6, 14, 7, 300
    peak = max([n for w in c.weeks for _, n in w] + [1])
    radius = rng.choice([1, 3, 6.3])  # today's brick shape: square, soft, round
    bricks, empty = [], []
    for x, week in enumerate(c.weeks):
        for day, n in week:
            y = (Date.fromisoformat(day).weekday() + 1) % 7
            px, py = left + x * step, top + y * step
            if n:
                bricks.append([px, py, 0.35 + 0.65 * min(1, math.log1p(n) / math.log1p(peak))])
            else:
                empty.append(f'<rect x="{px:.1f}" y="{py:.1f}" width="{size}" height="{size}" rx="{radius}"/>')

    # Play the game: the paddle always saves the ball and aims near a remaining brick.
    r, floor, dt, speed, limit = 5, 250, 1 / 120, 430, 75
    x, y = rng.uniform(300, 540), floor
    alive, t = set(range(len(bricks))), 0.0
    path, saves, hits = [(0.0, x, y)], [(0.0, x)], {}

    def aim():
        if not alive:
            return 0.0, -speed
        tx, ty, _ = bricks[rng.choice(sorted(alive))]
        a = math.atan2(ty + size / 2 - y, tx + size / 2 - x)
        a = min(max(a, -math.pi + 0.35), -0.35)
        return speed * math.cos(a), speed * math.sin(a)

    vx, vy = aim()
    while t < limit and (alive or y < floor):
        t += dt
        x, y = x + vx * dt, y + vy * dt
        turned = False
        if (x < r and vx < 0) or (x > W - r and vx > 0):
            vx, turned = -vx, True
        if y < r and vy < 0:
            vy, turned = -vy, True
        for i in alive:
            bx, by, _ = bricks[i]
            dx, dy = x - min(max(x, bx), bx + size), y - min(max(y, by), by + size)
            if dx * dx + dy * dy < r * r:
                if abs(dx) > abs(dy):
                    vx = -vx
                else:
                    vy = -vy
                hits[i], turned = t, True
                break
        if turned:
            alive -= hits.keys()
            path.append((t, x, y))
        if y >= floor and vy > 0:
            y = floor
            path.append((t, x, y))
            saves.append((t, x))
            vx, vy = aim()
    total = t + 2.5

    def pct(s):
        return f"{s / total * 100:.3f}%"

    css = f".b,.g{{animation:{total:.2f}s linear infinite}}.b{{animation-name:ball}}.g{{animation-name:pad}}"
    css += "@keyframes ball{" + "".join(f"{pct(a)}{{transform:translate({bx:.1f}px,{by:.1f}px)}}" for a, bx, by in path)
    css += f"{pct(t + 0.01)},100%{{transform:translate({x:.1f}px,{y:.1f}px)}}}}"
    css += "@keyframes pad{" + "".join(f"{pct(a)}{{transform:translate({px - 18:.1f}px,{floor + 6}px)}}" for a, px in saves)
    css += f"100%{{transform:translate({saves[-1][1] - 18:.1f}px,{floor + 6}px)}}}}"
    body = f'<g fill="{c.faint}">{"".join(empty)}</g><g fill="{c.accent}">'
    for i, (bx, by, alpha) in enumerate(bricks):
        cls = ""
        if i in hits:
            cls = f' class="k{i}"'
            css += (
                f".k{i}{{animation:h{i} {total:.2f}s infinite step-end}}"
                f"@keyframes h{i}{{0%{{opacity:{alpha:.2f}}}{pct(hits[i])}{{opacity:0}}99.9%{{opacity:{alpha:.2f}}}}}"
            )
        body += f'<rect{cls} x="{bx:.1f}" y="{by:.1f}" width="{size}" height="{size}" rx="{radius}" opacity="{alpha:.2f}"/>'
    body += f'</g><circle class="b" r="{r}" fill="{c.ink}" transform="translate({path[0][1]:.1f},{path[0][2]})"/>'
    body += f'<g class="g" transform="translate({path[0][1] - 18:.1f},{floor + 6})">{ghost(3, c.ink, c.paper)}</g>'
    return svg(h, body, css)


# ---------------------------------------------------------------- departures

def departures(c):
    """Split-flap airport board of the most recently pushed repositories."""
    rng = c.rng("departures")
    cw, rh, left, cols = 25.6, 48, 23, 31
    lines = []
    for r in c.repos[:6]:
        ago = c.days_ago(r["pushed"])
        status = "BOARDING" if ago == 0 else "ON TIME" if ago <= 14 else "DEPARTED"
        lines.append((f"{r['pushed'][5:].replace('-', '.')} {clip(r['name'].upper(), 16):<16} {status}", status))
    h = 66 + len(lines) * rh
    css = ".f{animation:16s step-end infinite}"
    body = f'<rect width="{W}" height="{h}" rx="6" fill="#16181a"/>'
    for label, col in (("DATE", 0), ("PROJECT", 6), ("STATUS", 23)):
        body += text(left + col * cw + 2, 36, label, 16, "#8d9296", SANS, 'letter-spacing="2"')
    flips = {}
    for j, (line, status) in enumerate(lines):
        y = 54 + j * rh
        line = line.ljust(cols)[:cols]
        for i, ch in enumerate(line):
            x = left + i * cw
            body += f'<rect x="{x:.1f}" y="{y}" width="23" height="38" rx="2" fill="#25282b"/>'
            if ch == " ":
                continue
            # Settle left to right, a few wrong letters first; then flip again every 16s.
            n = 3 + (i + j * 2) % 4
            start = round(0.25 + i * 0.05 + j * 0.16, 2)
            for k in range(n):
                key = (round(start + k * 0.11, 2), round(start + (k + 1) * 0.11, 2))
                name = flips.setdefault(key, f"w{len(flips)}")
                wrong = rng.choice("ABCDEFGHKLMNPRSTUVXYZ0123456789")
                body += text(x + 11.5, y + 27, wrong, 25, "#f3f1ea", MONO, f'text-anchor="middle" opacity="0" class="f {name}"')
            name = flips.setdefault((round(start + n * 0.11, 2), None), f"w{len(flips)}")
            # Always a dark board, so the accent has to be the dark-mode one to stay readable.
            color = c.board_accent if status == "BOARDING" and i >= 23 else "#f3f1ea"
            body += text(x + 11.5, y + 27, ch, 25, color, MONO, f'text-anchor="middle" class="f {name}"')
        body += f'<path d="M{left} {y + 19}H{left + cols * cw - 3:.0f}" stroke="#16181a" stroke-width="1.5"/>'
    for (a, b), name in flips.items():
        stop = "100%{opacity:1}" if b is None else f"{b / 16 * 100:.2f}%,100%{{opacity:0}}"
        css += f".{name}{{animation-name:{name}}}@keyframes {name}{{0%{{opacity:0}}{a / 16 * 100:.2f}%{{opacity:1}}{stop}}}"
    return svg(h, body, css)


# ---------------------------------------------------------------- receipt

def receipt(c):
    """A year of work, itemised and printed."""
    w, rng = 460, c.rng("receipt")
    by_lang = {}
    for r in c.repos:
        by_lang[r["lang"] or "Other"] = by_lang.get(r["lang"] or "Other", 0) + 1
    langs = sorted(by_lang.items(), key=lambda kv: -kv[1])[:7]
    active = sum(n > 0 for wk in c.weeks for _, n in wk)
    best = max((d for wk in c.weeks for d in wk), key=lambda d: d[1])
    ink, soft = "#24221e", "#6d685e"
    left, right, y, body = 36, w - 36, 66, ""

    def row(a, b, size=19, fill=ink, extra=""):
        nonlocal body, y
        body += text(left, y, a, size, fill, MONO, extra) + text(right, y, b, size, fill, MONO, f'text-anchor="end" {extra}')
        y += 31

    def rule():
        nonlocal body, y
        body += f'<path d="M{left} {y - 14}H{right}" stroke="{soft}" stroke-dasharray="5 5"/>'
        y += 18

    body += text(w / 2, y, c.profile["displayName"].upper(), 28, ink, MONO, 'text-anchor="middle" font-weight="700"')
    body += text(w / 2, y + 28, "Seoul, KR", 17, soft, MONO, 'text-anchor="middle"')
    y += 76
    row(c.date, f"No.{rng.randint(1000, 9999)}", 17, soft)
    rule()
    for name, n in langs:
        row(f"{n:>2} x {name}", f"{n / len(c.repos) * 100:.0f}%")
    rule()
    row("Active days", active)
    row("Best day", f"{best[1]} on {best[0][5:].replace('-', '/')}")
    row("Public projects", len(c.repos))
    rule()
    y += 6
    row("TOTAL", f"{c.total:,}", 26, ink, 'font-weight="700"')
    body += text(left, y, "contributions, past year", 17, soft)
    y += 34
    x = left
    while x < right - 4:
        bar = rng.choice([2, 2, 3, 5])
        body += f'<rect x="{x}" y="{y}" width="{bar}" height="54" fill="{ink}"/>'
        x += bar + rng.choice([2, 3, 4])
    y += 88
    note = rng.choice(["NO REFUNDS ON COMMITS", "PLEASE COME AGAIN", "BUGS SOLD SEPARATELY", "KEEP FOR YOUR RECORDS"])
    body += text(w / 2, y, note, 17, ink, MONO, 'text-anchor="middle"')
    h = y + 44
    zig = "".join(f"L{px} {h - (14 if i % 2 else 2)}" for i, px in enumerate(range(w - 20, 9, -10)))
    edge = f'<path d="M10 10H{w - 10}V{h - 14}{zig}Z" fill="#fbf9f2" stroke="#d8d3c5"/>'
    css = f".p{{animation:p 5s steps(34) both}}@keyframes p{{from{{transform:translateY(-{h}px)}}to{{transform:none}}}}"
    slot = f'<rect x="0" y="4" width="{w}" height="12" rx="6" fill="{c.ink}"/>'
    return svg(h, f'<g class="p">{edge}{body}</g>{slot}', css, w)


# ---------------------------------------------------------------- skyline

def skyline(c):
    """53 weeks as 53 buildings; lit windows are days with commits. Real moon phase above."""
    rng, h, ground = c.rng("skyline"), 320, 284
    weekly = [sum(n for _, n in w) for w in c.weeks]
    peak, step = max(weekly + [1]), (W - 10) / len(weekly)
    dark = c.mode == "dark"
    bg, wall, off = ("#10141c", "#222a37", "#2f3948") if dark else ("#eef0f2", "#bcc4cd", "#d3d9df")
    body, css = f'<rect width="{W}" height="{h}" rx="6" fill="{bg}"/>', ""
    weather = rng.choice(["clear", "snow" if int(c.date[5:7]) in (12, 1, 2) else "rain", "clear"])
    if weather == "clear":
        for _ in range(46):
            body += (
                f'<circle class="s" style="animation-delay:-{rng.uniform(0, 5):.1f}s" cx="{rng.randint(8, W - 8)}" '
                f'cy="{rng.randint(8, 150)}" r="{rng.choice([0.8, 1.2])}" fill="{c.dim}"/>'
            )
        css += ".s{animation:s 5s infinite}@keyframes s{50%{opacity:.15}}"
    # Moon: phase from days since a known new moon (2000-01-06).
    phase = ((Date.fromisoformat(c.date) - Date(2000, 1, 6)).days % 29.530588) / 29.530588
    mx, my, r, k = rng.randint(120, W - 120), 62, 26, math.cos(2 * math.pi * phase)
    if phase < 0.5:  # waxing: lit on the right
        outer, inner = 1, 0 if k > 0 else 1
    else:
        outer, inner = 0, 1 if k > 0 else 0
    body += f'<circle cx="{mx}" cy="{my}" r="{r}" fill="{off}"/>'
    body += (
        f'<path d="M{mx} {my - r}A{r} {r} 0 0 {outer} {mx} {my + r}'
        f'A{abs(k) * r:.1f} {r} 0 0 {inner} {mx} {my - r}Z" fill="{c.ink if dark else "#ffffff"}"/>'
    )
    # Namsan and N Seoul Tower, so the city is recognisable.
    tx = rng.choice([150, 420, 660])
    body += f'<path d="M{tx - 110} {ground}Q{tx} 140 {tx + 110} {ground}Z" fill="{off}" opacity=".55"/>'
    body += (
        f'<path d="M{tx - 4} 222V140H{tx - 13}L{tx - 10} 124H{tx - 5}V100H{tx - 1}V72H{tx + 1}V100H{tx + 5}'
        f'V124H{tx + 10}L{tx + 13} 140H{tx + 4}V222Z" fill="{wall}"/>'
    )
    # The phantom floats behind the buildings.
    css += (
        ".go{animation:go 38s linear -9s infinite}@keyframes go{from{transform:translate(-50px,128px)}to{transform:translate(890px,128px)}}"
        ".bob{animation:bob 2.6s ease-in-out infinite alternate}@keyframes bob{to{transform:translateY(16px)}}"
    )
    body += f'<g class="go" transform="translate(260,128)"><g class="bob">{ghost(3, c.accent, bg)}</g></g>'
    for i, (week, n) in enumerate(zip(c.weeks, weekly)):
        x, bh = 5 + i * step, 20 + 150 * math.sqrt(n / peak)
        body += f'<rect x="{x:.1f}" y="{ground - bh:.1f}" width="{step - 1.5:.1f}" height="{bh:.1f}" fill="{wall}"/>'
        lit = [cnt > 0 for _, cnt in week]
        for f in range(max(1, int((bh - 8) / 11))):
            for side in range(2):
                on = lit[(f * 2 + side) % len(lit)]
                body += (
                    f'<rect x="{x + 2.6 + side * 5.3:.1f}" y="{ground - bh + 6 + f * 11:.1f}" '
                    f'width="3.6" height="5" fill="{c.accent if on else off}"/>'
                )
    body += f'<path d="M0 {ground}H{W}" stroke="{c.dim}"/>'
    body += text(10, ground + 24, c.weeks[0][0][0][:7].replace("-", "."), 16, c.dim)
    body += text(W - 10, ground + 24, c.date[:7].replace("-", "."), 16, c.dim, MONO, 'text-anchor="end"')
    if weather != "clear":
        snow = weather == "snow"
        for _ in range(70):
            x = rng.randint(0, W)
            shape = f'<circle cx="{x}" cy="-6" r="1.8"' if snow else f'<rect x="{x}" y="-14" width="1" height="11"'
            body += f'{shape} class="r" style="animation-delay:-{rng.uniform(0, 6):.2f}s" fill="{c.dim}"/>'
        css += (
            f".r{{animation:r {6 if snow else 1.1}s linear infinite}}"
            f"@keyframes r{{to{{transform:translate({-30 if snow else 0}px,{ground + 14}px)}}}}"
        )
    return svg(h, body, css)


# ---------------------------------------------------------------- aquarium

def aquarium(c):
    """Every public repository is a fish: recently pushed ones are bigger and faster."""
    rng, h = c.rng("aquarium"), 330
    dark = c.mode == "dark"
    water, sand, weed = ("#0f1a22", "#27313a", "#34505a") if dark else ("#edf4f5", "#dcd8cb", "#a9c4bd")
    body, css = f'<rect width="{W}" height="{h}" rx="6" fill="{water}"/>', ""
    lanes = [34, 72, 110, 148, 186, 224]  # named fish each keep a lane, so names don't collide
    rng.shuffle(lanes)
    for i, r in reversed(list(enumerate(c.repos[:22]))):
        named = i < len(lanes)
        fresh = max(0, 1 - c.days_ago(r["pushed"]) / 90)
        s = 0.8 + (fresh * 0.4 if named else fresh * 0.2) + rng.uniform(-0.15, 0.15)
        y = lanes[i] if named else 26 + rng.random() * 208
        dur = 46 - 18 * fresh + rng.uniform(-5, 5)
        delay, right = rng.uniform(0.15, 0.85) * dur, rng.random() < 0.5
        color = c.accent if named else c.dim
        a, b = (-190, W + 190) if right else (W + 190, -190)
        css += (
            f".f{i}{{animation:f{i} {dur:.1f}s linear -{delay:.1f}s infinite}}"
            f"@keyframes f{i}{{from{{transform:translate({a}px,{y:.0f}px)}}to{{transform:translate({b}px,{y:.0f}px)}}}}"
        )
        still = a + (b - a) * delay / dur
        body += f'<g class="f{i}" transform="translate({still:.0f},{y:.0f})" opacity="{1 if named else 0.4}">'
        body += f'<g transform="scale({s if right else -s:.2f},{s:.2f})"><path class="t" d="M-15 0L-27 -8Q-23 0 -27 8Z" fill="{color}"/>'
        shape = "M18 0Q4 -13 -17 0Q4 13 18 0Z" if i % 3 else "M16 0Q8 -17 -8 -12L-16 0L-8 12Q8 17 16 0Z"
        body += f'<path d="{shape}" fill="{color}"/><circle cx="9" cy="-2" r="1.9" fill="{water}"/></g>'
        if named:
            body += text(-34 if right else 34, 5, clip(r["name"], 20), 15, c.ink, SANS, f'text-anchor="{"end" if right else "start"}"')
        body += "</g>"
    css += ".t{transform-origin:-15px 0;animation:t .5s ease-in-out infinite alternate}@keyframes t{to{transform:scaleX(.6)}}"
    gx = rng.randint(80, W - 120)  # the phantom hides in the sand and peeks out
    body += f'<g transform="translate({gx},{h - 62})"><g class="n">{ghost(3, c.ink, water)}</g></g>'
    css += ".n{animation:n 7s ease-in-out infinite}@keyframes n{0%,55%,100%{transform:translateY(34px)}70%,90%{transform:none}}"
    body += f'<path d="M0 {h}V{h - 26}Q140 {h - 46} 300 {h - 26}T620 {h - 28}T{W} {h - 30}V{h}Z" fill="{sand}"/>'
    for _ in range(7):
        x, n = rng.randint(30, W - 30), rng.randint(3, 6)
        curve = "".join(f"q{9 if k % 2 else -9} -9 0 -18" for k in range(n))
        body += (
            f'<path class="w" style="animation-delay:-{rng.uniform(0, 4):.1f}s;transform-origin:{x}px {h - 22}px" '
            f'd="M{x} {h - 22}{curve}" fill="none" stroke="{weed}" stroke-width="5" stroke-linecap="round"/>'
        )
    css += ".w{animation:w 4s ease-in-out infinite alternate}@keyframes w{from{transform:skewX(-7deg)}to{transform:skewX(7deg)}}"
    for _ in range(12):
        body += (
            f'<circle class="u" style="animation-delay:-{rng.uniform(0, 9):.1f}s" cx="{rng.randint(20, W - 20)}" cy="{h}" '
            f'r="{rng.choice([2, 3, 4])}" fill="none" stroke="{c.dim}" opacity=".6"/>'
        )
    css += f".u{{animation:u 9s linear infinite}}@keyframes u{{to{{transform:translateY(-{h + 10}px)}}}}"
    return svg(h, body, css)


# ---------------------------------------------------------------- metro

def metro(c):
    """Recently pushed repositories as stops on a metro line; the phantom rides it."""
    rng, h = c.rng("metro"), 330
    stops, levels = c.repos[:7], [110, 200]
    xs = [75 + i * 690 / max(1, len(stops) - 1) for i in range(len(stops))]
    lv = [rng.randrange(2) for _ in xs]
    pts = [(0, levels[lv[0]], False)]
    for i, x in enumerate(xs):
        y = levels[lv[i]]
        pts.append((x, y, True))
        if i + 1 < len(xs) and lv[i + 1] != lv[i]:
            mid, dy = (x + xs[i + 1]) / 2, levels[lv[i + 1]] - y
            pts += [(mid - 30, y, False), (mid + 30, y + dy, False)]
    pts.append((W, pts[-1][1], False))
    line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y, _ in pts)
    other = "#59636e" if c.mode == "dark" else "#b8bec6"
    ox = rng.choice([250, 455, 560])
    body = f'<path d="M0 {h - 42}Q210 {h - 10} 420 {h - 30}T{W} {h - 30}" fill="none" stroke="{c.faint}" stroke-width="16"/>'
    body += f'<path d="M{ox} 0V90L{ox + 70} 160V{h}" fill="none" stroke="{other}" stroke-width="5" opacity=".55"/>'
    body += text(14, h - 8, "HAN RIVER", 14, c.dim, SANS, 'letter-spacing="3"')
    body += f'<path d="{line}" fill="none" stroke="{c.accent}" stroke-width="9" stroke-linejoin="round"/>'
    for i, (r, x) in enumerate(zip(stops, xs)):
        y, up = levels[lv[i]], lv[i] == 0  # names sit on the outer side, off the line
        body += f'<circle cx="{x:.1f}" cy="{y}" r="9" fill="{c.paper}" stroke="{c.ink}" stroke-width="3.5"/>'
        halo = f'text-anchor="middle" stroke="{c.paper}" stroke-width="5" paint-order="stroke"'
        body += text(x, y - 44 if up else y + 38, clip(r["name"], 13), 15, c.ink, SANS, halo + ' font-weight="600"')
        body += text(x, y - 25 if up else y + 56, r["lang"] or "Docs", 14, c.dim, SANS, halo)
    # Ride along the same points, pausing at each stop.
    speed, pause = 85, 1.1
    length = sum(math.dist(p[:2], q[:2]) for p, q in zip(pts, pts[1:]))
    total, now, last, keys = length / speed + pause * len(xs), 0.0, pts[0], []
    for p in pts:
        now += math.dist(p[:2], last[:2]) / speed
        last = p
        pos = f"{{transform:translate({p[0] - 18:.1f}px,{p[1] - 18}px)}}"
        keys.append(f"{now / total * 100:.2f}%{pos}")
        if p[2]:
            now += pause
            keys.append(f"{now / total * 100:.2f}%{pos}")
    css = f".g{{animation:g {total:.1f}s linear infinite}}@keyframes g{{{''.join(keys)}}}"
    body += f'<g class="g" transform="translate({xs[0] - 18:.1f},{levels[lv[0]] - 18})">{ghost(3, c.ink, c.paper)}</g>'
    return svg(h, body, css)


SCENES = {f.__name__: f for f in (breakout, departures, receipt, skyline, aquarium, metro)}
