#!/usr/bin/env python3
"""Merge Cascadia Mono Arabic into all eight Paper Mono Term weights.

The Cascadia source must be the variable TTF, normally
``CascadiaMono[wght].ttf``. Each Paper Mono weight is paired with a
slightly heavier Cascadia Arabic instance to compensate for Cascadia's
lighter-looking Arabic glyphs.
"""

import argparse
import io
import tempfile
import unicodedata
from pathlib import Path

import uharfbuzz as hb
from fontTools import subset
from fontTools.merge import Merger
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont

FAMILY = "Waraq Mono"
VERSION = "1.0.0"
BASE_FAMILY = "PaperMonoTerm"
SOURCE_CELL = 1200
ARABIC = [
    (0x0600, 0x06FF),
    (0x0750, 0x077F),
    (0x0870, 0x08FF),
    (0xFB50, 0xFDFF),
    (0xFE70, 0xFEFF),
]

# Paper Mono weight: (style name, Cascadia Mono variable-font wght instance).
WEIGHTS = {
    100: ("Thin", 200),
    200: ("ExtraLight", 200),
    300: ("Light", 200),
    400: ("Regular", 350),
    500: ("Medium", 400),
    600: ("SemiBold", 500),
    700: ("Bold", 600),
    800: ("ExtraBold", 700),
}


def add_presentation_forms(font):
    """Map Arabic presentation forms to shaped glyphs for VTE compatibility."""
    data = io.BytesIO()
    font.save(data)
    shaper = hb.Font(hb.Face(data.getvalue()))
    order = font.getGlyphOrder()
    context = {
        "<isolated>": ("", ""),
        "<initial>": ("", "\u200d"),
        "<medial>": ("\u200d", "\u200d"),
        "<final>": ("\u200d", ""),
    }
    forms = {}

    for cp in range(0xFE70, 0xFEFD):
        parts = unicodedata.decomposition(chr(cp)).split()
        if len(parts) != 2:  # Skip ligatures; VTE does not request them.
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


def make_arabic_instance(cascadia_path, weight):
    """Instantiate the Cascadia variable font at one requested wght value."""
    arabic = TTFont(cascadia_path)
    if "fvar" not in arabic:
        raise ValueError(f"{cascadia_path} is not a variable font")
    axes = {axis.axisTag: axis for axis in arabic["fvar"].axes}
    if "wght" not in axes:
        raise ValueError(f"{cascadia_path} has no 'wght' variation axis")

    axis = axes["wght"]
    if not axis.minValue <= weight <= axis.maxValue:
        raise ValueError(
            f"Cascadia wght={weight} is outside the supported range "
            f"{axis.minValue:g}–{axis.maxValue:g}"
        )

    instantiateVariableFont(arabic, {"wght": weight}, inplace=True)
    return arabic


def name_records(style, copyright_text):
    """Name table entries; only Regular and Bold may share nameID 1 and 2."""
    full = f"{FAMILY} {style}"
    if style in ("Regular", "Bold"):
        family = {1: FAMILY, 2: style}
    else:
        family = {1: full, 2: "Regular", 16: FAMILY, 17: style}
    return {
        **family,
        0: copyright_text,
        3: full,
        4: full,
        5: f"Version {VERSION}",
        6: f"{FAMILY.replace(' ', '')}-{style}",
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org",
    }


def merge_one(base_path, cascadia_path, out_path):
    base = TTFont(base_path)
    paper_weight = base["OS/2"].usWeightClass
    try:
        style, cascadia_weight = WEIGHTS[paper_weight]
    except KeyError as exc:
        raise ValueError(
            f"{base_path}: unsupported Paper Mono weight {paper_weight}; "
            f"expected one of {', '.join(map(str, WEIGHTS))}"
        ) from exc

    arabic = make_arabic_instance(cascadia_path, cascadia_weight)
    wanted = {
        cp for start, end in ARABIC for cp in range(start, end + 1)
    } - set(base.getBestCmap())
    options = subset.Options(
        layout_features="*", layout_scripts=["arab"], hinting=False
    )
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=wanted)
    subsetter.subset(arabic)

    # Scale Cascadia's 1200-unit cell to Paper Mono's space advance.
    upem = base["head"].unitsPerEm
    cell = base["hmtx"]["space"][0]
    scale_upem(arabic, round(arabic["head"].unitsPerEm * cell / SOURCE_CELL))
    arabic["head"].unitsPerEm = upem
    for glyph_name, (width, lsb) in arabic["hmtx"].metrics.items():
        if width:  # Keep combining marks zero-width.
            arabic["hmtx"][glyph_name] = (round(width / cell) * cell, lsb)

    with tempfile.NamedTemporaryFile(suffix=".ttf") as tmp:
        arabic.save(tmp.name)
        font = Merger().merge([str(base_path), tmp.name])

    add_presentation_forms(font)
    names = name_records(
        style,
        base["name"].getDebugName(0)
        + " Arabic glyphs: Copyright (c) 2019 - Present, Microsoft Corporation.",
    )
    font["name"].names = [
        name for name in font["name"].names
        if name.nameID not in (*names, 7, 16, 17, 21, 22, 25)
    ]
    for name_id, value in names.items():
        font["name"].setName(value, name_id, 3, 1, 0x409)

    font["head"].fontRevision = 1.0
    font["post"].isFixedPitch = 1
    font["OS/2"].panose.bProportion = 9  # Monospaced.
    font["OS/2"].xAvgCharWidth = cell
    font.save(out_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=Path("fonts/terminal"),
        help="directory containing PaperMonoTerm-<Weight>.ttf",
    )
    parser.add_argument(
        "--cascadia-font",
        type=Path,
        required=True,
        help="CascadiaMono[wght].ttf variable font",
    )
    args = parser.parse_args()

    if not args.cascadia_font.is_file():
        parser.error(f"Cascadia variable font not found: {args.cascadia_font}")
    if not args.base_dir.is_dir():
        parser.error(f"Paper Mono Term build directory not found: {args.base_dir}")

    jobs = []
    for style, cascadia_weight in WEIGHTS.values():
        base_path = args.base_dir / f"{BASE_FAMILY}-{style}.ttf"
        if not base_path.is_file():
            parser.error(f"Missing Paper Mono Term weight: {base_path}")
        jobs.append((base_path, args.base_dir / f"WaraqMono-{style}.ttf", cascadia_weight))

    # Build all outputs before replacing the unmerged Paper Mono Term files.
    with tempfile.TemporaryDirectory(dir=args.base_dir) as temp_dir:
        temp_dir = Path(temp_dir)
        completed = []
        for base_path, out_path, cascadia_weight in jobs:
            temp_output = temp_dir / out_path.name
            print(
                f"Merging {base_path.name} with Cascadia wght={cascadia_weight} "
                f"-> {out_path.name}"
            )
            merge_one(base_path, args.cascadia_font, temp_output)
            completed.append((base_path, temp_output, out_path))

        for _base_path, temp_output, out_path in completed:
            temp_output.replace(out_path)
        for base_path, _temp_output, _out_path in completed:
            base_path.unlink()


if __name__ == "__main__":
    main()
