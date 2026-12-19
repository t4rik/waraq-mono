#!/usr/bin/env python3
"""Check that Arabic presentation forms (U+FE80-FEF4) place tashkeel like normal shaping.

VTE (GNOME Terminal) shapes Arabic into presentation forms before asking the font
for glyphs, so each form plus a mark must match what HarfBuzz does for the letter
in context. Exits 1 if any font has a mismatch or a missing form.

usage: verify_vte.py FONT.ttf [FONT.ttf ...]
"""

import sys
import unicodedata

import uharfbuzz as hb

CONTEXT = {
    "<isolated>": ("", ""),
    "<initial>": ("", "\u200d"),
    "<medial>": ("\u200d", "\u200d"),
    "<final>": ("\u200d", ""),
}
MARKS = [
    "\u064b", "\u064c", "\u064d", "\u064e", "\u064f", "\u0650", "\u0652",
    "\u0651\u064e",
]


def check(path):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def shape(text, start=0, length=-1):
        buf = hb.Buffer()
        buf.add_str(text, start, length)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        return [
            (i.codepoint, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)
        ]

    total, bad, missing = 0, [], []
    for cp in range(0xFE80, 0xFEF5):
        parts = unicodedata.decomposition(chr(cp)).split()
        if len(parts) != 2:
            continue
        if not font.get_nominal_glyph(cp):
            missing.append(hex(cp))
            continue
        before, after = CONTEXT[parts[0]]
        letter = chr(int(parts[1], 16))
        for mark in MARKS:
            normal = shape(before + letter + mark + after, len(before), 1 + len(mark))
            total += 1
            if shape(chr(cp) + mark) != normal:
                bad.append((hex(cp), [hex(ord(c)) for c in mark]))
    print(f"{path}: checked {total}, mismatched {len(bad)}, missing forms {len(missing)}")
    return not bad and not missing


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [check(path) for path in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)
