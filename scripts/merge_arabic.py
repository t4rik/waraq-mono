#!/usr/bin/env python3
"""Add Cascadia's Arabic to Paper Mono Term (Regular or Bold).

usage: merge_arabic.py PaperMonoTerm-Regular.ttf CascadiaMono-SemiLight.ttf OUT.ttf
       merge_arabic.py PaperMonoTerm-Bold.ttf CascadiaMono-SemiBold.ttf OUT.ttf
"""
import io
import sys
import tempfile
import unicodedata

import uharfbuzz as hb
from fontTools import subset
from fontTools.merge import Merger
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem

FAMILY = "Waraq Mono"
VERSION = "1.0.0"
ARABIC = [(0x0600, 0x06FF), (0x0750, 0x077F), (0x0870, 0x08FF),
          (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)]

base_path, arabic_path, out_path = sys.argv[1:]
base = TTFont(base_path)
arabic = TTFont(arabic_path)

wanted = {cp for a, b in ARABIC for cp in range(a, b + 1)} - set(base.getBestCmap())
options = subset.Options(layout_features="*", layout_scripts=["arab"], hinting=False)
subsetter = subset.Subsetter(options)
subsetter.populate(unicodes=wanted)
subsetter.subset(arabic)

# Scale so Cascadia's 1200-unit cell becomes Paper Mono's 606, then share its em.
upem = base["head"].unitsPerEm
cell = base["hmtx"]["space"][0]
source_cell = 1200
scale_upem(arabic, round(arabic["head"].unitsPerEm * cell / source_cell))
arabic["head"].unitsPerEm = upem
for name, (width, lsb) in arabic["hmtx"].metrics.items():
    if width:  # undo rounding drift; marks stay zero-width
        arabic["hmtx"][name] = (round(width / cell) * cell, lsb)

with tempfile.NamedTemporaryFile(suffix=".ttf") as tmp:
    arabic.save(tmp.name)
    font = Merger().merge([base_path, tmp.name])

style = "Bold" if base["OS/2"].usWeightClass == 700 else "Regular"
def add_presentation_forms(font):
    """VTE shapes Arabic with U+FE70-FEFC, so map those to the joined glyphs."""
    data = io.BytesIO()
    font.save(data)
    shaper = hb.Font(hb.Face(data.getvalue()))
    order = font.getGlyphOrder()
    context = {"<isolated>": ("", ""), "<initial>": ("", "\u200d"),
               "<medial>": ("\u200d", "\u200d"), "<final>": ("\u200d", "")}
    forms = {}
    for cp in range(0xFE70, 0xFEFD):
        parts = unicodedata.decomposition(chr(cp)).split()
        if len(parts) != 2:  # skip ligatures; VTE does not ask for them
            continue
        before, after = context[parts[0]]
        buf = hb.Buffer()
        buf.add_str(before + chr(int(parts[1], 16)) + after, len(before), 1)
        buf.guess_segment_properties()
        hb.shape(shaper, buf)
        glyphs = [info.codepoint for info in buf.glyph_infos]
        if len(glyphs) == 1 and glyphs[0]:
            forms[cp] = order[glyphs[0]]
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update(forms)


add_presentation_forms(font)
names = {1: FAMILY, 2: style, 3: f"{FAMILY} {style}", 4: f"{FAMILY} {style}",
         5: f"Version {VERSION}", 6: f"{FAMILY.replace(' ', '')}-{style}",
         0: base["name"].getDebugName(0) + " Arabic glyphs: Copyright (c) 2019 - Present, "
            "Microsoft Corporation.",
         13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
         14: "https://openfontlicense.org"}
font["name"].names = [n for n in font["name"].names
                      if n.nameID not in (*names, 7, 16, 17, 21, 22, 25)]
for name_id, text in names.items():
    font["name"].setName(text, name_id, 3, 1, 0x409)
font["head"].fontRevision = 1.0
font["post"].isFixedPitch = 1
font["OS/2"].panose.bProportion = 9  # monospaced
font["OS/2"].xAvgCharWidth = cell
font.save(out_path)
