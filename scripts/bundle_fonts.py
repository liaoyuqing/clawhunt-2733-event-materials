"""Rebuild the two bundled Noto Sans SC faces from an upstream variable font.

usage:
    python scripts/bundle_fonts.py --source /path/to/NotoSansSC-VF.ttf

Instances the variable font at 400 and 700, then subsets each instance to the GBK
repertoire (CJK ideographs + Latin + digits + punctuation) and writes
assets/fonts/NotoSansSC-Regular.ttf / NotoSansSC-Bold.ttf, which is what
scripts/theme.py registers first. Only needed when the upstream font changes;
the built faces are committed.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "assets" / "fonts"


def charset() -> set:
    """GBK repertoire plus the marks the layouts actually set."""
    chars = set()
    for lead in range(0x81, 0xFF):
        for trail in range(0x40, 0xFF):
            try:
                chars.add(bytes([lead, trail]).decode("gbk"))
            except UnicodeDecodeError:
                continue
    for cp in list(range(0x20, 0x7F)) + [0x00B7, 0x2014, 0x2018, 0x2019,
                                        0x201C, 0x201D, 0x2022, 0x2026, 0x2192]:
        chars.add(chr(cp))
    return chars


def build(source: Path, weight: int, target: Path, chars) -> Path:
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    face = TTFont(str(source))
    if "fvar" in face:
        instantiateVariableFont(face, {"wght": weight}, inplace=True, updateFontNames=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        full = Path(tmp) / target.name
        face.save(str(full))
        subset.main([str(full), "--output-file=" + str(target),
                     "--unicodes=" + ",".join("U+%04X" % ord(c) for c in sorted(chars)),
                     "--layout-features=*", "--name-IDs=*", "--drop-tables+=DSIG"])
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(description="rebuild the bundled font faces")
    ap.add_argument("--source", required=True, help="upstream NotoSansSC-VF.ttf")
    ap.add_argument("--out", default=str(OUT_DIR))
    args = ap.parse_args(argv)
    source = Path(args.source)
    if not source.is_file():
        raise SystemExit("source font not found: %s" % source)
    chars = charset()
    print("subset charset: %d code points" % len(chars))
    for weight, name in ((400, "NotoSansSC-Regular.ttf"),
                         (700, "NotoSansSC-Bold.ttf")):
        out = build(source, weight, Path(args.out) / name, chars)
        print("%s  %.1f MB" % (out.name, out.stat().st_size / 1048576.0))
    print("BUNDLE OK (2 faces)")
    return 0


if __name__ == "__main__":
    sys.exit(main())