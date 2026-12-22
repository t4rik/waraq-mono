# Waraq Mono

![Waraq Mono](documentation/img/waraq-mono.png)

A monospace font for code and terminals with Arabic support. It combines the Latin of [Paper Mono](https://github.com/paper-design/paper-mono) with the Arabic of [Cascadia Code](https://github.com/microsoft/cascadia-code).

Waraq Mono is built from the strictly monospaced Paper Mono Term source, so terminals list it as a monospace family. It has eight weights, Thin to ExtraBold, and each Arabic weight is matched to a Cascadia weight (Regular uses Cascadia 350, Bold uses 600). Thin, ExtraLight and Light share Cascadia's lightest Arabic outlines.

## Installation

Download the latest release from the [releases page](https://github.com/t4rik/waraq-mono/releases/latest), or take the files from `fonts/terminal/`, and install the `WaraqMono-*.ttf` fonts on your system.

- **Linux:** copy them to `~/.local/share/fonts/` and run `fc-cache -f`. Check with `fc-list "Waraq Mono" family style spacing`; `spacing=100` means monospace.
- **macOS:** open the files and choose Install Font in Font Book, or copy them to `~/Library/Fonts/`.
- **Windows:** select the files, right-click and choose Install (or Install for all users).

Waraq Mono is tested on Linux (GNOME Terminal). Its Arabic presentation forms (U+FE70–FEFC) exist for terminals that use them, such as VTE; other platforms and terminals have not been tested.

## Building

If you want to build fonts manually on your own computer:

* `make build` (or `make build-term`) builds `fonts/terminal/WaraqMono-*.ttf` from `sources/PaperMono.glyphspackage`.
* `make test-term` runs [fontspector](https://github.com/fonttools/fontspector) on those fonts.

The Arabic glyphs, anchors and joining features are already in the glyphs source. `scripts/add_arabic_source.py` imported them from the Cascadia Code sources and is kept for reference; it refuses to run on a source that already has Arabic.

Terminals such as GNOME Terminal (VTE) ask the font for Arabic presentation forms (U+FE70–FEFC), so the source maps them too. Two scripts check the built fonts (they need `uharfbuzz`, `freetype-py` and `numpy`):

```
python3 scripts/verify_vte.py fonts/terminal/*.ttf
python3 scripts/check_marks.py fonts/terminal/*.ttf
```

`verify_vte.py` compares VTE-style shaping with normal shaping. `check_marks.py` flags Arabic letter and mark pairs whose ink overlaps; ExtraBold has a few marginal ones (fathatan on gaf-type letters).

## Credits

Waraq Mono is an independent project, not endorsed by the authors below.

- [Paper Mono](https://github.com/paper-design/paper-mono), the Latin base, itself adapted from Geist Mono
- [Cascadia Code](https://github.com/microsoft/cascadia-code), the Arabic glyphs
  - Aaron Bell, font designer
  - Mohamad Dakak, Arabic designer

## License

This Font Software is licensed under the SIL Open Font License, Version 1.1. See [OFL.txt](OFL.txt).
This license is available with a FAQ at
https://scripts.sil.org/OFL

## Repository Layout

This font repository structure is inspired by [Unified Font Repository v0.3](https://github.com/unified-font-repository/Unified-Font-Repository), modified for the Google Fonts workflow.
