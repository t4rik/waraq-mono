![Waraq Mono](documentation/img/waraq-mono.png)
# Waraq Mono

A monospace font for code and terminals with Arabic support. It combines the Latin of [Paper Mono](https://github.com/paper-design/paper-mono) with the Arabic of [Cascadia Mono](https://github.com/microsoft/cascadia-code).

Waraq Mono is built from the strictly monospaced Paper Mono Term sources, so terminals list it as a monospace family. It has eight weights, Thin to ExtraBold, and each Arabic weight is matched to a Cascadia weight (Regular uses Cascadia 350, Bold uses 600).

## Installation

Download the latest release from the [releases page](https://github.com/t4rik/waraq-mono/releases/latest), or take the files from `fonts/terminal/`, and install the `WaraqMono-*.ttf` fonts on your system.

On Linux, copy them to `~/.local/share/fonts/` and run `fc-cache -f`. Check with `fc-list "Waraq Mono" family style spacing`; `spacing=100` means monospace.

## Building

If you want to build fonts manually on your own computer:

* `make build-term` builds Paper Mono Term, then merges in Cascadia Arabic and writes `fonts/terminal/WaraqMono-*.ttf`.
* `make test-term` runs [fontspector](https://github.com/fonttools/fontspector) on those fonts.
* `make build` also builds the Latin-only Paper Mono families. These do not contain Arabic.

The Arabic comes from the variable font `sources/CascadiaMono[wght].ttf`. To use another copy, run `make build-term CASCADIA_ARABIC_FONT=/path/to/CascadiaMono.ttf`.

Terminals such as GNOME Terminal (VTE) ask the font for Arabic presentation forms (U+FE70–FEFC), which Cascadia does not map, so the merge adds them. To check that Arabic marks (tashkeel) are placed correctly on every form:

```
python3 scripts/verify_vte.py fonts/terminal/*.ttf
```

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
