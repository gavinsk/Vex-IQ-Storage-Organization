"""Draw images/pins-standoffs/pin-caddy.svg in the VEX parts-poster style.

Geometry traced from Gavin's overhead photo (docs/pin-caddy-overhead-IMG_2592.jpeg,
750x1000 preview, box at x 62-612, y 55-840). Units = VEX SVG units (72 per inch).
Gavin measured the box: 3.34 in x 4.64 in (x 0.9 in tall). The pins inside are VEX SVGs
at true size, so they look bigger than in the photo (they sit below the lid).
"""
import re, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOX_W_IN, BOX_H_IN = 3.34, 4.64   # measured by Gavin
KX = BOX_W_IN * 72 / 550           # units per photo pixel, across
KY = BOX_H_IN * 72 / 785           # units per photo pixel, down
K = (KX + KY) / 2                  # for round things
PAD = 6                            # margin around the box

def u(v):               # photo px -> units (sizes of round things)
    return round(v * K, 2)

def ux(v):
    return round(v * KX, 2)

def uy(v):
    return round(v * KY, 2)

def comp(name):
    x0, y0, x1, y1 = comps[name]
    return ux(x0), uy(y0), ux(x1), uy(y1)

def load(rel, prefix):
    """Inner markup + viewBox of a VEX SVG, class names made unique."""
    s = (ROOT / "images" / rel).read_text()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    style = re.search(r"<style>(.*?)</style>", s, re.S).group(1)
    style = re.sub(r"\.([a-z])\b", rf".{prefix}\1", style)
    body = re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1)
    body = re.sub(r"<defs>.*?</defs>", "", body, flags=re.S)
    body = re.sub(r'class="([a-z])"', rf'class="{prefix}\1"', body)
    w, h = (float(x) for x in vb.split()[2:])
    return style, body, w, h

parts = {
    "blue": load("pins-standoffs/1x1-connector-pin.svg", "p1"),
    "dark": load("pins-standoffs/2x2-connector-pin.svg", "p2"),
    "gray": load("pins-standoffs/1x2-connector-pin.svg", "p3"),
}
defs = []
for key, (style, body, w, h) in parts.items():
    defs.append(f'<symbol id="{key}" viewBox="0 0 {w} {h}">{body}</symbol>')

def place(key, cx, cy, angle=0, scale=1.0):
    _, _, w, h = parts[key]
    w2, h2 = w * scale, h * scale
    return (f'<use href="#{key}" xlink:href="#{key}" x="{-w2/2:.2f}" y="{-h2/2:.2f}" width="{w2:.2f}" height="{h2:.2f}" '
            f'transform="translate({cx:.2f} {cy:.2f}) rotate({angle})"/>')

out = []
BW, BH = ux(550), uy(785)
# hinge tabs (left) and side rib (right), drawn under the box
out.append(f'<rect class="lid" x="{ux(-8)}" y="{uy(295)}" width="{ux(14)}" height="{uy(210)}" rx="2"/>')
out.append(f'<rect class="lid" x="{ux(544)}" y="{uy(130)}" width="{ux(12)}" height="{uy(570)}" rx="2"/>')
# latch (bottom centre) with its hole
out.append(f'<rect class="lid" x="{ux(245)}" y="{uy(775)}" width="{ux(75)}" height="{uy(28)}" rx="4"/>')
out.append(f'<ellipse class="hole" cx="{ux(282)}" cy="{uy(793)}" rx="{u(20)}" ry="{u(5)}"/>')
# box body
out.append(f'<rect class="box" x="0" y="0" width="{BW}" height="{BH}" rx="7"/>')

# compartments (photo px, relative to the box corner)
comps = {
    "top":   (23, 30, 523, 207),
    "m1":    (23, 220, 353, 385),
    "m2":    (23, 400, 353, 575),
    "bl":    (23, 585, 353, 760),
    "ru":    (366, 220, 528, 475),
    "rl":    (366, 490, 528, 760),
}
for x0, y0, x1, y1 in comps.values():
    out.append(f'<rect class="comp" x="{ux(x0)}" y="{uy(y0)}" width="{ux(x1-x0)}" height="{uy(y1-y0)}" rx="3"/>')

random.seed(7)
# top: a pile of blue 1x1 connector pins
x0, y0, x1, y1 = comp("top")
rows, cols = 3, 5
for r in range(rows):
    for c in range(cols):
        cx = x0 + 22 + c * (x1 - x0 - 44) / (cols - 1) + random.uniform(-3, 3) + (12 if r % 2 else 0)
        cy = y0 + 16 + r * (y1 - y0 - 32) / (rows - 1) + random.uniform(-2, 2)
        if cx > x1 - 18:
            continue
        out.append(place("blue", cx, cy, random.choice([0, 15, -20, 75, 90, -70, 30])))
# m1: dark 2x2 connector pins
x0, y0, x1, y1 = comp("m1")
for i, (dx, dy, a) in enumerate([(0.42, 0.32, 0), (0.52, 0.70, 3)]):
    out.append(place("dark", x0 + dx * (x1 - x0), y0 + dy * (y1 - y0), a))
# ru: light-gray pins, standing at angles
x0, y0, x1, y1 = comp("ru")
for dx, dy, a in [(0.5, 0.28, 55), (0.5, 0.72, 60)]:
    out.append(place("gray", x0 + dx * (x1 - x0), y0 + dy * (y1 - y0), a))
# m2: cable anchor (tab with a hole, pin below)
x0, y0, x1, y1 = comp("m2")
ax, ay = x0 + 0.38 * (x1 - x0), y0 + 0.15 * (y1 - y0)
out.append(f'<rect class="anchorpin" x="{ax+u(26)}" y="{ay+u(110)}" width="{u(26)}" height="{u(40)}" rx="2"/>')
out.append(f'<path class="anchor" d="M{ax} {ay+u(125)} V{ay+u(35)} a{u(39)} {u(35)} 0 0 1 {u(78)} 0 V{ay+u(125)} Z"/>')
out.append(f'<circle class="hole" cx="{ax+u(39)}" cy="{ay+u(35)}" r="{u(15)}"/>')
out.append(f'<path class="edge" d="M{ax+u(6)} {ay+u(112)} H{ax+u(72)}"/>')
# bl: black rubber shaft collars (round, square shaft hole)
x0, y0, x1, y1 = comp("bl")
for dx, dy in [(0.18, 0.3), (0.42, 0.25), (0.68, 0.3), (0.86, 0.6), (0.3, 0.72), (0.58, 0.72)]:
    cx, cy, r = x0 + dx * (x1 - x0), y0 + dy * (y1 - y0), u(30)
    out.append(f'<circle class="collar" cx="{cx:.2f}" cy="{cy:.2f}" r="{r}"/>')
    s = u(15)
    out.append(f'<rect class="shafthole" x="{cx-s/2:.2f}" y="{cy-s/2:.2f}" width="{s}" height="{s}" '
               f'transform="rotate({random.choice([0, 20, 45])} {cx:.2f} {cy:.2f})"/>')
# rl: black washers
x0, y0, x1, y1 = comp("rl")
for dx, dy in [(0.3, 0.17), (0.72, 0.17), (0.3, 0.42), (0.72, 0.45), (0.3, 0.7), (0.72, 0.75), (0.42, 0.9)]:
    cx, cy = x0 + dx * (x1 - x0), y0 + dy * (y1 - y0)
    out.append(f'<circle class="washer" cx="{cx:.2f}" cy="{cy:.2f}" r="{u(22)}"/>')
    out.append(f'<circle class="hole" cx="{cx:.2f}" cy="{cy:.2f}" r="{u(10)}"/>')

# clear lid over everything: light tint + lid rim
out.append(f'<rect class="glass" x="0" y="0" width="{BW}" height="{BH}" rx="7"/>')
out.append(f'<rect class="rim" x="{ux(8)}" y="{uy(8)}" width="{ux(534)}" height="{uy(769)}" rx="5"/>')

style = "".join(p[0] for p in parts.values()) + (
    ".box{fill:#eef3f6;stroke:#000;stroke-width:1.4}"
    ".lid{fill:#dfe6ea;stroke:#000;stroke-width:1}"
    ".comp{fill:#f8fbfc;stroke:#000;stroke-width:1}"
    ".glass{fill:#cfe0ea;fill-opacity:.18;stroke:none}"
    ".rim{fill:none;stroke:#8a9aa3;stroke-width:.8}"
    ".hole{fill:#fff;stroke:#000;stroke-width:.8}"
    ".collar{fill:#3a3d3d;stroke:#000;stroke-width:1}"
    ".shafthole{fill:#fff;stroke:#000;stroke-width:.8}"
    ".washer{fill:#555959;stroke:#000;stroke-width:1}"
    ".anchor{fill:#d9d6c9;stroke:#000;stroke-width:1}"
    ".anchorpin{fill:#cfccbf;stroke:#000;stroke-width:1}"
    ".edge{fill:none;stroke:#000;stroke-width:.8}"
)
W, H = BW + 2 * PAD + u(16), BH + 2 * PAD + u(20)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
       f'viewBox="0 0 {W:.2f} {H:.2f}" width="{W:.2f}" height="{H:.2f}">'
       f'<defs><style>{style}</style>{"".join(defs)}</defs>'
       f'<g transform="translate({PAD + u(8):.2f} {PAD})">' + "".join(out) + "</g></svg>\n")
(ROOT / "images/pins-standoffs/pin-caddy.svg").write_text(svg)
print(f"{W:.0f} x {H:.0f} units ({W*0.3528:.0f} x {H*0.3528:.0f} mm)")
