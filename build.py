"""Generate the profile SVGs (hero + one row per project) into ./assets.

    "G:/Big Projects/Useful for AGENTS/arsenal/.venv/Scripts/python.exe" build.py

Fonts (Newsreader Display, Geist, Geist Mono; all OFL) are subset to the glyphs used and embedded.
Every illustration is procedural (see "scenes"). The crew stand in avatar tiles: a file named
assets/icons/<name>.svg|png|webp (name = hermes, claude, codex, critic, tests) is embedded as is;
without one, the built-in pixel sprite is drawn.
Motion is CSS inside the SVG and switches off under prefers-reduced-motion.
"""
import base64
import io
import math
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
FONTS = HERE.parent / "arsenal/vendor/fonts/desktop"
FACES = {
    "serif": FONTS / "newsreader/NewsreaderDisplay-Medium.ttf",
    "serifi": FONTS / "newsreader/NewsreaderDisplay-Italic.ttf",
    "sans": FONTS / "geist/Geist-Regular.ttf",
    "mono": FONTS / "geist-mono/GeistMono-Regular.ttf",
    "monob": FONTS / "geist-mono/GeistMono-Bold.ttf",
}
_fonts = {k: TTFont(p) for k, p in FACES.items()}

P = dict(bg="#040B0E", panel="#071419", panel2="#0B1F25", line="#15333B", ink="#EAF7F4", dim="#9DBAB5",
         faint="#5E7E7A", tq="#2DD4BF", tq2="#7FF5E3", cyan="#22D3EE", gold="#E8C47C", coral="#FF8F70")

ROLE = "AI / ML ENGINEER  ·  DATA SCIENTIST"
CITY = "YEREVAN, AM"
TAG = "Machine learning, LLM agents and data science, end to end."
FOCUS = ["ai / ml engineering", "data science", "agentic systems", "evals & benchmarks"]

CARDS = [
    dict(slug="noetrix", scene="library", n="02", kicker="RETRIEVAL", title="Noetrix",
         short="Cited answers over your own documents, or an honest “not in corpus”.",
         stack="Python · FastAPI · ChromaDB · bm25s"),
    dict(slug="argus", scene="globe", n="03", kicker="MULTI-AGENT", title="Argus",
         short="Web research you can check: plan gate, verbatim quotes, a judge that cuts.",
         stack="Python · LangGraph · Telegram"),
    dict(slug="tokenizer", scene="surgery", n="04", kicker="ARMENIAN NLP · TEAM PROJECT", title="Tokenizer surgery",
         short="An Armenian vocabulary grafted onto Qwen2.5, recovered with LoRA.",
         stack="Python · Qwen2.5 · BPE · LoRA"),
    dict(slug="thesis", scene="manuscript", n="01", kicker="ARMENIAN NLP · THESIS", title="Participle punctuation",
         short="LLM-to-student distillation for Armenian punctuation.",
         stack="BiLSTM · mBERT ensemble · knowledge distillation"),
    dict(slug="pulse", scene="crm", n="05", kicker="MARKETING ANALYTICS · TEAM PROJECT · BACKEND", title="Pulse",
         short="A CRM that turns free users into paid ones: segments, A/B tests, live KPIs.",
         stack="Python · FastAPI · PostgreSQL · Streamlit · Docker"),
    dict(slug="intellix", scene="tower", n="06", kicker="AGENTIC DATA SCIENCE · NOVUS OPUS", title="Intellix",
         short="A data-science team of agents that shows its work: every number traces to a cell.",
         stack="Python · PostgreSQL · Docker sandboxes · Rust · Telegram"),
]

HW, HH = 1200, 650        # hero
ROW_W, ROW_H = 1200, 200  # project row
ART_W, ART_H = 330, 180   # illustration box in a row


# ---------------------------------------------------------------- primitives

def width(face, text, size):
    f = _fonts[face]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in text) * size / upm


def fit(face, text, size, max_w):
    while width(face, text, size) > max_w:
        size -= 0.5
    return size


def font_css(used):
    rules = []
    for face, chars in sorted(used.items()):
        opts = subset.Options()
        opts.flavor = "woff2"
        f = TTFont(FACES[face])
        s = subset.Subsetter(opts)
        s.populate(text="".join(chars))
        s.subset(f)
        f.flavor = "woff2"
        buf = io.BytesIO()
        f.save(buf)
        rules.append(f"@font-face{{font-family:'{face}';src:url(data:font/woff2;base64,"
                     f"{base64.b64encode(buf.getvalue()).decode()}) format('woff2')}}")
    return "".join(rules)


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.defs, self.items, self.used, self.css = w, h, [], [], {}, []

    def text(self, x, y, s, face, size, fill, spacing=0, anchor="start", opacity=1, cls=None):
        cmap = _fonts[face].getBestCmap()
        for c in s:
            if not c.isspace() and ord(c) not in cmap:
                raise ValueError(f"{face} has no glyph for {c!r}")
        self.used.setdefault(face, set()).update(s)
        attrs = (f' letter-spacing="{spacing}"' if spacing else "") + (f' opacity="{opacity}"' if opacity != 1 else "")
        attrs += f' class="{cls}"' if cls else ""
        self.items.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{face}" font-size="{size}" fill="{fill}"'
                          f' text-anchor="{anchor}" xml:space="preserve"{attrs}>{escape(s)}</text>')

    def raw(self, s):
        self.items.append(s)

    def defn(self, s):
        if s not in self.defs:
            self.defs.append(s)

    def anim(self, css):
        if css not in self.css:
            self.css.append(css)

    def render(self):
        motion = "".join(self.css)
        style = font_css(self.used) + motion + ("@media (prefers-reduced-motion:reduce){*{animation:none!important}}" if motion else "")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
                f"<defs><style>{style}</style>{''.join(self.defs)}</defs>{''.join(self.items)}</svg>")


def lingrad(id_, stops, x1=0, y1=0, x2=1, y2=0):
    st = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    return f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>'


def radgrad(id_, cx, cy, r, color, a):
    return (f'<radialGradient id="{id_}" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{color}" stop-opacity="{a}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')


def frame(s, rx=16, glow=("85%", "0%", "70%", .22)):
    s.defn(radgrad("glow", glow[0], glow[1], glow[2], P["tq"], glow[3]))
    s.defn(lingrad("edge", [(0, P["tq2"], .55), (.4, P["line"], 1), (1, P["line"], 1)], 0, 0, .6, 1))
    s.raw(f'<rect width="{s.w}" height="{s.h}" rx="{rx}" fill="{P["panel"]}"/>')
    s.raw(f'<rect width="{s.w}" height="{s.h}" rx="{rx}" fill="url(#glow)"/>')
    s.raw(f'<rect x=".75" y=".75" width="{s.w - 1.5}" height="{s.h - 1.5}" rx="{rx - .5}" fill="none" stroke="url(#edge)" stroke-width="1.5"/>')


# ---------------------------------------------------------------- scenes
# A scene is a list of primitives in a (w, h) box:
#   poly(pts, fill, op, stroke) | circle(c, r, fill, op) | line(pts, stroke, op, sw) | label(p, s, size, fill)
# glow=True marks the bright "signal" elements.

def poly(pts, fill, op=1, stroke=None, glow=False):
    return dict(t="poly", pts=pts, fill=fill, op=op, stroke=stroke, glow=glow)


def circle(c, r, fill, op=1, glow=False):
    return dict(t="circle", c=c, r=r, fill=fill, op=op, glow=glow)


def line(pts, stroke, op=1, sw=1, dash=False):
    return dict(t="line", pts=pts, stroke=stroke, op=op, sw=sw, dash=dash, glow=False)


def label(p, s, size, fill, anchor="middle", rot=0):
    return dict(t="text", p=p, s=s, size=size, fill=fill, anchor=anchor, rot=rot, glow=False)


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def group(children, cls=None, css=None, style=None):
    """Children drawn inside one <g>, so CSS (a class, plus the rules it needs) can animate them together."""
    return dict(t="group", children=children, cls=cls, css=css, style=style, glow=False)


def raw(svg):
    return dict(t="raw", svg=svg, glow=False)


def library(w, h):
    """Shelves of spines; a scan beam sweeps them and the three books that answer the query light up."""
    rng, out = np.random.RandomState(11), []
    spines = ["#0E2D36", "#123F4A", "#0F3A40", "#14525A", "#1B6F73", "#0E2D36", "#123F4A", "#6F6140"]
    rows, sh, T = 4, h / 4, 7
    hit_css = ".hit{animation:hit 7s linear infinite}@keyframes hit{0%{opacity:.25}4%,88%{opacity:1}100%{opacity:.25}}"
    hits = {(0, 9): "[2]", (1, 5): "[1]", (2, 11): "[3]"}
    for r in range(rows):
        base, x, i = (r + 1) * sh - 6, 4.0, 0
        while x < w - 14:
            bw, bh = rng.uniform(9, 17), sh * rng.uniform(.55, .82)
            mark = hits.get((r, i))
            if mark:
                lift = 9 if mark == "[1]" else 5
                col = P["tq2"] if mark == "[1]" else P["tq"]
                book = [circle((x + bw / 2, base - bh / 2 - lift), bh * .55, col, .28, glow=True),
                        poly(rect(x, base - bh - lift, bw, bh), col, 1, glow=mark == "[1]"),
                        label((x + bw / 2, base - bh - lift - 5), mark, 10, col)]
                # the beam crosses the art in the first 60% of the cycle; each book lights as it arrives
                out.append(group(book, "hit", hit_css, f"animation-delay:{x / w * .6 * T - T:.2f}s"))
            else:
                out.append(poly(rect(x, base - bh, bw, bh), spines[rng.randint(len(spines))]))
                out.append(poly(rect(x + 2, base - bh + 5, bw - 4, 2), P["tq"], .22))
            x += bw + 1.5
            i += 1
        out.append(poly(rect(0, base, w, 4), "#1D4750"))
    scan_css = (".scan{animation:scan 7s linear infinite}@keyframes scan{0%{transform:translateX(0);opacity:.9}"
                f"60%{{transform:translateX({w}px);opacity:.9}}66%,100%{{transform:translateX({w}px);opacity:0}}}}")
    out.append(group([poly(rect(-1.5, 0, 3, h), P["tq2"], .8, glow=True)], "scan", scan_css))
    return out


def globe(w, h):
    """A dotted globe; the agents (bright nodes) and their source fetches (flowing arcs) turn with it."""
    out, cx, cy, R = [], w / 2, h / 2, min(w, h) * .44
    tilt, dur, K = math.radians(18), 48, 16

    def vec(lat, lon):
        la, lo = math.radians(lat), math.radians(lon)
        return np.array([math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)])

    def view(v):
        x, y, z = v
        return x, y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)

    def px(v):
        x, y, _ = v
        return cx + x * R, cy - y * R

    def turned(v, k):                 # the same point k/K of a revolution later, in view space
        a = 2 * math.pi * k / K
        x, y, z = v
        return view((x * math.cos(a) + z * math.sin(a), y, z * math.cos(a) - x * math.sin(a)))

    def near(z):                      # 1 on the near side, fading out behind the globe
        return .1 + .9 * min(1, max(0, (z + .15) / .4))

    def anim(attr, vals):
        return f'<animate attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" values="{";".join(vals)}"/>'

    out.append(circle((cx, cy), R, P["tq"], .05))
    # each dot rides its latitude ring (an ellipse on screen) and fades while it is on the far side
    for lat in range(-75, 76, 15):
        la = math.radians(lat)
        a, b = R * math.cos(la), R * math.cos(la) * math.sin(tilt)
        yc = cy - R * math.sin(la) * math.cos(tilt)
        ring = f"M{cx:.1f},{yc + b:.1f}A{a:.1f},{b:.1f} 0 1 0 {cx:.1f},{yc - b:.1f}A{a:.1f},{b:.1f} 0 1 0 {cx:.1f},{yc + b:.1f}"
        n = max(6, round(26 * math.cos(la)))
        for k in range(n):
            t = f'dur="{dur}s" begin="{-dur * k / n:.2f}s" repeatCount="indefinite"'
            out.append(raw(f'<circle r="1.5" fill="{P["tq"]}"><animateMotion {t} path="{ring}"/>'
                           f'<animate attributeName="opacity" {t} values=".95;.55;.08;.08;.55;.95" keyTimes="0;.2;.3;.7;.8;1"/></circle>'))
    # the network is keyframed at K steps of the same revolution, so it stays pinned to the surface
    nodes = [vec(*p) for p in [(35, -20), (8, 22), (-18, -8), (52, 38), (-32, 34), (18, -52), (-4, 58), (30, 105), (-12, 150),
                               (46, -170), (-36, -135), (8, -105), (-42, 95), (62, -95), (-55, -40), (-60, 170)]]   # all the way round
    arcs = []
    # every agent fetches from its two nearest neighbours
    links = sorted({tuple(sorted((i, int(j)))) for i, n in enumerate(nodes) for j in np.argsort([-float(n @ m) for m in nodes])[1:3]})
    for a, b in links:
        om = math.acos(float(np.clip(nodes[a] @ nodes[b], -1, 1)))
        pts = [(math.sin((1 - t) * om) * nodes[a] + math.sin(t * om) * nodes[b]) / math.sin(om) * (1 + .2 * math.sin(math.pi * t))
               for t in np.linspace(0, 1, 7)]
        ds, ops = [], []
        for k in range(K + 1):
            vs = [turned(v, k) for v in pts]
            ds.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in map(px, vs)))
            ops.append(f"{.8 * near(np.mean([v[2] for v in vs])):.2f}")
        arcs.append(raw(f'<path d="{ds[0]}" fill="none" stroke="{P["cyan"]}" stroke-width="1.2" stroke-dasharray="3 3" opacity="{ops[0]}">'
                        f'{anim("d", ds)}{anim("opacity", ops)}</path>'))
    out.append(group(arcs, "fetch", ".fetch{animation:fetch 1.2s linear infinite}@keyframes fetch{to{stroke-dashoffset:-12}}"))
    for i, n in enumerate(nodes):
        col = P["coral"] if i % 7 == 4 else P["gold"] if i % 5 == 1 else P["tq2"]
        vs = [turned(n, k) for k in range(K + 1)]
        xs, ys = [f"{px(v)[0]:.1f}" for v in vs], [f"{px(v)[1]:.1f}" for v in vs]
        for r, k_, extra in ((7, .3, ' filter="url(#gl)"'), (3.2, 1, "")):
            out.append(raw(f'<circle cx="{xs[0]}" cy="{ys[0]}" r="{r}" fill="{col}"{extra}>{anim("cx", xs)}{anim("cy", ys)}'
                           f'{anim("opacity", [f"{k_ * near(v[2]):.2f}" for v in vs])}</circle>'))
    return out


def surgery(w, h):
    """A language model as a three-layer cube, mid-operation.

    Bottom: the embedding layer, pulled out of the stack while new vocabulary cells are grafted in.
    Middle: the decoder blocks, making a quarter-turn; the gold bars are the LoRA adapters that recover them.
    Top: the LM head, which shares the new vocabulary.
    """
    rng, out = np.random.RandomState(5), []
    s = h / 7.3
    cx, cy = w * .64, h / 2 - .3 * s
    drop = .6
    light = np.array([.25, .85, .46])

    def rot(p, a):
        x, y, z = p
        return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))

    def proj(p, ox=cx, oy=cy, k=s):
        x, y, z = p
        return (ox + (x - z) * .866 * k, oy + ((x + z) * .5 - y) * k)

    def layer(j, a, dy):
        prims, faces = [], []
        for i in range(3):
            for k in range(3):
                x0, y0, z0 = i - 1.5, j - 1.5 + dy, k - 1.5
                x1, y1, z1 = x0 + 1, y0 + 1, z0 + 1
                cand = [([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0))]
                if i == 2:
                    cand.append(([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)))
                if i == 0:
                    cand.append(([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)))
                if k == 2:
                    cand.append(([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)))
                if k == 0:
                    cand.append(([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)))
                for pts, n in cand:
                    pts, n = [rot(p, a) for p in pts], rot(n, a)
                    if sum(n) > .05:
                        faces.append((float(np.mean(pts, axis=0).sum()), pts, np.array(n)))
        for _, pts, n in sorted(faces, key=lambda f: f[0]):
            q = [proj(p) for p in pts]
            prims.append(poly(q, "#061317", 1, stroke=P["line"]))
            if n[1] > .9 and j < 2:      # a top face that the layer above covers
                continue
            shade = max(.3, float(n @ light)) / .85
            c = np.mean(q, axis=0)
            sticker = lambda k_: [tuple(c + (np.array(p) - c) * k_) for p in q]
            if j == 0:                   # embeddings: half the cells are new vocabulary
                if rng.rand() < .5:
                    prims.append(poly(sticker(.8), P["gold"] if rng.rand() < .3 else P["tq2"], .6 + .4 * shade, glow=True))
                else:
                    prims.append(poly(sticker(.8), "#1A8F88", .3 + .5 * shade))
            elif j == 1:                 # decoder blocks, each carrying a LoRA adapter
                prims.append(poly(sticker(.8), "#1B7F7B", .4 + .5 * shade))
                prims.append(poly(sticker(.3), P["gold"], .95))
            else:                        # LM head
                bright = rng.rand() < .2
                prims.append(poly(sticker(.8), P["tq2"] if bright else P["tq"], (.6 if bright else .3) + .45 * shade, glow=bright))
        return prims

    out += layer(0, 0, -drop)
    # the decoder layer's quarter-turn, as frames shown one at a time: it rests, turns 90 degrees, and the
    # layer looks the same again (every side carries the same stickers), so the loop is seamless
    N, hold = 14, 45
    for i in range(N):
        t = i / N
        frame = layer(1, math.radians(90 * (3 * t * t - 2 * t ** 3)), 0)
        if i == 0:
            css = f".tw0{{animation:tw0 5s step-end infinite}}@keyframes tw0{{0%{{opacity:1}}{hold}%{{opacity:0}}}}"
        else:
            a, b = hold + (i - 1) * (100 - hold) / (N - 1), hold + i * (100 - hold) / (N - 1)
            css = (f".tw{i}{{opacity:0;animation:tw{i} 5s step-end infinite}}"
                   f"@keyframes tw{i}{{0%{{opacity:0}}{a:.2f}%{{opacity:1}}{b:.2f}%{{opacity:0}}}}")
        out.append(group(frame, f"tw{i}", css))
    out += layer(2, 0, 0)
    # the twist: an arrow sweeping round the decoder layer
    arc = [proj((2.75 * math.cos(t), 0, 2.75 * math.sin(t))) for t in np.radians(np.linspace(-82, -30, 14))]
    out.append(line(arc, P["gold"], .9, 1.6))
    (ax, ay), (bx, by) = arc[-1], arc[-2]
    ux, uy = (ax - bx) / math.hypot(ax - bx, ay - by), (ay - by) / math.hypot(ax - bx, ay - by)
    out.append(poly([(ax + ux * 7, ay + uy * 7), (ax - uy * 4.5, ay + ux * 4.5), (ax + uy * 4.5, ay - ux * 4.5)], P["gold"]))
    # new vocabulary cells flying into the embedding layer
    tx0, ty0 = cx + 1.7 * s, cy + (1.25 + drop) * s
    for c_, (dx, dy, col) in enumerate([(2.9, 2.6, P["tq2"]), (3.35, 1.8, P["gold"]), (2.4, 3.2, P["tq2"])]):
        ox, oy, m = cx + dx * s, cy + dy * s, s * .3
        out.append(line([(ox - m, oy - m * .2), (tx0, ty0)], P["tq2"], .6, 1, dash=True))
        cell = [poly([proj(p, ox, oy, m * 2) for p in pts], col, op, glow=op == 1)
                for pts, op in [([(-.5, .5, -.5), (.5, .5, -.5), (.5, .5, .5), (-.5, .5, .5)], 1),
                                ([(-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)], .7),
                                ([(.5, -.5, -.5), (.5, .5, -.5), (.5, .5, .5), (.5, -.5, .5)], .45)]]
        css = (f".fly{c_}{{animation:fly{c_} 3.6s ease-in infinite}}@keyframes fly{c_}{{0%{{transform:translate(0,0);opacity:0}}"
               f"18%{{opacity:1}}78%{{opacity:1}}100%{{transform:translate({(tx0 - ox) * .8:.1f}px,{(ty0 - oy) * .8:.1f}px);opacity:0}}}}")
        out.append(group(cell, f"fly{c_}", css, f"animation-delay:{-c_ * 1.2:.1f}s"))
    # layer labels with leaders
    for y, text, col, reach in [(1, "lm head", P["dim"], 2.6), (0, "decoder + LoRA", P["gold"], 3.05),
                                (-1 - drop, "embeddings", P["tq2"], 2.6)]:
        ly = cy - y * s + .75 * s
        out.append(line([(110, ly - 4), (cx - reach * s - 4, ly - 4)], P["faint"], .7, .8))
        out.append(label((2, ly), text, 12, col, anchor="start"))
    out.append(label((2, cy + (1.75 + drop) * s + 15), "+ new vocab", 12, P["gold"], anchor="start"))
    return out


def manuscript(w, h):
    """An open book being punctuated in reading order, left page then right.

    A participle phrase takes a comma on each side, and the phrases differ in length; a but mark stands alone.
    """
    rng, out = np.random.RandomState(4), []
    mid, top, bot, sk = w / 2, h * .16, h * .86, h * .07
    left = [(w * .04, top + sk), (mid, top), (mid, bot), (w * .04, bot - sk * .2)]
    right = [(mid, top), (w * .96, top + sk), (w * .96, bot - sk * .2), (mid, bot)]
    for page in (left, right):
        out.append(poly(page, P["panel2"], 1, stroke=P["line"]))
    out.append(line([(mid, top), (mid, bot)], P["tq"], .5, 1.5))
    phrases = [(0, 1, 1, 2), (0, 4, 1, 3), (1, 0, 2, 1), (1, 3, 1, 2), (1, 6, 1, 3)]   # (page, row, first word, words)
    buts = [(0, 3, 1), (0, 6, 2), (1, 2, 1), (1, 5, 2)]                                # (page, row, word)
    marks, lit = {key: "but" for key in buts}, set(buts)
    for sd, r, c0, n in phrases:
        marks[(sd, r, c0 - 1)] = marks[(sd, r, c0 + n - 1)] = "comma"   # one before the phrase, one after it
        lit |= {(sd, r, c) for c in range(c0, c0 + n)}
    j = 0
    for side in (0, 1):
        x0 = w * .09 if side == 0 else mid + w * .05
        x1 = mid - w * .05 if side == 0 else w * .91
        for r in range(8):
            y = top + h * .1 + r * h * .078
            x, col = x0, 0
            while x < x1 - 8:
                ww = min(rng.uniform(10, 26), x1 - x)
                t = (x - x0) / (x1 - x0)
                yy = y + (sk * (1 - t) if side == 0 else sk * t) * .9
                on = (side, r, col) in lit
                out.append(poly(rect(x, yy, ww, 3.2), P["tq"] if on else P["faint"], .95 if on else .55))
                kind = marks.get((side, r, col))
                if kind:
                    mx, my = x + ww + 4.5, yy + 2
                    if kind == "comma":
                        mark = [circle((mx, my), 8, P["tq2"], .35, glow=True), circle((mx, my), 2.6, P["tq2"], 1),
                                poly([(mx + 2.4, my + .5), (mx - .5, my + 8), (mx - 2.1, my + 7), (mx + .2, my + 2)], P["tq2"], 1)]
                    else:            # the but mark sits above the end of the word, like a grave accent
                        mark = [circle((mx - .5, my - 6), 8, P["gold"], .35, glow=True),
                                line([(mx - 3, my - 9.5), (mx + 1.5, my - 3.5)], P["gold"], 1, 2.4)]
                    a = 4 + j * 78 / len(marks)
                    css = (f".mk{j}{{animation:mk{j} 10s linear infinite}}"
                           f"@keyframes mk{j}{{0%,{a:.1f}%{{opacity:0}}{a + 3:.1f}%,94%{{opacity:1}}100%{{opacity:0}}}}")
                    out.append(group(mark, f"mk{j}", css))
                    j += 1
                    x += 9
                x += ww + 5
                col += 1
    assert j == len(marks), f"{len(marks) - j} planned marks fell outside their rows"
    return out


def classified(w, h):
    """A spec sheet feeding a harness. What runs inside it stays redacted."""
    rng, out = np.random.RandomState(9), []
    sx, sy, sw, sh = 12, 12, 112, h - 24
    out.append(poly(rect(sx, sy, sw, sh), P["panel2"], 1, stroke=P["line"]))
    out.append(poly(rect(sx + 12, sy + 13, 40, 5), P["tq"], .9))
    for r in range(9):
        y = sy + 34 + r * 13
        if r in (1, 2, 4, 6, 7):     # redacted lines
            out.append(poly(rect(sx + 12, y - 2.5, rng.uniform(56, 88), 8), "#1D4750"))
        else:
            out.append(poly(rect(sx + 12, y, rng.uniform(40, 86), 3), P["faint"], .6))
    hx, hy, hw, hh = 170, 16, 148, h - 32
    out.append(line([(sx + sw + 8, h / 2), (hx - 8, h / 2)], P["tq"], .7, 1.2, dash=True))
    for px, py, dx, dy in [(hx, hy, 1, 1), (hx + hw, hy, -1, 1), (hx, hy + hh, 1, -1), (hx + hw, hy + hh, -1, -1)]:
        out.append(line([(px + dx * 18, py), (px, py), (px, py + dy * 18)], P["gold"], .9, 2))
    c = (hx + hw / 2, hy + hh / 2 - 8)
    ring = [(c[0] + 50 * math.cos(a), c[1] + 36 * math.sin(a)) for a in [k * 2 * math.pi / 5 - math.pi / 2 for k in range(5)]]
    for i, p in enumerate(ring):
        out.append(line([c, p], P["faint"], .5, 1))
        out.append(line([p, ring[(i + 1) % 5]], P["faint"], .3, 1))
    for p in ring:
        out.append(circle(p, 6, "#1D4750"))
    out.append(circle(c, 14, P["tq2"], .3, glow=True))
    out.append(circle(c, 10, P["tq2"]))
    out.append(circle(c, 8, "#061317"))
    out.append(label((c[0], c[1] + 4), "?", 12, P["tq2"]))
    # the stamp
    scx, scy, a, b, th = hx + hw / 2, hy + hh - 20, 58, 12, math.radians(-8)
    box = [(scx + x * math.cos(th) - y * math.sin(th), scy + x * math.sin(th) + y * math.cos(th))
           for x, y in [(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)]]
    out.append(poly(box[:4], "#061317", .85))
    out.append(line(box, P["coral"], .9, 1.5))
    out.append(label((scx, scy + 4.5), "UNANNOUNCED", 13, P["coral"], rot=-8))
    return out


def tower(w, h):
    """A tower of agent floors; the floors above lift to show the work, and a number on the report traces to its cell."""
    out, x0, fw, fh, gap, n = [], 10, 150, 24, 7, 5
    base = h - 14
    out.append(line([(x0 - 6, base + .5), (x0 + fw + 6, base + .5)], P["faint"], .8, 1))
    cell = None
    for i in range(n):               # floor 0 at the bottom
        y = base - (i + 1) * (fh + gap) + gap
        kids = [poly(rect(x0, y, fw, fh), P["panel2"], 1, stroke=P["line"]),
                poly(rect(x0, y, fw, 3), P["tq"] if i % 2 else "#1B7F7B", .9)]
        for k in range(3):           # the bots on this floor
            bx = x0 + 22 + k * 44 + (i % 2) * 10
            kids += [poly(rect(bx - 7, y + 8, 14, 11), "#1D4750"),
                     circle((bx - 3, y + 13), 1.6, P["tq2"], 1, glow=True), circle((bx + 3, y + 13), 1.6, P["tq2"], 1)]
        if i == 1:
            cell = (x0 + fw - 12, y + 13)
            kids.append(poly(rect(x0 + fw - 18, y + 8, 12, 10), P["gold"], .9))
        if i >= 3:                   # the floors above lift, the top one furthest
            css = (f".lf{i}{{animation:lf{i} 6s ease-in-out infinite}}"
                   f"@keyframes lf{i}{{0%,30%,90%,100%{{transform:translateY(0)}}45%,75%{{transform:translateY(-{(i - 2) * 9}px)}}}}")
            out.append(group(kids, f"lf{i}", css))
        else:
            out += kids
    # the report and its traced number
    rx, ry, rw, rh = 205, 22, 112, h - 44
    out.append(poly(rect(rx, ry, rw, rh), P["panel2"], 1, stroke=P["line"]))
    out.append(poly(rect(rx + 12, ry + 13, 46, 5), P["tq"], .9))
    for r, ww in enumerate([80, 64, 86, 52, 74, 60]):
        out.append(poly(rect(rx + 12, ry + 32 + r * 14, ww, 3), P["faint"], .6))
    num = (rx + 12, ry + 32 + 2 * 14 - 4)
    out.append(poly(rect(num[0] - 3, num[1] - 2, 30, 11), P["gold"], .22))
    out.append(group([line([cell, (cell[0] + 22, cell[1]), (cell[0] + 22, num[1] + 3.5), num], P["gold"], .9, 1.2, dash=True)],
                     "trace", ".trace{animation:trace 1.4s linear infinite}@keyframes trace{to{stroke-dashoffset:-12}}"))
    out.append(label((rx + rw - 10, ry + rh - 10), "traced", 10, P["gold"], anchor="end"))
    return out


def crm(w, h):
    """Four user segments on the left, each sending users to PRO; an A/B test on the right picks the message."""
    out, pro = [], (206, h / 2)
    flows = []
    for i, (name, width_, col) in enumerate([("power", 52, P["tq2"]), ("growing", 86, P["tq"]),
                                             ("casual", 118, "#1B7F7B"), ("dormant", 88, "#14525A")]):
        y = 26 + i * 38
        out.append(label((0, y - 5), name, 10, P["dim"], anchor="start"))
        out.append(poly(rect(0, y, width_, 8), col))
        way = [(width_ + 6, y + 4), (150, y + 4), pro]
        flows.append(line(way, P["tq"], .55, 1, dash=True))
        d = "M" + "L".join(f"{x:.1f},{y_:.1f}" for x, y_ in way)
        for k in range(4 - i):        # the keener the segment, the more of its users convert
            t = f'dur="4s" begin="{-(k * 4 / (4 - i) + i * .7):.2f}s" repeatCount="indefinite"'
            out.append(raw(f'<circle r="2.6" fill="{P["tq2"]}"><animateMotion {t} path="{d}"/>'
                           f'<animate attributeName="opacity" {t} values="0;1;1;0" keyTimes="0;.1;.85;1"/></circle>'))
    out.append(group(flows, "seg", ".seg{animation:seg 1.2s linear infinite}@keyframes seg{to{stroke-dashoffset:-12}}"))
    out.append(circle(pro, 26, P["gold"], .3, glow=True))
    out.append(circle(pro, 19, P["gold"]))
    out.append(label((pro[0], pro[1] + 4), "PRO", 11, P["bg"]))
    # the A/B test: the treatment bar outgrows control
    base = h - 30
    out.append(label((292, 30), "a/b test", 10, P["dim"]))
    out.append(line([(262, base + .5), (322, base + .5)], P["faint"], .8, 1))
    out.append(poly(rect(270, base - 44, 16, 44), "#1B7F7B"))
    out.append(raw(f'<rect x="298" y="{base - 44}" width="16" height="44" fill="{P["gold"]}"><animate attributeName="height" dur="5s" repeatCount="indefinite" '
                   f'values="44;44;84;84;44" keyTimes="0;.15;.5;.9;1"/><animate attributeName="y" dur="5s" repeatCount="indefinite" '
                   f'values="{base - 44};{base - 44};{base - 84};{base - 84};{base - 44}" keyTimes="0;.15;.5;.9;1"/></rect>'))
    out.append(label((278, base + 14), "A", 10, P["dim"]))
    out.append(label((306, base + 14), "B", 10, P["gold"]))
    return out


SCENES = dict(crm=crm, library=library, globe=globe, surgery=surgery, manuscript=manuscript, classified=classified, tower=tower)


def prim_svg(s, p):
    if p["t"] == "raw":
        return p["svg"]
    if p["t"] == "group":
        if p["css"]:
            s.anim(p["css"])
        attrs = (f' class="{p["cls"]}"' if p["cls"] else "") + (f' style="{p["style"]}"' if p["style"] else "")
        return f"<g{attrs}>" + "".join(prim_svg(s, c) for c in p["children"]) + "</g>"
    if p["t"] == "text":
        s.used.setdefault("monob", set()).update(p["s"])
        x, y = p["p"]
        turn = f' transform="rotate({p["rot"]} {x:.1f} {y:.1f})"' if p["rot"] else ""
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="monob" font-size="{p["size"]}"'
                f' fill="{p["fill"]}" text-anchor="{p["anchor"]}"{turn}>{escape(p["s"])}</text>')
    if p["t"] == "poly":
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in p["pts"])
        st = f' stroke="{p["stroke"]}" stroke-width=".8"' if p["stroke"] else ""
        el = f'<polygon points="{d}" fill="{p["fill"]}" fill-opacity="{p["op"]:.2f}"{st}{{f}}/>'
    elif p["t"] == "circle":
        el = f'<circle cx="{p["c"][0]:.1f}" cy="{p["c"][1]:.1f}" r="{p["r"]:.1f}" fill="{p["fill"]}" fill-opacity="{p["op"]:.2f}"{{f}}/>'
    else:
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in p["pts"])
        dash = ' stroke-dasharray="3 3"' if p["dash"] else ""
        el = f'<polyline points="{d}" fill="none" stroke="{p["stroke"]}" stroke-opacity="{p["op"]:.2f}" stroke-width="{p["sw"]}"{dash}{{f}}/>'
    return (el.format(f=' filter="url(#gl)"') if p["glow"] else "") + el.format(f="")


def draw_vector(s, prims, ox, oy):
    s.defn('<filter id="gl" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="5"/></filter>')
    s.raw(f'<g transform="translate({ox:.1f} {oy:.1f})">' + "".join(prim_svg(s, p) for p in prims) + "</g>")


# ---------------------------------------------------------------- the crew (pixel sprites, 12 x 14)
# X body colour, s body shade, k dark, w ink, g gold, h muted

SPRITES = {
    "hermes": ["w..........w", "ww.XXXXXX.ww", "wwXXXXXXXXww", ".wXXXXXXXXw.", "..XkkXXkkX..", "..XkkXXkkX..", "..XXXXXXXX..",
               "..XXkkkkXX..", "...XXXXXX...", "....XXXX....", "..XXXXXXXX..", "..XXsXXsXX..", "..XXXXXXXX..", "...XX..XX..."],
    "claude": [".....XX.....", "......X.....", "...XXXXXX...", "..XXXXXXXX..", "..XkkXXkkX..", "..XXXXXXXX..", "..XXkXXkXX..",
               "...XXkkXX...", "....XXXX....", "X.XXXXXXXX.X", "XXXXXsXXXXXX", "..XXXXXXXX..", "...XX..XX...", "..XXX..XXX.."],
    "codex": ["............", ".XXXXXXXXXX.", ".XkkkkkkkkX.", ".XkXkkkkkkX.", ".XkkXkkkkkX.", ".XkXkkXXXkX.", ".XkkkkkkkkX.",
              ".XXXXXXXXXX.", "....XXXX....", "..XXXXXXXX..", "..XsXXXXsX..", "..XXXXXXXX..", "...XX..XX...", "...XX..XX..."],
    "critic": ["............", ".X........X.", ".XX......XX.", ".XXXXXXXXXX.", ".XwwwXXwwwX.", ".XwkwXXwkwX.", ".XwwwggwwwX.",
               ".XXXXggXXXX.", ".XXXXXXXXXX.", ".XsXsXXsXsX.", ".XXsXXXXsXX.", ".XXXXXXXXXX.", "..XXXXXXXX..", "...gg..gg..."],
    "tests": ["............", "..XXXXXXXX..", ".XXXXXXXXXX.", ".XkkkkkkkkX.", ".XkwkkkkwkX.", ".XkkkkkkkkX.", ".XXXXXXXXXX.",
              "....XXXX....", ".XXXXXXXXXX.", ".XXXXXXXkXX.", ".XXkXXXkXXX.", ".XXXkXkXXXX.", ".XXXXkXXXXX.", "..XX....XX.."],
    "evals": ["............", "............", ".........XX.", ".........XX.", "......XX.XX.", "......XX.XX.", "...XX.XX.XX.",
              "...XX.XX.XX.", "XX.XX.XX.XX.", "XX.XX.XX.XX.", "XX.XX.XX.XX.", "XX.XX.XX.XX.", "wwwwwwwwwwww", "............"],
    "albert": ["...hhhhhh...", "..hhhhhhhh..", "..hhffffhh..", "..hfkffkfh..", "..ffffffff..", "...ffffff...", "....ffff....",
               "..gggwwggg..", ".ggggwwgggg.", ".gfggggggfg.", ".gfggggggfg.", "..gggggggg..", "...hh..hh...", "...hh..hh..."],
}
TILE = 56
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp"}
TILE_BG = {"hermes": P["ink"]}   # black line art needs a light tile


def pixels(name, col, x0, y0, px):
    rows = SPRITES[name]
    pal = {"X": (col, 1), "s": (col, .5), "k": (P["bg"], 1), "w": (P["ink"], 1), "g": (P["gold"], 1),
           "h": ("#8C7140", 1), "f": ("#F3DDB8", 1)}   # h hair (dark gold), f face (pale gold)
    out = ['<g shape-rendering="crispEdges">']
    for r, row_ in enumerate(rows):
        assert len(row_) == 12, (name, r)
        c = 0
        while c < 12:
            e = c
            while e < 12 and row_[e] == row_[c]:
                e += 1
            if row_[c] != ".":
                fill, op = pal[row_[c]]
                out.append(f'<rect x="{x0 + c * px}" y="{y0 + r * px}" width="{(e - c) * px}" height="{px}" fill="{fill}" fill-opacity="{op}"/>')
            c = e
    return "".join(out) + "</g>"


def crew(s, cx, feet, name, col, delay):
    """A crew member in an avatar tile standing at (cx, feet): the icon file if there is one, else the sprite."""
    s.anim(".bob{animation:bob 2.4s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-3px)}}")
    x0, y0 = cx - TILE / 2, feet - TILE
    box = f'x="{x0}" y="{y0}" width="{TILE}" height="{TILE}"'
    out = [f'<g class="bob" style="animation-delay:{delay:.2f}s"><rect {box} rx="13" fill="{TILE_BG.get(name, P["bg"])}"/>']
    icon = next((p for p in (HERE / "assets/icons" / f"{name}{e}" for e in MIME) if p.exists()), None)
    if icon:
        s.defn(f'<clipPath id="tile-{name}"><rect {box} rx="13"/></clipPath>')
        data = base64.b64encode(icon.read_bytes()).decode()
        out.append(f'<image href="data:{MIME[icon.suffix]};base64,{data}" {box} clip-path="url(#tile-{name})"/>')
    else:
        out.append(pixels(name, col, cx - 18, feet - 7 - 42, 3))
    out.append(f'<rect {box} rx="13" fill="none" stroke="{col}" stroke-width="1.5"/></g>')
    s.raw("".join(out))


# ---------------------------------------------------------------- hero

CODE = [
    [("class ", "kw"), ("Albert", "cls"), ("(", "p"), ("Engineer", "cls"), (", ", "p"), ("Scientist", "cls"), ("):", "p")],
    [("    base  ", "id"), ("= ", "p"), ('"Yerevan, AM"', "str")],
    [("    roles ", "id"), ("= [", "p"), ('"AI/ML engineer"', "str"), (", ", "p"), ('"data scientist"', "str"), ("]", "p")],
    [("    focus ", "id"), ("= ", "p"), ('"agentic systems"', "str")],
    [],
    [("    def ", "kw"), ("ship", "fn"), ("(", "p"), ("self", "kw"), (", problem):", "p")],
    [("        spec ", "id"), ("= ", "p"), ("self", "kw"), (".", "p"), ("design", "fn"), ("(", "p"), ("self", "kw"), (".", "p"),
     ("research", "fn"), ("(problem))", "p")],
    [("        spec ", "id"), ("= ", "p"), ("agents.", "id"), ("debate", "fn"), ("(spec)", "p"), ("         # blind spots", "cm")],
    [("        work ", "id"), ("= ", "p"), ("agents.", "id"), ("build", "fn"), ("(", "p"), ("self", "kw"), (".", "p"),
     ("plan", "fn"), ("(spec))", "p")],
    [("        while not ", "kw"), ("self", "kw"), (".", "p"), ("review", "fn"), ("(work):", "p"), ("   # the human gate", "cm")],
    [("            work ", "id"), ("= ", "p"), ("agents.", "id"), ("rework", "fn"), ("(work)", "p")],
    [("        return ", "kw"), ("merge", "fn"), ("(work)", "p")],
]
SYN = dict(kw=P["coral"], cls=P["gold"], fn=P["tq2"], str=P["tq"], id=P["ink"], p=P["dim"], cm=P["faint"])

FEET = 566
GOLD, TEAL = P["gold"], P["tq"]
# (number, name, owner colour, x0, x1, note under the floor line). Gold stages are Albert's, teal ones the agents'.
STAGES = [
    ("01", "RESEARCH", GOLD, 64, 174, "domain · prior art"),
    ("02", "DESIGN", GOLD, 196, 306, "problem · spec"),
    ("03", "PLAN", GOLD, 328, 438, "tasks · tests · evals"),
    ("04", "BUILD", TEAL, 460, 680, None),
    ("05", "VERIFY", TEAL, 700, 900, None),
    ("06", "FINAL GATE", GOLD, 916, 1016, "human review"),
    ("07", "SHIP", TEAL, 1036, 1136, "merge · ci"),
]
BUILDERS = [("hermes", P["gold"], 500), ("claude", P["coral"], 570), ("codex", P["cyan"], 640)]
REVIEWERS = [("tests", P["tq2"], 730), ("evals", P["gold"], 800), ("critic", P["tq"], 870)]


def header():
    s = Svg(HW, HH)
    frame(s, glow=("20%", "100%", "60%", .14))
    X = 64
    s.text(X, 84, f"{ROLE}  —  {CITY}", "monob", 13, P["tq"], spacing=2.4)
    s.text(X, 190, "Albert", "serif", 112, P["ink"])
    s.text(X, 292, "Hakobyan", "serifi", 112, P["tq2"])
    s.text(X, 340, TAG, "sans", fit("sans", TAG, 19, 548), P["dim"])
    xx = X
    for f in FOCUS:
        w = width("mono", f, 11.5) + 22
        s.raw(f'<rect x="{xx:.0f}" y="364" width="{w:.0f}" height="27" rx="13.5" fill="{P["tq"]}" fill-opacity=".08" stroke="{P["tq"]}" stroke-opacity=".45"/>')
        s.text(xx + 11, 382, f, "mono", 11.5, P["tq2"])
        xx += w + 8

    # code window
    cx, cy, cw, ch = 640, 60, 496, 305
    s.raw(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="12" fill="{P["bg"]}" stroke="{P["line"]}"/>')
    s.raw(f'<line x1="{cx}" y1="{cy + 34}" x2="{cx + cw}" y2="{cy + 34}" stroke="{P["line"]}"/>')
    s.text(cx + 18, cy + 22, "Albert.py", "mono", 11.5, P["faint"])
    s.text(cx + cw - 18, cy + 22, "python", "mono", 11.5, P["faint"], anchor="end")
    x = cx + 50
    for i, ln in enumerate(CODE):
        y = cy + 58 + i * 21
        s.text(cx + 18, y, f"{i + 1:>2}", "mono", 12, P["line"])
        x = cx + 50
        for tok, kind in ln:
            s.text(x, y, tok, "mono", 12.5, SYN[kind])
            x += width("mono", tok, 12.5)
    s.raw(f'<rect x="{x + 2:.0f}" y="{cy + 58 + (len(CODE) - 1) * 21 - 13}" width="7" height="16" fill="{P["tq"]}" class="caret"/>')
    s.anim(".caret{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")

    # ---- the pipeline: Albert orchestrates every stage and owns the thinking and the gate
    s.raw(f'<line x1="{X}" y1="420" x2="{HW - X}" y2="420" stroke="{P["line"]}"/>')
    s.text(X, 446, "ORCHESTRATED BY ALBERT", "monob", 10.5, GOLD, spacing=2)
    lx = HW - X
    for who, col in (("agents", TEAL), ("albert", GOLD)):
        w = width("mono", who, 10.5)
        s.text(lx, 446, who, "mono", 10.5, P["dim"], anchor="end")
        s.raw(f'<rect x="{lx - w - 14:.0f}" y="438" width="8" height="8" rx="2" fill="{col}"/>')
        lx -= w + 32
    s.raw(f'<line x1="{X}" y1="458" x2="{HW - X}" y2="458" stroke="{GOLD}" stroke-opacity=".7" stroke-width="1.5"/>')
    mids = {}
    for n, name, col, x0, x1, note in STAGES:
        mid = mids[name] = (x0 + x1) / 2
        s.raw(f'<path d="M{mid} 458v9" stroke="{GOLD}" stroke-opacity=".7" stroke-width="1.5"/><circle cx="{mid}" cy="469" r="2.5" fill="{GOLD}"/>')
        s.text(mid, 492, f"{n}  {name}", "monob", 10.5, col, spacing=2, anchor="middle")
        if note:
            s.text(mid, FEET + 21, note, "mono", 10.5, P["dim"], anchor="middle")
        if x1 < HW - X:
            s.raw(f'<path d="M{x1 + 7} {FEET - 33}l7 5-7 5" fill="none" stroke="{P["faint"]}" stroke-width="1.5"/>')

    # the floor, and the work item that travels it (drawn first, so it passes behind everything)
    s.raw(f'<line x1="{X}" y1="{FEET + .5}" x2="{HW - X}" y2="{FEET + .5}" stroke="{P["line"]}"/>')
    s.defn('<filter id="pk" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3"/></filter>')
    s.raw(f'<g class="pkt"><rect x="{X}" y="{FEET - 4}" width="9" height="9" fill="{P["tq2"]}" filter="url(#pk)"/>'
          f'<rect x="{X + 1}" y="{FEET - 3}" width="7" height="7" fill="{P["tq2"]}"/></g>')
    s.anim(f".pkt{{animation:run 10s linear infinite}}@keyframes run{{0%{{transform:translateX(0);opacity:0}}4%{{opacity:1}}"
           f"94%{{opacity:1}}100%{{transform:translateX({HW - 2 * X - 9}px);opacity:0}}}}")

    # 01 research: a lens
    c = mids["RESEARCH"]
    s.raw(f'<circle cx="{c - 4}" cy="{FEET - 32}" r="13" fill="{P["panel"]}" stroke="{GOLD}" stroke-width="2.5"/>'
          f'<path d="M{c + 6} {FEET - 22}l11 12" stroke="{GOLD}" stroke-width="3.5" stroke-linecap="round"/>')
    # 02 design: the spec sheet
    dx, dy = mids["DESIGN"] - 18, FEET - 52
    s.raw(f'<path d="M{dx} {dy}h26l10 10v40h-36z" fill="{P["panel2"]}" stroke="{GOLD}" stroke-width="1.5"/>'
          f'<path d="M{dx + 26} {dy}v10h10" fill="none" stroke="{GOLD}" stroke-width="1.5"/>'
          + "".join(f'<rect x="{dx + 6}" y="{dy + 18 + i * 7}" width="{w_}" height="2.5" fill="{GOLD}" fill-opacity=".7"/>' for i, w_ in enumerate([22, 16, 24, 12])))
    # 03 plan: a checklist
    c = mids["PLAN"]
    for i in range(3):
        y = FEET - 48 + i * 16
        s.raw(f'<rect x="{c - 21}" y="{y}" width="10" height="10" rx="2" fill="{GOLD if i < 2 else "none"}" stroke="{GOLD}" stroke-width="1.5"/>'
              f'<rect x="{c - 4}" y="{y + 3.5}" width="{[26, 20, 24][i]}" height="3" fill="{GOLD}" fill-opacity=".7"/>')
    # 04 build, 05 verify: the crew
    for i, (name, col, mx) in enumerate(BUILDERS + REVIEWERS):
        crew(s, mx, FEET, name, col, i * .3)
        s.text(mx, FEET + 21, name, "mono", 10.5, P["dim"], anchor="middle")
    # 06 the gate, and the human in it
    g = mids["FINAL GATE"]
    s.raw(f'<path d="M{g - 34} {FEET}V{FEET - 30}a34 34 0 0 1 68 0V{FEET}" fill="{GOLD}" fill-opacity=".07" stroke="{GOLD}" stroke-width="2.5"/>')
    s.raw(pixels("albert", GOLD, g - 24, FEET - 56, 4))
    # 07 ship
    mx = mids["SHIP"]
    s.raw(f'<path d="M{mx + 8} {FEET - 46}V{FEET - 8}M{mx - 12} {FEET - 8}C{mx - 12} {FEET - 30} {mx + 8} {FEET - 22} {mx + 8} {FEET - 40}" fill="none" stroke="{TEAL}" stroke-width="2"/>'
          + "".join(f'<circle cx="{px_}" cy="{py_}" r="5.5" fill="{P["panel"]}" stroke="{P["tq2"]}" stroke-width="2"/>'
                    for px_, py_ in [(mx + 8, FEET - 46), (mx + 8, FEET - 8), (mx - 12, FEET - 8)]))

    # the way back: a failed review returns the work to the builders
    b, ly = mids["BUILD"], FEET + 44
    s.raw(f'<path d="M{g} {FEET + 30}V{ly}H{b}V{FEET + 36}" fill="none" stroke="{P["coral"]}" stroke-opacity=".85" stroke-width="1.4" stroke-dasharray="4 5" class="flow"/>'
          f'<path d="M{b - 5} {FEET + 38}l5-7 5 7" fill="none" stroke="{P["coral"]}" stroke-width="1.4"/>')
    s.anim(".flow{animation:flow 1.4s linear infinite}@keyframes flow{to{stroke-dashoffset:-18}}")
    s.text((g + b) / 2, ly + 17, "fails review or evals → hill-climb: back to build, measure again", "mono", 10.5, P["coral"], anchor="middle")
    # agents also advise the thinking stages, from below
    a0, a1 = mids["RESEARCH"], mids["PLAN"]
    s.raw(f'<path d="M{a0} {FEET + 36}V{ly}H{a1}V{FEET + 36}M{mids["DESIGN"]} {ly}V{FEET + 36}" fill="none" stroke="{TEAL}" stroke-opacity=".85" stroke-width="1.4" stroke-dasharray="4 5" class="flow"/>'
          + "".join(f'<path d="M{m - 5} {FEET + 38}l5-7 5 7" fill="none" stroke="{TEAL}" stroke-width="1.4"/>' for m in (a0, mids["DESIGN"], a1)))
    s.text((a0 + a1) / 2, ly + 17, "agent council: brainstorm · debate · blind-spot review", "mono", 10.5, TEAL, anchor="middle")
    return s.render()


# ---------------------------------------------------------------- project rows

def row(c):
    s = Svg(ROW_W, ROW_H)
    s.defn(lingrad("hl", [(0, P["tq"], .10), (1, P["tq"], 0)]))
    s.raw(f'<rect width="{ROW_W}" height="{ROW_H}" rx="14" fill="{P["panel"]}"/>')
    s.raw(f'<rect width="{ROW_W * .5}" height="{ROW_H}" rx="14" fill="url(#hl)"/>')
    s.raw(f'<rect x=".75" y=".75" width="{ROW_W - 1.5}" height="{ROW_H - 1.5}" rx="13.5" fill="none" stroke="{P["line"]}" stroke-width="1.5"/>')
    s.text(40, 134, c["n"], "serifi", 100, P["tq"], opacity=.9)
    s.text(200, 60, c["kicker"], "monob", 11.5, P["tq"], spacing=1.8)
    s.text(200, 108, c["title"], "serif", 42, P["ink"])
    s.text(200, 140, c["short"], "sans", 15.5, P["dim"])
    s.text(200, 166, c["stack"], "mono", 11.5, P["faint"])
    draw_vector(s, SCENES[c["scene"]](ART_W, ART_H), 800, (ROW_H - ART_H) / 2)
    if not c.get("private"):     # private rows link nowhere, so no arrow
        s.text(ROW_W - 30, 112, "→", "sans", 32, P["gold"], anchor="end")
    return s.render()


# ---------------------------------------------------------------- themes
# Everything above is drawn in the turquoise palette; any other theme is that drawing with its colours swapped.
#           bg         panel      panel2     line       ink        dim        faint      main       bright     second     accent     alert
TURQUOISE = ["#040B0E", "#071419", "#0B1F25", "#15333B", "#EAF7F4", "#9DBAB5", "#5E7E7A", "#2DD4BF", "#7FF5E3", "#22D3EE", "#E8C47C", "#FF8F70",
             "#061317", "#1D4750", "#1B7F7B", "#1A8F88", "#14525A", "#123F4A", "#0E2D36", "#0F3A40", "#1B6F73", "#6F6140"]
THEMES = {
    "turquoise": TURQUOISE,
    "amber": ["#0B0907", "#13100B", "#1D1810", "#3A2F1C", "#F6EFE2", "#C2B59C", "#857A63", "#F5A524", "#FFD27A", "#FF8A4C", "#7FE3C4", "#FF6B5E",
              "#0F0C08", "#4A3B20", "#8A5F14", "#A06E16", "#5E4517", "#4A3814", "#2E2410", "#3A2D12", "#7A5716", "#2F6B5C"],
}


def themed(svg, theme):
    table = {a.lower(): b for a, b in zip(TURQUOISE, THEMES[theme])}   # an unknown theme is a KeyError
    return re.sub("|".join(TURQUOISE), lambda m: table[m.group().lower()], svg, flags=re.I)


if __name__ == "__main__":
    theme = sys.argv[1] if len(sys.argv) > 1 else "amber"   # `build.py turquoise` restores the original look
    out = HERE / "assets"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    (out / "header.svg").write_text(themed(header(), theme), encoding="utf-8")
    for c in CARDS:
        (out / f"{c['slug']}.svg").write_text(themed(row(c), theme), encoding="utf-8")
    print("wrote", sorted(f.name for f in out.glob("*.svg")))
