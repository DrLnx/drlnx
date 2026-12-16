"""N3XT-style animated GitHub profile graphics.

Usage: python3 gen.py <out_dir> <fonts_dir>
All text is converted to vector paths (Archivo / Inter / JetBrains Mono),
so the graphics look identical on every machine.
"""
import os, sys, math
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen

OUT, FONTS = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ palette (from n3xt-agency.com)
BG, BG2, CARD = "#09090A", "#101011", "#0C0C0D"
LINE, LINE2 = "rgba(255,255,255,.07)", "rgba(255,255,255,.2)"
PEARL, MUTED, DIM = "#E6E7EA", "#A3A3A8", "#6B6B70"
EMBER, PEACH, EMBER_INK = "#FF8964", "#FFAA81", "#5A250A"
SPECTRUM = [("0", "#E6E6E9"), (".55", "#F2C9B6"), ("1", EMBER)]

# ------------------------------------------------------------------ text -> paths
_fonts = {}


def font(name, **axes):
    key = (name, tuple(sorted(axes.items())))
    if key not in _fonts:
        data = open(os.path.join(FONTS, name + ".ttf"), "rb").read()
        f = hb.Font(hb.Face(data))
        if axes:
            f.set_variations(axes)
        _fonts[key] = f
    return _fonts[key]


DISPLAY = dict(name="Archivo", wght=800, wdth=106)
DISPLAY7 = dict(name="Archivo", wght=700, wdth=105)
SANS = dict(name="Inter", wght=400, opsz=14)
SANS6 = dict(name="Inter", wght=600, opsz=14)
MONO = dict(name="JetBrainsMono", wght=400)
MONO6 = dict(name="JetBrainsMono", wght=600)


def glyphs(spec, text, size, tracking=0.0):
    """Return ([(d, x_offset)], total_width) for text at size; tracking in em."""
    spec = dict(spec)
    f = font(spec.pop("name"), **spec)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(f, buf, {"kern": True, "liga": False})
    s = size / f.face.upem
    out, x = [], 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}")
        f.draw_glyph_with_pen(info.codepoint, pen)
        out.append((pen.getCommands(), x + pos.x_offset * s))
        x += pos.x_advance * s + tracking * size
    return out, x - tracking * size * (1 if text else 0), s


def text(spec, t, size, x, y, fill=PEARL, tracking=0.0, anchor="start", attrs="", per_glyph=None):
    """Render text as paths. per_glyph(i) -> extra attrs for each glyph group (for staggered animation)."""
    gl, w, s = glyphs(spec, t, size, tracking)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    parts = []
    for i, (d, gx) in enumerate(gl):
        if not d:
            continue
        p = f'<path transform="translate({x+gx:.1f} {y:.1f}) scale({s:.5f} {-s:.5f})" d="{d}"/>'
        if per_glyph:
            p = f'<g {per_glyph(i)}>{p}</g>'
        parts.append(p)
    return f'<g fill="{fill}" {attrs}>{"".join(parts)}</g>', w


def width(spec, t, size, tracking=0.0):
    return glyphs(spec, t, size, tracking)[1]


def save(name, body):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n' + body)


def grad(id_, stops=SPECTRUM, x2="1", extra=""):
    st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="0" {extra}>{st}</linearGradient>'


DOTS = f'''<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1" fill="#fff" fill-opacity=".09"/></pattern>
    <pattern id="dotsHi" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.2" fill="{PEACH}"/></pattern>'''

EASE = "cubic-bezier(.16,1,.3,1)"
CSS_BASE = f"""
      @keyframes rise{{from{{transform:translateY(105%)}}to{{transform:translateY(0)}}}}
      @keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
      @keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
      @keyframes draw{{to{{stroke-dashoffset:0}}}}
      @keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}
      @keyframes ping{{0%{{transform:scale(1);opacity:.7}}100%{{transform:scale(3.2);opacity:0}}}}
      @keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
      .g{{transform-box:fill-box;transform:translateY(105%);animation:rise .9s {EASE} forwards}}
      .fade{{opacity:0;animation:fade .8s ease forwards}}
      .up{{opacity:0;animation:up .8s {EASE} forwards}}
      .pulse{{animation:pulse 2s ease-in-out infinite}}
      .ping{{transform-box:fill-box;transform-origin:center;animation:ping 2s ease-out infinite}}
      .blink{{animation:blink 1s step-end infinite}}"""


def chip(x, y, label, dot=True, size=11):
    """Mono uppercase pill with pulsing dot (like the site's 'COMMUNITY GROWTH STUDIO' chip)."""
    tw = width(MONO6, label, size, 0.14)
    pad = 14
    w = tw + pad * 2 + (16 if dot else 0)
    h = 30
    t, _ = text(MONO6, label, size, x + pad + (16 if dot else 0), y + 19.5, PEARL, 0.14)
    d = (f'<circle class="ping" cx="{x+pad+4}" cy="{y+15}" r="3.5" fill="{EMBER}"/>'
         f'<circle cx="{x+pad+4}" cy="{y+15}" r="3.5" fill="{PEARL}"/>') if dot else ""
    return (f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="15" fill="{BG2}" stroke="{LINE2}"/>{d}{t}', w)


def rise_text(spec, t, size, x, y, delay, step=0.035, fill=PEARL, tracking=0.0, outline=False, clip_id=None, anchor="start"):
    """Per-glyph rise reveal inside a clipping band (site-style headline reveal)."""
    if outline:
        g, w = text(spec, t, size, x, y, "none", tracking, anchor,
                    attrs=f'stroke="{fill}" stroke-width="{1.4/ (size/1000):.1f}" stroke-linejoin="round"',
                    per_glyph=lambda i: f'class="g" style="animation-delay:{delay+i*step:.3f}s"')
    else:
        g, w = text(spec, t, size, x, y, fill, tracking, anchor,
                    per_glyph=lambda i: f'class="g" style="animation-delay:{delay+i*step:.3f}s"')
    return g, w


# ================================================================== HEADER
def header():
    W, H = 1200, 500
    big = 132
    tr = -0.045
    l1, w1 = rise_text(DISPLAY, "LEON", big, 56, 300, 0.25, tracking=tr)
    l2, w2 = rise_text(DISPLAY, "DR.LNX.", big, 56, 420, 0.45, tracking=-0.02, outline=True)
    chip_svg, _ = chip(56, 52, "DEVELOPER AT N3XT AGENCY")
    sub, _ = text(SANS, "Discord systems, automation & internal tooling.", 15, 56, 112, MUTED)
    st_lbl, _ = text(MONO, "STATUS", 11, W - 56, 66, MUTED, 0.14, "end")
    st1a, wa = text(SANS, " — building N3XT.sys", 15, W - 56, 92, MUTED, anchor="end")
    st1b, _ = text(SANS6, "Available", 15, W - 56 - wa, 92, PEARL, anchor="end")
    st2, _ = text(SANS, "Custom systems · Scoping calls · Dedicated instances", 15, W - 56, 112, MUTED, anchor="end")
    foot, _ = text(MONO, "FOR COMMUNITIES THAT WANT SYSTEMS, NOT JUST A SERVER", 10.5, 58, 468, MUTED, 0.14)

    # rotating circular badge
    cx, cy, r = 1010, 330, 92
    ring_txt = "N3XT AGENCY ✦ DISCORD SYSTEMS ✦ AUTOMATION ✦ "
    gl, tw, s = glyphs(MONO6, ring_txt.replace("✦", "·"), 13, 0.32)
    circ = 2 * math.pi * r
    scale = circ / tw
    ring = []
    for d, gx in gl:
        if not d:
            continue
        ang = (gx * scale) / r  # radians along circle
        deg = math.degrees(ang) - 90
        px, py = cx + r * math.cos(ang - math.pi / 2), cy + r * math.sin(ang - math.pi / 2)
        ring.append(f'<path transform="translate({px:.1f} {py:.1f}) rotate({deg+90:.2f}) translate(0 4.5) scale({s:.5f} {-s:.5f})" d="{d}"/>')
    arrow = f'<path d="M{cx-14} {cy+14}L{cx+14} {cy-14}M{cx-6} {cy-14}H{cx+14}V{cy+6}" fill="none" stroke="{EMBER_INK}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'

    save("header.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Leon — Dr.Lnx, Developer at N3XT Agency">
  <defs>
    {DOTS}
    {grad("spec")}
    <linearGradient id="orb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2F2F4"/><stop offset=".5" stop-color="#F2C9B6"/><stop offset="1" stop-color="{EMBER}"/></linearGradient>
    <radialGradient id="warm" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{EMBER}" stop-opacity=".22"/><stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>
    <radialGradient id="spot" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
    <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".035"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <mask id="spotMask"><rect width="{W}" height="{H}" fill="#000"/><circle class="roam" cx="0" cy="0" r="230" fill="url(#spot)"/></mask>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>
    <clipPath id="band1"><rect x="0" y="170" width="{W}" height="135"/></clipPath>
    <clipPath id="band2"><rect x="0" y="290" width="{W}" height="135"/></clipPath>
    <style>{CSS_BASE}
      @keyframes roam{{0%{{transform:translate(220px,160px)}}25%{{transform:translate(760px,120px)}}50%{{transform:translate(980px,380px)}}75%{{transform:translate(420px,420px)}}100%{{transform:translate(220px,160px)}}}}
      @keyframes spin{{to{{transform:rotate(360deg)}}}}
      @keyframes breathe{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.06)}}}}
      @keyframes drift{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-60px,-30px)}}}}
      @keyframes sweep{{from{{transform:translateX(-420px)}}to{{transform:translateX({W}px)}}}}
      @keyframes underline{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
      .roam{{animation:roam 16s ease-in-out infinite}}
      .spin{{transform-origin:{cx}px {cy}px;animation:spin 26s linear infinite}}
      .orb{{transform-origin:{cx}px {cy}px;animation:breathe 3.2s ease-in-out infinite}}
      .drift{{animation:drift 14s ease-in-out infinite}}
      .sweep{{animation:sweep 4.5s {EASE} 1.4s infinite}}
      .ul{{transform-origin:56px 0;transform:scaleX(0);animation:underline 1.2s {EASE} 1s forwards}}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="{BG}"/>
    <rect width="{W}" height="{H}" fill="url(#sheen)"/>
    <rect width="{W}" height="{H}" fill="url(#dots)"/>
    <rect width="{W}" height="{H}" fill="url(#dotsHi)" mask="url(#spotMask)" opacity=".55"/>
    <circle class="drift" cx="1040" cy="420" r="320" fill="url(#warm)"/>

    <g class="up" style="animation-delay:.05s">{chip_svg}</g>
    <g class="up" style="animation-delay:.15s">{sub}</g>
    <g class="up" style="animation-delay:.2s">{st_lbl}{st1b}{st1a}{st2}</g>
    <circle class="pulse" cx="{W-56-wa-width(SANS6,'Available',15)-12}" cy="87" r="3.5" fill="{EMBER}"/>

    <g clip-path="url(#band1)">{l1}</g>
    <g clip-path="url(#band2)">{l2}</g>

    <g class="fade" style="animation-delay:.9s">
      <g class="spin" fill="{MUTED}">{"".join(ring)}</g>
      <circle cx="{cx}" cy="{cy}" r="{r+22}" fill="none" stroke="{LINE2}"/>
      <circle cx="{cx}" cy="{cy}" r="{r-22}" fill="none" stroke="{LINE}"/>
      <g class="orb"><circle cx="{cx}" cy="{cy}" r="46" fill="url(#orb)"/>{arrow}</g>
    </g>

    <rect x="56" y="446" width="{W-112}" height="1" fill="{LINE2}"/>
    <rect class="ul" x="56" y="445.5" width="{W-112}" height="2" fill="url(#spec)" opacity=".9"/>
        <g class="up" style="animation-delay:1.1s">{foot}</g>
    <g class="up" style="animation-delay:1.2s">{text(MONO, "© 2026 · BASED IN GERMANY", 10.5, W-56, 468, MUTED, 0.14, "end")[0]}</g>
  </g>
  <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="19.5" fill="none" stroke="{LINE}"/>
</svg>
''')


# ================================================================== TICKER
def ticker():
    W, H = 1200, 58
    items = ["DISCORD SYSTEMS", "AUTOMATION", "INTERNAL TOOLING", "BOT PLATFORMS",
             "ONE CODEBASE", "ONE DATASET", "ONE INSTANCE", "BUILT TO SURVIVE RESTARTS"]
    size, tr, gap = 13, 0.16, 26
    x, parts = 0.0, []
    for it in items:
        t, w = text(MONO6, it, size, x, 34, PEARL if len(parts) % 4 == 0 else MUTED, tr)
        parts.append(t)
        x += w + gap
        cx = x
        parts.append(f'<path transform="translate({cx:.1f} 29.5)" d="M0 -6C0.8 -1.2 1.2 -0.8 6 0C1.2 0.8 0.8 1.2 0 6C-0.8 1.2 -1.2 0.8 -6 0C-1.2 -0.8 -0.8 -1.2 0 -6Z" fill="{EMBER}"/>')
        x += gap
    period = x
    reps = math.ceil(W / period) + 1
    row = "".join(f'<g transform="translate({period*i:.1f} 0)">{"".join(parts)}</g>' for i in range(reps))
    save("ticker.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{' · '.join(items)}">
  <defs>
    <linearGradient id="fadeL" x1="0" x2="1"><stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></linearGradient>
    <linearGradient id="fadeR" x1="0" x2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
    <style>@keyframes mq{{from{{transform:translateX(0)}}to{{transform:translateX(-{period:.1f}px)}}}}.mq{{animation:mq {period/45:.1f}s linear infinite}}</style>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{BG}"/>
    <g class="mq">{row}</g>
    <rect width="120" height="{H}" fill="url(#fadeL)"/>
    <rect x="{W-120}" width="120" height="{H}" fill="url(#fadeR)"/>
  </g>
  <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="13.5" fill="none" stroke="{LINE}"/>
</svg>
''')


# ================================================================== BUTTONS
ARROW_R = '<path d="M-6 0H6M1 -5L6 0L1 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
ARROW_UR = '<path d="M-5 5L5 -5M-3 -5H5V3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'


def button(name, label, kind, arrow):
    size, H = 16, 56
    tw = width(SANS6, label, size)
    W = round(30 + tw + 22 + 36 + 10)
    if kind == "ember":
        fill_def = f'''<linearGradient id="bf" x1="0" y1="0" x2="1" y2=".25" gradientUnits="objectBoundingBox">
      <stop offset=".30" stop-color="#D9D9DC"/><stop offset=".62" stop-color="#EDC3B3"/><stop offset=".82" stop-color="{EMBER}"/><stop offset=".94" stop-color="#FFFFFF"/></linearGradient>'''
        bg, txt, circ, circ_ink, stroke = "url(#bf)", EMBER_INK, EMBER_INK, "#FFD9C9", "none"
    elif kind == "pearl":
        fill_def = ""
        bg, txt, circ, circ_ink, stroke = "#FFFFFF", "#0A0A0B", "#0A0A0B", "#FFFFFF", "none"
    else:
        fill_def = ""
        bg, txt, circ, circ_ink, stroke = "#0B0B0C", PEARL, PEARL, "#0A0A0B", LINE2
    t, _ = text(SANS6, label, size, 30, 34, txt, -0.01)
    ax = W - 10 - 18
    save(name, f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
  <defs>{fill_def}
    <clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath>
    <linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <style>
      @keyframes shine{{0%,60%{{transform:translateX(-160px) skewX(-18deg)}}100%{{transform:translateX({W+60}px) skewX(-18deg)}}}}
      @keyframes nudge{{0%,70%,100%{{transform:translate(0,0)}}85%{{transform:translate(3px,{"-3px" if arrow == "ur" else "0"})}}}}
      .shine{{animation:shine 4.2s cubic-bezier(.76,0,.24,1) infinite}}
      .nudge{{animation:nudge 2.6s ease-in-out infinite}}
    </style>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{bg}"/>
    <rect class="shine" x="-160" y="-10" width="90" height="{H+20}" fill="url(#sh)" opacity="{.5 if kind != 'dark' else .12}"/>
  </g>
  <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="27.5" fill="none" stroke="{stroke}"/>
  {t}
  <circle cx="{ax}" cy="28" r="18" fill="{circ}"/>
  <g transform="translate({ax} 28)" color="{circ_ink}"><g class="nudge">{ARROW_UR if arrow == "ur" else ARROW_R}</g></g>
</svg>
''')


# ================================================================== NAV
def nav(name, idx, label):
    H = 40
    n, nw = text(MONO, f"{idx:02d}", 11, 18, 24.5, DIM, 0.1)
    l, lw = text(SANS6, label, 14, 18 + nw + 10, 25, PEARL)
    W = round(18 + nw + 10 + lw + 20)
    save(name, f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
  <defs><style>
    @keyframes hl{{0%,100%{{stroke-opacity:.14}}50%{{stroke-opacity:.45}}}}
    .b{{animation:hl 4s ease-in-out {idx*0.5:.1f}s infinite}}
  </style></defs>
  <rect class="b" x=".5" y=".5" width="{W-1}" height="{H-1}" rx="19.5" fill="{BG}" stroke="#fff" stroke-opacity=".14"/>
  {n}{l}
</svg>
''')


# ================================================================== SECTION HEADLINES
def section(name, idx, total, eyebrow, solid, outline, note):
    W, H = 1200, 200
    size, tr = 84, -0.045
    gap = 22
    w_solid = width(DISPLAY, solid, size, tr)
    otr = -0.02
    w_out = width(DISPLAY, outline, size, otr)
    note_w = max(width(SANS, ln, 15) for ln in note.split("\n"))
    max_w = W - 56 - 56 - note_w - 48
    if w_solid + gap + w_out > max_w:
        size *= max_w / (w_solid + gap + w_out)
        w_solid = width(DISPLAY, solid, size, tr)
        gap *= size / 84
    base = 160
    g1, _ = rise_text(DISPLAY, solid, size, 56, base, 0.15, tracking=tr)
    g2, _ = rise_text(DISPLAY, outline, size, 56 + w_solid + gap, base, 0.15 + len(solid) * 0.035, tracking=otr, outline=True)
    chip_svg, _ = chip(56, 32, f"({idx:02d}) — {eyebrow}")
    cnt, _ = text(MONO, f"{idx:02d} / {total:02d}", 11, W - 56, 52, MUTED, 0.14, "end")
    nl = note.split("\n")
    notes = "".join(text(SANS, ln, 15, W - 56, 122 + i * 21, MUTED, anchor="end")[0] for i, ln in enumerate(nl))
    save(name, f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{solid} {outline}">
  <defs>
    {DOTS}
    {grad("spec")}
    <radialGradient id="warm" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{EMBER}" stop-opacity=".16"/><stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>
    <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".035"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>
    <clipPath id="band"><rect x="0" y="{base-size*0.8:.0f}" width="{W}" height="{size*0.84:.0f}"/></clipPath>
    <style>{CSS_BASE}
      @keyframes drift{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-120px,10px)}}}}
      @keyframes underline{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
      @keyframes sweep{{0%{{transform:translateX(-300px)}}60%,100%{{transform:translateX({W+300}px)}}}}
      .drift{{animation:drift 12s ease-in-out infinite}}
      .ul{{transform-origin:56px 0;transform:scaleX(0);animation:underline 1.3s {EASE} .6s forwards}}
      .sweep{{animation:sweep 6s cubic-bezier(.76,0,.24,1) 2s infinite}}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="{BG}"/>
    <rect width="{W}" height="{H}" fill="url(#sheen)"/>
    <rect width="{W}" height="{H}" fill="url(#dots)"/>
    <circle class="drift" cx="1100" cy="200" r="260" fill="url(#warm)"/>
    <g class="up" style="animation-delay:.05s">{chip_svg}</g>
    <g class="up" style="animation-delay:.1s">{cnt}</g>
    <g class="up" style="animation-delay:.45s">{notes}</g>
    <g clip-path="url(#band)">{g1}{g2}</g>
    <rect x="56" y="{H-22}" width="{W-112}" height="1" fill="#fff" fill-opacity=".1"/>
    <rect class="ul" x="56" y="{H-22.5}" width="{(W-112)*0.28:.0f}" height="2" fill="url(#spec)"/>
    <rect class="sweep" x="0" y="{H-23}" width="300" height="3" fill="url(#spec)" opacity=".8"/>
  </g>
  <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="19.5" fill="none" stroke="{LINE}"/>
</svg>
''')


# ================================================================== TERMINAL
def terminal():
    W, H = 900, 420
    s = 14.5
    lines_svg, delay = [], 0.0
    cw = width(MONO, "M", s)

    def type_line(y, segs, start, speed=0.045):
        """segs: [(text, color)] typed char by char."""
        x, out, i = 28.0, [], 0
        for t, col in segs:
            g, w = text(MONO, t, s, x, y, col,
                        per_glyph=lambda k, i0=i: f'class="tc" style="animation-delay:{start+(i0+k)*speed:.3f}s"')
            out.append(g)
            x += w
            i += len(t)
        return "".join(out), start + i * speed, x

    def show_line(y, segs, at, x0=28.0):
        x, out = x0, []
        for t, col in segs:
            g, w = text(MONO6 if col == PEARL else MONO, t, s, x, y, col)
            out.append(g)
            x += w
        return f'<g class="ln" style="animation-delay:{at:.2f}s">{"".join(out)}</g>', x

    cmd, t_end, cmd_x = type_line(82, [("❯ ", EMBER), ("n3xt deploy --guild community", PEARL)], 0.5)
    L = [cmd]
    y, at = 120, t_end + 0.35
    rows = [
        [("▸ ", DIM), ("loading config", MUTED), (" ··················· ", "#3A3A3E"), ("ok", PEACH)],
        [("▸ ", DIM), ("guild lock", MUTED), (" ······················· ", "#3A3A3E"), ("verified", PEACH)],
        [("▸ ", DIM), ("modules", MUTED)],
    ]
    for r in rows:
        g, _ = show_line(y, r, at); L.append(g); y += 28; at += 0.45
    mods = ["tickets", "moderation", "recruitment", "engagement", "tempvoice",
            "surveys", "anti-raid", "appeals", "audit-logs", "panels"]
    # module chips
    mx, my = 46.0, y - 16
    for i, m in enumerate(mods):
        tw = width(MONO, m, 12.5)
        if mx + tw + 26 > W - 40:
            mx, my = 46.0, my + 34
        t, _ = text(MONO, m, 12.5, mx + 12, my + 17.5, PEARL)
        L.append(f'<g class="ln" style="animation-delay:{at + i*0.07:.2f}s"><rect x="{mx:.1f}" y="{my}" width="{tw+24:.1f}" height="25" rx="12.5" fill="#151516" stroke="{LINE2}"/>{t}</g>')
        mx += tw + 32
    at += len(mods) * 0.07 + 0.3
    y = my + 25 + 32
    g, _ = show_line(y, [("▸ ", DIM), ("restoring scheduled jobs", MUTED), (" ········ ", "#3A3A3E"), ("state recovered", PEACH)], at); L.append(g); y += 28; at += 0.45
    g, xe = show_line(y, [("▸ ", DIM), ("tsc · eslint · vitest", MUTED)], at); L.append(g)
    bx = 330
    L.append(f'<g class="ln" style="animation-delay:{at:.2f}s"><rect x="{bx}" y="{y-11}" width="260" height="12" rx="6" fill="#151516" stroke="{LINE2}"/><rect class="bar" style="animation-delay:{at+0.1:.2f}s" x="{bx}" y="{y-11}" width="260" height="12" rx="6" fill="url(#spec)"/></g>')
    at += 1.4
    g, _ = show_line(y, [("passed", PEACH)], at, bx + 276); L.append(g); y += 40; at += 0.5
    ok, okw = show_line(y, [("N3XT.sys online", PEARL), ("  —  one bot, one dataset, one instance", MUTED)], at, 50)
    L.append(f'<g class="ln" style="animation-delay:{at:.2f}s"><path d="M29 {y-5}L34 {y}L43 {y-11}" fill="none" stroke="{EMBER}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g>')
    L.append(ok)
    live_lbl, lw = text(MONO6, "LIVE", 11, W - 40, y - 1, PEARL, 0.14, "end")
    L.append(f'<g class="ln" style="animation-delay:{at+0.2:.2f}s"><rect x="{W-40-lw-34:.1f}" y="{y-19}" width="{lw+46:.1f}" height="26" rx="13" fill="#151516" stroke="{LINE2}"/><circle class="ping" cx="{W-40-lw-18:.1f}" cy="{y-6}" r="3.5" fill="{EMBER}"/><circle cx="{W-40-lw-18:.1f}" cy="{y-6}" r="3.5" fill="{EMBER}"/>{live_lbl}</g>')
    y += 30; at += 0.5
    pr, pw = text(MONO, "❯ ", s, 28, y, EMBER)
    L.append(f'<g class="ln" style="animation-delay:{at:.2f}s">{pr}<rect class="blink" x="{28+pw:.1f}" y="{y-13}" width="{cw*0.9:.1f}" height="17" fill="{PEARL}"/></g>')
    H = int(y + 28)
    title, _ = text(MONO, "n3xt.sys — operator console", 12, W / 2, 28, MUTED, 0.04, "middle")
    save("terminal.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="N3XT.sys boot sequence">
  <defs>
    {grad("spec")}
    <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".04"/><stop offset=".3" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="20"/></clipPath>
    <style>{CSS_BASE}
      @keyframes tc{{to{{opacity:1}}}}
      @keyframes ln{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:translateX(0)}}}}
      @keyframes bar{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
      .tc{{opacity:0;animation:tc .01s linear forwards}}
      .ln{{opacity:0;animation:ln .4s {EASE} forwards}}
      .bar{{transform-box:fill-box;transform-origin:left center;transform:scaleX(0);animation:bar 1.2s cubic-bezier(.76,0,.24,1) forwards}}
    </style>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{CARD}"/>
    <rect width="{W}" height="{H}" fill="url(#sheen)"/>
    <rect y="48" width="{W}" height="1" fill="#fff" fill-opacity=".07"/>
  </g>
  <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="19.5" fill="none" stroke="#fff" stroke-opacity=".09"/>
  <circle cx="28" cy="24" r="5.5" fill="{EMBER}"/><circle cx="46" cy="24" r="5.5" fill="#2A2A2D"/><circle cx="64" cy="24" r="5.5" fill="#2A2A2D"/>
  {title}
  {text(MONO, "TS · NODE 20", 10.5, W-24, 28, DIM, 0.14, "end")[0]}
  {"".join(L)}
</svg>
''')


# ================================================================== FOOTER
def footer():
    W, H = 1200, 320
    size, tr = 260, -0.03
    word = "N3XT"
    w = width(DISPLAY, word, size, tr)
    if w > W - 112:
        size *= (W - 112) / w
    outline, ww = text(DISPLAY, word, size, W / 2, 282, "none", tr, "middle",
                       attrs=f'stroke="#fff" stroke-opacity=".16" stroke-width="{1.2/(size/1000):.1f}"')
    filled, _ = text(DISPLAY, word, size, W / 2, 282, "#fff", tr, "middle")
    l1, _ = text(MONO, "N3XT AGENCY — DISCORD AGENCY & COMMUNITY INFRASTRUCTURE", 10.5, 56, 40, MUTED, 0.14)
    l2, _ = text(MONO, "LEON · DR.LNX", 10.5, W - 56, 40, MUTED, 0.14, "end")
    save("footer.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="N3XT Agency">
  <defs>
    {DOTS}
    <linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{EMBER}" stop-opacity="0"/><stop offset=".35" stop-color="#F2C9B6"/><stop offset=".5" stop-color="#FFFFFF"/><stop offset=".65" stop-color="{EMBER}"/><stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></linearGradient>
    <mask id="word"><rect width="{W}" height="{H}" fill="#000"/>{filled}</mask>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>
    <style>
      @keyframes beam{{0%{{transform:translateX(-520px)}}70%,100%{{transform:translateX({W+120}px)}}}}
      .beam{{animation:beam 5.5s cubic-bezier(.76,0,.24,1) .4s infinite}}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="{BG}"/>
    <rect width="{W}" height="{H}" fill="url(#dots)"/>
    <rect y="62" x="56" width="{W-112}" height="1" fill="#fff" fill-opacity=".1"/>
    {l1}{l2}
    <g mask="url(#word)"><rect width="{W}" height="{H}" fill="#fff" fill-opacity=".04"/><rect class="beam" x="0" y="0" width="520" height="{H}" fill="url(#beam)" opacity=".85"/></g>
    {outline}
  </g>
  <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="19.5" fill="none" stroke="{LINE}"/>
</svg>
''')


header()
ticker()
terminal()
footer()
button("btn-website.svg", "n3xt-agency.com", "ember", "ur")
button("btn-contact.svg", "leon.holetz@n3xt-agency.com", "pearl", "r")
for i, n in enumerate(["Overview", "Work", "Stack", "How I build", "Contact"], 1):
    nav(f"nav-{n.lower().replace(' ', '-')}.svg", i, n)
section("h-overview.svg", 1, 5, "OVERVIEW", "ONE SYSTEM.", "NOT FIVE.", "Support, moderation, recruitment\nand engagement — consolidated.")
section("h-work.svg", 2, 5, "WORK", "SELECTED", "WORK.", "N3XT.sys — a complete Discord\nserver operating system.")
section("h-stack.svg", 3, 5, "STACK", "THE", "STACK.", "TypeScript, Node, SQLite\nand a lot of GitHub Actions.")
section("h-how-i-build.svg", 4, 5, "PRINCIPLES", "HOW I", "BUILD.", "Four rules every system\nI ship has to follow.")
section("h-contact.svg", 5, 5, "CONTACT", "LET'S", "TALK.", "Custom systems, deployments\nor a quick scoping call.")
print("ok")
