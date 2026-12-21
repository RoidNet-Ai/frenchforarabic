#!/usr/bin/env python3
"""Build the store-screenshot font face from stock, public sources.

What this is, said plainly: a DETERMINISTIC SUPERSET of the platform's
fallback chain, not a copy of the app's own stack. The app declares no font
family and bundles no face, so on a phone its text is drawn by the platform
default (Roboto on Android) with the platform's own fallback for anything
Roboto lacks. This face reproduces what the platform would render - real
Roboto for Latin, Noto for Arabic and Devanagari - and it carries those
script faces in every app, including apps whose copy is only Latin. A
Turkish app's frame is unchanged by the extra coverage; the alternative is a
frame that cannot be shot at all, or one shot through a fallback nobody
controls. Neither is worth the fidelity.

It replaces a face that was merged by hand on one authoring machine and
lived at /home/sandbox. Nothing could rebuild it, so no frame could be
regenerated anywhere else. Every input here ships with the Flutter SDK or
the operating system, and the tool is pinned.

Inputs, all stock:
  $FLUTTER_ROOT/bin/cache/artifacts/material_fonts/Roboto-{Regular,Bold}.ttf
  <noto dir>/NotoNaskhArabic-{Regular,Bold}.ttf
  <noto dir>/NotoSansDevanagari-{Regular,Bold}.ttf

fontTools is pinned in tool/store_fonts_requirements.txt; an unpinned merge
can change under us. The script refuses to run on any other version, and
refuses to write a face that lost GSUB or GPOS, because such a face renders
Arabic and Devanagari unshaped - the defect you would notice last.
"""
import os
import sys

PINNED_FONTTOOLS = "4.65.0"

try:
    import fontTools
except ImportError:
    sys.exit(
        "fontTools is not installed. Run:\n"
        "  python3 -m pip install -r tool/store_fonts_requirements.txt"
    )

if fontTools.version != PINNED_FONTTOOLS:
    sys.exit(
        "fontTools %s is installed but %s is pinned. Run:\n"
        "  python3 -m pip install -r tool/store_fonts_requirements.txt"
        % (fontTools.version, PINNED_FONTTOOLS)
    )

from fontTools.merge import Merger
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem

SDK = os.environ.get("FLUTTER_ROOT") or os.path.join(
    os.environ.get("HOME", ""), "flutter"
)
MATERIAL = os.path.join(SDK, "bin", "cache", "artifacts", "material_fonts")
NOTO = os.environ.get("NOTO_FONT_DIR", "/usr/share/fonts/truetype/noto")
OUT = os.path.join("build", "store_fonts")


def merge_weight(weight):
    sources = [
        os.path.join(MATERIAL, "Roboto-%s.ttf" % weight),
        os.path.join(NOTO, "NotoNaskhArabic-%s.ttf" % weight),
        os.path.join(NOTO, "NotoSansDevanagari-%s.ttf" % weight),
    ]
    missing = [p for p in sources if not os.path.exists(p)]
    if missing:
        sys.exit("store fonts: missing source face(s): %s" % ", ".join(missing))

    base = TTFont(sources[0])
    upem = base["head"].unitsPerEm
    prepared = [sources[0]]
    for path in sources[1:]:
        face = TTFont(path)
        if face["head"].unitsPerEm != upem:
            scale_upem(face, upem)
        scaled = os.path.join(OUT, os.path.basename(path))
        face.save(scaled)
        prepared.append(scaled)

    merged = Merger().merge(prepared)
    for table in ("GSUB", "GPOS"):
        if table not in merged:
            sys.exit(
                "store fonts: merged %s lost %s, so Arabic and Devanagari "
                "would render unshaped. Refusing to write it." % (weight, table)
            )
    dest = os.path.join(OUT, "NotoMerged-%s.ttf" % weight)
    merged.save(dest)
    return dest


def main():
    os.makedirs(OUT, exist_ok=True)
    for weight in ("Regular", "Bold"):
        dest = merge_weight(weight)
        print("wrote %s (%d bytes)" % (dest, os.path.getsize(dest)))


if __name__ == "__main__":
    main()
