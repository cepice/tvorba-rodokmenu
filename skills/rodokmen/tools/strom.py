#!/usr/bin/env python3
"""Rodinný strom „motýlek“ jako klikací SVG pro web: předci na východ (polovina vějíře),
potomci přímé linie na západ, sourozenci a příbuzní (SIDE) na sever v bublinách.
Použití: strom.py <out_file.svg> --web <hrefs.json> --root <k>   (volá ho export_web.py pro každou osobu)
         strom.py <out_file.svg> --root <k>                     (bez odkazů, jen prohlédnutí)
Volitelné generace: --gen <n> počet prstenců předků (výchozí 7), --depth <n> počet prstenců potomků (výchozí 7)."""
import html, json, math, os, re, sys
if sys.argv[1:2] in (["-h"], ["--help"]):
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = "--web" in sys.argv
HREFS = {int(k): v for k, v in json.load(open(sys.argv[sys.argv.index("--web") + 1])).items()} if WEB else {}
K = int(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else 1
GEN = int(sys.argv[sys.argv.index("--gen") + 1]) if "--gen" in sys.argv else 7
DEPTH = int(sys.argv[sys.argv.index("--depth") + 1]) if "--depth" in sys.argv else 7

ns = {}
exec(open(os.path.join(ROOT, "data", "osoby.py"), encoding="utf-8-sig").read(), ns)
P, SIDE, LINES = ns["P"], ns.get("SIDE", []), ns.get("LINES", {})


def gen(k):
    return k.bit_length() - 1


# Předek v rodokmenu vícekrát (SAME = {alias: hlavní číslo}): zrcadlíme celé větve jako ve fan_chart.py.
SAME = ns.get("SAME", {})
for _a, _c in sorted(SAME.items()):
    for _k in sorted(P):
        _d = gen(_k) - gen(_c)
        if _d >= 0 and _k >> _d == _c:
            _t = (_a << _d) | (_k - (_c << _d))
            if _d == 0 or _t not in P:
                P[_t] = P[_k]
            if _k in HREFS:
                HREFS.setdefault(_t, HREFS[_k])

W = H = 5400
CX = CY = 2700
RINGS = [(0, 240), (240, 440), (440, 650), (650, 880), (880, 1100), (1100, 1380),
         (1380, 1640), (1640, 1870), (1870, 2010), (2010, 2130), (2130, 2240)]
BASE = {8: "#EFB45F", 9: "#F09A78", 10: "#E58AA6", 11: "#B99AE0",
        12: "#86B8E8", 13: "#6FCBB9", 14: "#9CD17A", 15: "#D3D46A"}
LIGHT = {3: 0.0, 4: 0.18, 5: 0.32, 6: 0.44, 7: 0.55, 8: 0.64, 9: 0.72, 10: 0.78}
SIDE_COL = {0: "#E9DFCF", 1: "#D6E2EC"}
EMPTY, FONT = "#ECE8E0", "Helvetica Neue, Helvetica, Arial, sans-serif"
TANG_F = {1: 40, 2: 34, 3: 30, 4: 27, 5: 24, 6: 21, 7: 18}          # tečné písmo podle prstence
RAD_F = {1: 34, 2: 28, 3: 24, 4: 20, 5: 17, 6: 14, 7: 12}           # radiální písmo (max)


def mix(hex_, t):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(round(c + (255 - c) * t) for c in (r, g, b))


def years(y):
    y = (y or "").strip()
    ys = re.findall(r"\d{4}", y)
    if not ys:
        return ""
    approx = "≈" if re.match(r"^(asi|≈)", y) else ""
    head, dash, tail = y.partition("–")
    if len(ys) == 1:
        return approx + ys[0] + ("–?" if dash else "")
    second = "?" if "před" in tail else ("po " if re.search(r"\bpo\b", tail) else "") + \
        ("≈" if re.search(r"(asi|≈)", tail) else "") + ys[-1]
    return f"{approx}{ys[0]}–{second}"


def pt(r, a):
    t = math.radians(a)
    return CX + r * math.sin(t), CY - r * math.cos(t)


def sector(r0, r1, a0, a1):
    large = 1 if a1 - a0 > 180 else 0
    x0, y0 = pt(r1, a0); x1, y1 = pt(r1, a1); x2, y2 = pt(r0, a1); x3, y3 = pt(r0, a0)
    if r0 == 0:
        return f"M{CX},{CY} L{x0:.1f},{y0:.1f} A{r1},{r1} 0 {large} 1 {x1:.1f},{y1:.1f} Z"
    return (f"M{x0:.1f},{y0:.1f} A{r1},{r1} 0 {large} 1 {x1:.1f},{y1:.1f} "
            f"L{x2:.1f},{y2:.1f} A{r0},{r0} 0 {large} 0 {x3:.1f},{y3:.1f} Z")


def color(k):
    """Barva osoby stejná jako ve vějíři (podle její generace v celém stromu, ne podle prstence tady)."""
    g = gen(k)
    p = P.get(k)
    if p is None or p.get("st") == "unk":
        return EMPTY
    if g == 0:
        return "#5B4A3A"
    if g <= 2:
        return SIDE_COL[(k >> (g - 1)) & 1]
    c = mix(BASE.get(k >> (g - 3), "#E9DFCF"), LIGHT.get(min(g, 10), 0.6))
    return mix(c, 0.45) if p.get("st") in ("prob", "mh") else c


def fit(text, avail, fmax, fmin):
    return max(fmin, min(fmax, avail / (0.56 * max(len(text), 1))))


paths, defs, texts, links = [], [], [], []

# ---------- střed ----------
p = P[K]
paths.append(f'<circle cx="{CX}" cy="{CY}" r="240" fill="#5B4A3A" stroke="#fff" stroke-width="3"/>')
links.append(f'<a href="{HREFS.get(K, "#")}"><title>{html.escape(p["n"])}</title><circle cx="{CX}" cy="{CY}" r="240"/></a>')
fs_c = min(40, 430 / (0.58 * max(len(p["n"]), 1)))
texts.append(f'<text x="{CX}" y="{CY - 8}" text-anchor="middle" font-size="{fs_c:.1f}" font-weight="700" fill="#FFF8EE">{html.escape(p["n"])}</text>')
texts.append(f'<text x="{CX}" y="{CY + 44}" text-anchor="middle" font-size="32" fill="#F1E3CF">{html.escape(years(p.get("y")))}</text>')


def arc_label(k, a0, a1, r0, r1, ring, big=False):
    """Popis sektoru: tečně po oblouku, když je místo, jinak radiálně."""
    p = P.get(k)
    if not p:
        return [], []
    out_d, out_t = [], []
    name, yrs, st = p["n"], years(p.get("y")), p.get("st")
    unknown = st == "unk"
    style = 'font-style="italic" fill="#8A8278"' if unknown else ('font-style="italic" fill="#2B2620"' if st in ("prob", "mh") else 'fill="#1F1A15"')
    am = (a0 + a1) / 2
    rm = (r0 + r1) / 2
    span = a1 - a0
    arc_len = math.radians(span) * rm
    depth = (r1 - r0) - 20
    if arc_len > 12 * max(len(name), 8) or big:   # tangenciální text
        lines = []
        if k in LINES:
            lines.append((LINES[k][0].upper(), 20, 'font-weight="700" letter-spacing="3" fill="#5A4632"'))
        fs = fit(name, arc_len, TANG_F.get(ring, 16), 13)
        lines.append((name, fs, f'font-weight="600" {style}'))
        if yrs:
            lines.append((yrs, min(fs * 0.75, 26), style))
        gap = [s * 1.25 for _, s, _ in lines]
        total = sum(gap)
        bottom = 90 < (am % 360) < 270
        cur = rm + total / 2
        order = []
        for (t, s, a), h in zip(lines, gap):
            cur -= h
            order.append((t, s, a, cur + h * 0.28))
        if bottom:
            radii = [o[3] for o in order][::-1]
            order = [(t, s, a, r + s * 0.55) for (t, s, a, _), r in zip(order, radii)]
        for j, (t, s, a, r) in enumerate(order):
            pid = f"sp{k}_{j}"
            pad = min(3.0, span * 0.04)
            b0, b1 = a0 + pad, a1 - pad
            arc = math.radians(b1 - b0) * r
            s = min(s, arc / (0.56 * max(len(t), 1)))
            if bottom:
                xa, ya = pt(r, b1); xb, yb = pt(r, b0)
                d = f"M{xa:.1f},{ya:.1f} A{r:.1f},{r:.1f} 0 {1 if b1 - b0 > 180 else 0} 0 {xb:.1f},{yb:.1f}"
            else:
                xa, ya = pt(r, b0); xb, yb = pt(r, b1)
                d = f"M{xa:.1f},{ya:.1f} A{r:.1f},{r:.1f} 0 {1 if b1 - b0 > 180 else 0} 1 {xb:.1f},{yb:.1f}"
            out_d.append(f'<path id="{pid}" d="{d}" fill="none"/>')
            out_t.append(f'<text font-size="{s:.1f}" {a}><textPath href="#{pid}" startOffset="50%" text-anchor="middle">{html.escape(t)}</textPath></text>')
    else:   # radiální text (úzké sektory)
        fmax = RAD_F.get(ring, 11)
        f1 = fit(name, depth, fmax, fmax * 0.55)
        f2 = fit(yrs, depth, fmax * 0.85, fmax * 0.5) if yrs else 0
        two = yrs and arc_len >= (f1 + f2) * 1.15
        if not two:
            f1 = min(f1, arc_len / 1.25)
        rot = am - 90 if (am % 360) < 180 else am + 90
        x, y = pt(rm, am)
        tw = f'transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f})"'
        if two:
            h = (f1 + f2) * 1.08
            out_t.append(f'<g {tw}><text y="{-h / 2 + f1 * 0.85:.1f}" text-anchor="middle" font-size="{f1:.1f}" font-weight="600" {style}>{html.escape(name)}</text>'
                         f'<text y="{h / 2 - f2 * 0.15:.1f}" text-anchor="middle" font-size="{f2:.1f}" {style}>{html.escape(yrs)}</text></g>')
        else:
            out_t.append(f'<g {tw}><text y="{f1 * 0.35:.1f}" text-anchor="middle" font-size="{f1:.1f}" font-weight="600" {style}>{html.escape(name)}</text></g>')
    return out_d, out_t


# ---------- předci na východ ----------
E0, E1 = 6.0, 174.0   # východní polovina vějíře (0° = sever, 90° = východ, 180° = jih)
for g in range(1, GEN + 1):
    n = 1 << g
    span = (E1 - E0) / n
    r0, r1 = RINGS[g]
    for i in range(n):
        k = (K << g) + i
        a0 = E0 + i * span
        a1 = a0 + span
        has = k in P
        if not has and g > 2:
            continue                      # prázdné buňky kreslíme jen u rodičů/prarodičů
        paths.append(f'<path d="{sector(r0, r1, a0, a1)}" fill="{color(k)}" stroke="#FBF8F2" stroke-width="{3 if g < 6 else 1.6}"/>')
        if has:
            if k in HREFS:
                links.append(f'<a href="{HREFS[k]}"><title>{html.escape(P[k]["n"])}</title><path d="{sector(r0, r1, a0, a1)}"/></a>')
            d, t = arc_label(k, a0, a1, r0, r1, ring=g, big=(g <= 2))
            defs += d
            texts += t

# ---------- potomci přímé linie na západ ----------
d = 1
cur = K >> 1
while cur >= 1 and cur in P and d <= DEPTH:
    r0, r1 = RINGS[d]
    span = max(24.0, 100.0 * (0.86 ** (d - 1)))
    a0 = 270 - span / 2
    a1 = 270 + span / 2
    paths.append(f'<path d="{sector(r0, r1, a0, a1)}" fill="{color(cur)}" stroke="#FBF8F2" stroke-width="3"/>')
    if cur in HREFS:
        links.append(f'<a href="{HREFS[cur]}"><title>{html.escape(P[cur]["n"])}</title><path d="{sector(r0, r1, a0, a1)}"/></a>')
    dd, tt = arc_label(cur, a0, a1, r0, r1, ring=d, big=True)
    defs += dd
    texts += tt
    cur >>= 1
    d += 1

# ---------- sourozenci a příbuzní (SIDE) na sever v bublinách ----------
sibs, others = [], []
for s in SIDE:
    if s.get("k") != K:
        continue
    t = s.get("t", "") or ""
    if re.search(r"manžel(?:ka)?\b", t[:80]):   # vztah se uvádí hned na začátku textu
        continue                        # manžel/manželka patří k páru, ne mezi sourozence
    (sibs if re.search(r"\bsestr|bratr|sourozenc", t) else others).append(s)
bubbles = sibs + others
if bubbles:
    y_b = 440
    br = 135 if len(bubbles) <= 4 else 115
    sp = 2 * br + 70
    n = len(bubbles)
    xs = [CX + (i - (n - 1) / 2) * sp for i in range(n)]
    paths.append(f'<line x1="{CX}" y1="{CY - 240}" x2="{CX}" y2="{y_b + br}" stroke="#C9BFAF" stroke-width="2.5"/>')
    texts.append(f'<text x="{CX}" y="{y_b - br - 90}" text-anchor="middle" font-size="46" letter-spacing="4" fill="#8A8278">SOUROZENCI A PŘÍBUZNÍ</text>')
    href = HREFS.get(K, "#") + "#prybuzni"
    for i, s in enumerate(bubbles):
        bx = xs[i]
        col = mix(SIDE_COL[0], 0.5) if s in others else SIDE_COL[i % 2]
        nm = s["n"]
        words = nm.split()
        line1, line2 = nm, ""
        if len(words) > 1 and len(nm) > 16:
            cut = len(words) // 2
            line1, line2 = " ".join(words[:cut]), " ".join(words[cut:])
        paths.append(f'<circle cx="{bx:.0f}" cy="{y_b}" r="{br}" fill="{col}" stroke="#FBF8F2" stroke-width="3"/>')
        links.append(f'<a href="{href}"><title>{html.escape(nm)}: {html.escape((s.get("t") or "")[:180])}</title><circle cx="{bx:.0f}" cy="{y_b}" r="{br}"/></a>')
        f = 24 if len(line1) <= 16 else 20
        y1 = y_b - 10 if line2 else y_b + 8
        texts.append(f'<text x="{bx:.0f}" y="{y1}" text-anchor="middle" font-size="{f}" font-weight="600" fill="#1F1A15">{html.escape(line1)}</text>')
        if line2:
            texts.append(f'<text x="{bx:.0f}" y="{y_b + 26}" text-anchor="middle" font-size="20" font-weight="600" fill="#1F1A15">{html.escape(line2)}</text>')
        texts.append(f'<text x="{bx:.0f}" y="{y_b + br - 26}" text-anchor="middle" font-size="19" fill="#7A6B5B">na kartě →</text>')

# ---------- popisky směrů ----------
texts.append(f'<text x="{CX + 1990}" y="{CY + 20}" text-anchor="middle" font-size="64" letter-spacing="8" fill="#6B5A48">PŘEDCI</text>')
texts.append(f'<text x="{CX - 1990}" y="{CY + 20}" text-anchor="middle" font-size="64" letter-spacing="8" fill="#6B5A48">POTOMCI</text>')

OUT = os.path.abspath(sys.argv[1])
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{FONT}" class="fan">'
    f'<rect width="{W}" height="{H}" fill="#FBF8F2"/><defs>{"".join(defs)}</defs>'
    f'{"".join(paths)}{"".join(texts)}<g class="fan-links">{"".join(links)}</g></svg>')
print(OUT, len(links), "odkazů, předci", GEN, "generací, potomci", d - 1, "generací" + (", bubliny " + str(len(bubbles)) if bubbles else ""))
