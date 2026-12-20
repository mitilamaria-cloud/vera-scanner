#!/usr/bin/env python3
"""Genera los SVG del logotipo VALIA a partir de medidas tomadas de assets/*.png.

Unidad base: 1 u = 1 px de assets/logo-dark.png (2240x1260), la reproducción más limpia.
Origen (0,0) = esquina superior izquierda de la barra más alta / caja del logo.

Uso:  python3 brand/build_svgs.py [ruta/a/Poppins-Regular.ttf]
La fuente sólo se usa para convertir el tagline a <path>; sin ella se reutiliza el
path ya generado en valia-logo-tagline.svg.
"""
import os, re, sys

OUT = os.path.dirname(os.path.abspath(__file__))

# ---------- Colores extraídos (píxel dominante de cada forma) ----------
DARK_BG = "#082340"           # fondo de logo-dark.png
DARK = dict(b1="#85BEF1", b2="#295882", b3="#E2CA64", text="#FFFCF7")
LIGHT = dict(b1="#99C9F3", b2="#1A426D", b3="#E2CA64", text="#1A426D")

# ---------- Isotipo: 3 barras alineadas por la base ----------
BAR_W, BAR_PITCH, BAR_RX = 60, 68.75, 8      # gap = 8.75 u
BAR_H = (84, 116, 140)                      # 0.60 : 0.83 : 1
ICON_W, ICON_H = BAR_PITCH * 2 + BAR_W, 140  # 197.5 x 140

# ---------- Letras (cap height 110, trazo ~11) ----------
CAP, TEXT_X, TEXT_Y = 110, 247, 16           # texto centrado verticalmente con el isotipo
GLYPHS = {
    "V": ("M0 0H11.6L54 95.6L96.4 0H108L59.75 110H48.25Z", 108),
    "A": ("M0 110L50 0H60.5L110.5 110H99.2L86.33 81H24.17L11.3 110Z"
          "M55.25 11L82.1 71.4H28.4Z", 110.5),
    "L": ("M0 0H11V100H72.4V110H0Z", 72.4),
    "I": ("M0 0H11V110H0Z", 11),
}
# posición x de cada letra respecto del inicio de la V (tracking medido)
LETTERS = [("V", 0), ("A", 150.8), ("L", 321.8), ("I", 455.5), ("A", 527)]
LOGO_W = TEXT_X + 527 + 110.5                # 884.5

# ---------- Línea + tagline (medidos en logo-light.png, escala 1.118) ----------
LINE = dict(x=57.6, y=208.4, w=769.3, h=11.6)
TAGLINE = "The platform that brings both modules together."
TAG_INK_W, TAG_BASELINE = 1755.8, 390.9


def fmt(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def icon_shapes(c):
    out = []
    for i, h in enumerate(BAR_H):
        out.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>'
                   % (fmt(i * BAR_PITCH), fmt(ICON_H - h), BAR_W, h, BAR_RX, c["b%d" % (i + 1)]))
    return out


def wordmark(color):
    d = []
    for ch, x in LETTERS:
        path, _ = GLYPHS[ch]
        d.append('<path transform="translate(%s %s)" d="%s"/>' % (fmt(TEXT_X + x), TEXT_Y, path))
    return ['<g fill="%s" fill-rule="evenodd">' % color] + ["  " + p for p in d] + ["</g>"]


def svg(vb, body, title):
    x, y, w, h = vb
    head = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s %s %s %s" width="%s" height="%s" '
            'role="img" aria-label="%s">' % (fmt(x), fmt(y), fmt(w), fmt(h), fmt(w), fmt(h), title))
    return "\n".join([head, "  <title>%s</title>" % title] + ["  " + b for b in body] + ["</svg>", ""])


def tagline_path(font_path):
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.boundsPen import BoundsPen
    import uharfbuzz as hb
    f = TTFont(font_path); gs = f.getGlyphSet()
    font = hb.Font(hb.Face(hb.Blob.from_file_path(font_path)))
    buf = hb.Buffer(); buf.add_str(TAGLINE); buf.guess_segment_properties(); hb.shape(font, buf, {})
    names = [f.getGlyphName(i.codepoint) for i in buf.glyph_infos]
    xs, x = [], 0
    for p in buf.glyph_positions:
        xs.append(x + p.x_offset); x += p.x_advance
    b0 = BoundsPen(gs); gs[names[0]].draw(b0)
    bl = BoundsPen(gs); gs[names[-1]].draw(bl)
    ink0, ink1 = xs[0] + b0.bounds[0], xs[-1] + bl.bounds[2]
    s = TAG_INK_W / (ink1 - ink0)
    left = LOGO_W / 2 - TAG_INK_W / 2
    pen = SVGPathPen(gs, ntos=lambda v: fmt(v))
    for n, gx in zip(names, xs):
        tp = TransformPen(pen, (s, 0, 0, -s, left + (gx - ink0) * s, TAG_BASELINE))
        gs[n].draw(tp)
    return pen.getCommands(), left, s


def main():
    files = {}
    files["valia-icon.svg"] = svg((0, 0, ICON_W, ICON_H), icon_shapes(DARK), "VALIA")
    files["valia-logo-dark.svg"] = svg((0, 0, LOGO_W, ICON_H),
                                       icon_shapes(DARK) + wordmark(DARK["text"]), "VALIA")
    files["valia-logo-light.svg"] = svg((0, 0, LOGO_W, ICON_H),
                                        icon_shapes(LIGHT) + wordmark(LIGHT["text"]), "VALIA")

    tag_file = os.path.join(OUT, "valia-logo-tagline.svg")
    if len(sys.argv) > 1:
        d, left, _ = tagline_path(sys.argv[1])
    else:
        d = re.search(r'id="tagline" d="([^"]+)"', open(tag_file).read()).group(1)
        left = LOGO_W / 2 - TAG_INK_W / 2
    pad = 20
    vb = (left - pad, -pad, TAG_INK_W + 2 * pad, 420 + 2 * pad - pad)
    body = icon_shapes(LIGHT) + wordmark(LIGHT["text"]) + [
        '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>'
        % (LINE["x"], LINE["y"], LINE["w"], LINE["h"], fmt(LINE["h"] / 2), LIGHT["text"]),
        '<path id="tagline" fill="%s" d="%s"/>' % (LIGHT["text"], d),
    ]
    files["valia-logo-tagline.svg"] = svg(vb, body, "VALIA — The platform that brings both modules together.")

    for name, content in files.items():
        with open(os.path.join(OUT, name), "w") as fh:
            fh.write(content)
        print("wrote", name, len(content), "bytes")


if __name__ == "__main__":
    main()
