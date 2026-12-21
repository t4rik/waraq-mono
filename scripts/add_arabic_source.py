#!/usr/bin/env python3
"""Add Cascadia Code's Arabic to Paper Mono's glyphs source, for all weights.

usage: add_arabic_source.py PaperMono.glyphspackage CASCADIA/sources

Paper Mono has three masters (at 30, 86 and 160). Each Paper instance gets the
Cascadia weight listed in WEIGHTS; the masters carry 30/86/160 and the other
instances become brace layers inside each Arabic glyph.
Outlines are scaled uniformly by 606/1200 so Cascadia's 1200 cell fits Paper's.
Only new files are written and fontinfo.plist/order.plist are edited in place,
so the existing sources keep their formatting.
Needs glyphsLib, fontMath and ufoLib2.
"""

import io
import re
import sys
import unicodedata
import uuid
from itertools import pairwise
from pathlib import Path

import ufoLib2
from fontMath import MathGlyph
from fontTools.pens.pointPen import AbstractPointPen
from glyphsLib import GSFont
from glyphsLib.classes import GSAnchor, GSGlyph, GSLayer
from glyphsLib.pens import LayerPointPen
from glyphsLib.types import Point
from glyphsLib.writer import Writer

MASTERS = ["CascadiaCode-ExtraLight", "CascadiaCode-Regular", "CascadiaCode-Bold"]
# Paper Mono axis coordinate -> Cascadia user weight (Thin..ExtraBold).
WEIGHTS = {30: 200, 50: 200, 66: 200, 86: 350, 94: 400, 110: 500, 126: 600, 160: 700}
# Cascadia's weight axis map (user weight -> design coordinate of its UFO masters).
AVAR = [(200, 140), (300, 260), (350, 380), (400, 500), (600, 650), (700, 750)]
DESIGN = {"light": 140, "regular": 500, "bold": 750}
SOURCE_CELL = 1200
ARABIC_RANGES = [(0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF)]
ARABIC_NAME = re.compile(r"-(ar|farsi|persian)(\.|$)|^uni(08B|FBC)")
FEATURES = ["init", "medi", "fina", "rlig"]
# With a second `_top.dot` anchor these two marks attach inside the dots of ة ت ث etc.
SINGLE_TOP = {"fathatan-ar", "alefabove-ar"}
SUFFIX = {"<initial>": ".init", "<medial>": ".medi", "<final>": ".fina", "<isolated>": ""}


class ScalePen(AbstractPointPen):
    """Scale points and component offsets; the base glyphs are scaled themselves."""

    def __init__(self, out, scale):
        self.out, self.s = out, scale

    def beginPath(self, **kwargs):
        self.out.beginPath()

    def endPath(self):
        self.out.endPath()

    def addPoint(self, pt, segmentType=None, smooth=False, name=None, **kwargs):
        x, y = pt
        self.out.addPoint((round(x * self.s), round(y * self.s)), segmentType, smooth, name)

    def addComponent(self, baseGlyph, transformation, **kwargs):
        xx, xy, yx, yy, dx, dy = transformation
        self.out.addComponent(baseGlyph, (xx, xy, yx, yy, round(dx * self.s), round(dy * self.s)))


def design(weight):
    for (w0, d0), (w1, d1) in pairwise(AVAR):
        if w0 <= weight <= w1:
            return d0 + (d1 - d0) * (weight - w0) / (w1 - w0)


def at(name, weight, light, regular, bold):
    d = design(weight)
    if d == DESIGN["light"]:
        return light[name]
    if d == DESIGN["bold"]:
        return bold[name]
    if d <= DESIGN["regular"]:
        return blend(light[name], regular[name], (d - 140) / (500 - 140))
    return blend(regular[name], bold[name], (d - 500) / (750 - 500))


def blend(a, b, t):
    out = ufoLib2.objects.Glyph(a.name)
    ga, gb = MathGlyph(a), MathGlyph(b)
    mix = ga + (gb - ga) * t
    mix.extractGlyph(out, onlyGeometry=True)
    out.width = mix.width
    for anchor in mix.anchors:
        out.appendAnchor({k: anchor[k] for k in ("name", "x", "y")})
    return out


def feature_code(fea_dir):
    header = (fea_dir / "header.fea").read_text()
    classes = re.findall(r"@arlig\d = \[[^\]]*\];", header)
    lookups = re.findall(r"lookup rlig_arabic_\d \{.*?\} rlig_arabic_\d;", header, re.DOTALL)
    prefix = "\n".join(classes) + "\n\n" + "\n\n".join(lookups) + "\n"
    features = {}
    for tag in FEATURES:
        body = (fea_dir / f"{tag}.fea").read_text().strip()
        body = re.sub(rf"\Afeature {tag} \{{\n|\n?\}} {tag};\Z", "", body)
        features[tag] = ("script arab;\n" if tag != "rlig" else "") + body.strip() + "\n"
    return prefix, features


def glyph_set(ufo, prefix, features):
    """Arabic glyphs, everything the feature code names, and their components."""
    tokens = set(re.findall(r"[A-Za-z_][\w.\-]*", prefix + "".join(features.values())))
    names = {
        g.name
        for g in ufo
        if g.name in tokens
        or (".alt" not in g.name and (ARABIC_NAME.search(g.name)
            or any(lo <= u <= hi for u in g.unicodes for lo, hi in ARABIC_RANGES)))
    }
    todo = list(names)
    while todo:
        for comp in ufo[todo.pop()].components:
            if comp.baseGlyph not in names:
                names.add(comp.baseGlyph)
                todo.append(comp.baseGlyph)
    return names


def quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def glyph_filename(name):
    return re.sub(r"([A-Z])", r"\1_", name).replace(".notdef", "_notdef") + ".glyph"


def edit(text, pattern, repl, flags=re.DOTALL):
    new, n = re.subn(pattern, repl, text, count=1, flags=flags)
    assert n == 1, f"fontinfo.plist: could not find {pattern!r}"
    return new


def main(package, cascadia_sources):
    package, src = Path(package), Path(cascadia_sources)
    font = GSFont(str(package))
    if "beh-ar" in font.glyphs:
        sys.exit("Arabic is already in this source; start from a clean checkout.")
    light, regular, bold = (ufoLib2.Font.open(src / f"{n}.ufo") for n in MASTERS)
    prefix, features = feature_code(src / "features")
    names = glyph_set(regular, prefix, features)
    clash = sorted(n for n in names if n in font.glyphs)
    if clash:
        print("kept Paper Mono's own:", " ".join(clash))
        names -= set(clash)
    order = [g.name for g in regular if g.name in names]
    scale = font.glyphs["space"].layers[0].width / SOURCE_CELL
    masters = {m.axes[0]: m for m in font.masters}
    assert set(masters) <= set(WEIGHTS), "unexpected Paper Mono masters"

    new, by_unicode = {}, {}
    for name in order:
        glyph = GSGlyph(name)
        glyph.script = "arabic"
        glyph.unicodes = [f"{u:04X}" for u in regular[name].unicodes]
        for u in regular[name].unicodes:
            by_unicode[u] = name
        for coord, weight in WEIGHTS.items():
            source = at(name, weight, light, regular, bold)
            layer = GSLayer()
            if coord in masters:
                layer.layerId = layer.associatedMasterId = masters[coord].id
            else:  # brace layer, attached to the nearest master below
                layer.layerId = str(uuid.uuid4()).upper()
                layer.associatedMasterId = masters[max(c for c in masters if c < coord)].id
                layer.attributes["coordinates"] = [coord]
            layer.width = round(source.width * scale)
            source.drawPoints(ScalePen(LayerPointPen(layer), scale))
            for a in source.anchors:
                if name in SINGLE_TOP and a.name == "_top.dot":
                    continue
                layer.anchors[a.name] = GSAnchor(a.name, Point(round(a.x * scale), round(a.y * scale)))
            glyph.layers.append(layer)
        if regular[name].width == 0:
            glyph.category, glyph.subCategory = "Mark", "Nonspacing"
        new[name] = glyph

    # Presentation forms U+FE70-FEFC (what terminals such as VTE ask for).
    for cp in range(0xFE70, 0xFEFD):
        parts = unicodedata.decomposition(chr(cp)).split()
        if len(parts) == 2 and parts[0] in SUFFIX and int(parts[1], 16) in by_unicode:
            target = new.get(by_unicode[int(parts[1], 16)] + SUFFIX[parts[0]])
            if target is not None:
                target.unicodes = list(target.unicodes) + [f"{cp:04X}"]

    # New glyph files.
    for name, glyph in new.items():
        out = io.StringIO()
        Writer(out, format_version=font.format_version).write(glyph)
        text = out.getvalue().replace("background = {\n};\n", "")
        (package / "glyphs" / glyph_filename(name)).write_text(text, encoding="utf-8")

    # order.plist
    order_file = package / "order.plist"
    text = order_file.read_text(encoding="utf-8")
    assert text.rstrip().endswith(")")
    order_file.write_text(text.rstrip()[:-1].rstrip("\n") + ",\n" + ",\n".join(order) + "\n)\n", encoding="utf-8")

    # fontinfo.plist
    info_file = package / "fontinfo.plist"
    text = info_file.read_text(encoding="utf-8")
    text = edit(text, r"(name = glyphOrder;\nvalue = \(\n.*?)(\n\);)", lambda m: m[1] + ",\n" + ",\n".join(order) + m[2])
    text = edit(text, r"(name = unicodeRanges;\nvalue = \()\n(.*?)\n(\);)",
                lambda m: m[1] + "\n" + ",\n".join(str(i) for i in sorted({*map(int, re.findall(r"\d+", m[2])), 13, 67, 69})) + "\n" + m[3])
    text = edit(text, r'("1258")\n(\);)', r'\1,\n"1256"\n\2')
    text = edit(text, r"data = Latn;\ntag = dlng;", 'data = "Latn,Arab";\ntag = dlng;')
    text = edit(text, r"data = Latn;\ntag = slng;", 'data = "Latn,Arab";\ntag = slng;')
    text = edit(text, r"(languagesystem DFLT dflt;\n)", r"\1languagesystem arab dflt;\n")
    prefix_dict = f'{{\ncode = {quote(prefix)};\nname = "Arabic ligature lookups";\n}}'
    text = edit(text, r"(\n\);\nfeatures = \()", lambda m: ",\n" + prefix_dict + m[1])
    feature_dicts = ",\n".join(f"{{\ncode = {quote(code)};\nname = {tag};\n}}" for tag, code in features.items())
    text = edit(text, r"(\n\);\nfontMaster = \()", lambda m: ",\n" + feature_dicts + m[1])
    info_file.write_text(text, encoding="utf-8")
    print(f"Added {len(order)} Arabic glyphs to {package}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
