#!/usr/bin/env python3
"""Flag Arabic marks whose ink collides with the base letter or another mark.

Shapes each Arabic base letter (isolated) with each common mark, rasterises the
shaped glyphs, and reports pairs whose ink overlaps by more than a few pixels.

usage: check_marks.py [--all] FONT.ttf [FONT.ttf ...]
"""

import sys
import unicodedata

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

ALL = "--all" in sys.argv
SIZE = 200  # pixels per em
TOLERANCE = 25  # overlapping pixels allowed before a pair is flagged
MARKS = [0x064B, 0x064C, 0x064D, 0x064E, 0x064F, 0x0650, 0x0651, 0x0652, 0x0670]
BASE_RANGES = [(0x0621, 0x064A), (0x066E, 0x06D3), (0x06FA, 0x06FF), (0x0750, 0x077F)]


def ink(face, gid, x, y, canvas_shape, origin):
    face.load_glyph(gid, freetype.FT_LOAD_RENDER)
    bmp = face.glyph.bitmap
    mask = np.zeros(canvas_shape, dtype=bool)
    if bmp.width == 0 or bmp.rows == 0:
        return mask
    data = np.array(bmp.buffer, dtype=np.uint8).reshape(bmp.rows, bmp.pitch)[:, : bmp.width] > 64
    left = origin[0] + round(x) + face.glyph.bitmap_left
    top = origin[1] - round(y) - face.glyph.bitmap_top
    h, w = data.shape
    mask[top : top + h, left : left + w] = data
    return mask


def check(path):
    tt = TTFont(path)
    cmap = tt.getBestCmap()
    order = tt.getGlyphOrder()
    hbfont = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    face = freetype.Face(path)
    face.set_pixel_sizes(0, SIZE)
    scale = SIZE / tt["head"].unitsPerEm
    shape = (SIZE * 4, SIZE * 4)
    origin = (SIZE, SIZE * 3)
    bases = [
        cp
        for a, b in BASE_RANGES
        for cp in range(a, b + 1)
        if cp in cmap and unicodedata.category(chr(cp)).startswith("L")
    ]
    flagged, total = [], 0
    for base in bases:
        for mark in MARKS:
            if mark not in cmap:
                continue
            buf = hb.Buffer()
            buf.add_str(chr(base) + chr(mark))
            buf.guess_segment_properties()
            hb.shape(hbfont, buf)
            cursor, pieces = 0, []
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                x = (cursor + pos.x_offset) * scale
                y = pos.y_offset * scale
                pieces.append((order[info.codepoint], ink(face, info.codepoint, x, y, shape, origin)))
                cursor += pos.x_advance
            total += 1
            for i in range(len(pieces)):
                for j in range(i + 1, len(pieces)):
                    overlap = int((pieces[i][1] & pieces[j][1]).sum())
                    if overlap > TOLERANCE:
                        flagged.append((f"U+{base:04X}", f"U+{mark:04X}", pieces[i][0], pieces[j][0], overlap))
    print(f"{path}: checked {total} letter+mark pairs, {len(flagged)} overlapping")
    for item in flagged[: None if ALL else 25]:
        print("  ", *item)
    return not flagged


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [check(p) for p in sys.argv[1:] if p != "--all"]
    sys.exit(0 if all(results) else 1)
