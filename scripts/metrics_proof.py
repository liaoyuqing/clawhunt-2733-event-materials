"""Deterministic, offline proof of the layout numbers behind AC2 and AC3.

This script is deliberately small: it uses only the Python standard library plus
reportlab (already required to draw the PDFs) and the two font faces that ship in
assets/fonts. It never imports PyMuPDF, never starts LibreOffice, never reads a
system font and never touches the network. Given the same repository it prints
the same sha256 on any machine, so a reviewer can reproduce the font-fitting and
theme numbers without trusting any log in this repository.

It renders nothing. It measures: every attendee name is passed through the same
text_width / fit_size helpers that batch.py uses for the seat cards, and each
theme palette is hashed token by token together with its key colour values.

Prints "METRICS PROOF OK (names=30, fits=30, themes=2, sha256=<hex>)" and writes
docs/checks/metrics-proof.log. Exits 1 if a name would overflow, if the bundled
faces are not the ones used, or if two independent runs disagree.
"""
from __future__ import annotations

import csv
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import theme  # noqa: E402

FACE_MM = (200.0, 100.0)
INSET_MM = 14.0
LIMIT_PT = (FACE_MM[0] - 2 * INSET_MM) * 72.0 / 25.4
NAME_MAX_PT = 104.0
NAME_MIN_PT = 34.0
THEME_NAMES = ("default", "alt")
LOG_PATH = ROOT / "docs" / "checks" / "metrics-proof.log"


def measure() -> list:
    """Return the canonical proof lines for the current checkout."""
    # the proof must not depend on an ambient font override, otherwise the same
    # repository could print two different digests on two machines
    os.environ.pop("FONT_DIR", None)
    info = theme.register_fonts(force=True, use_repo=True, use_system=False)
    if info["mode"] != "bundled":
        print("METRICS PROOF FAILED: bundled faces not used (mode=%s)" % info["mode"])
        raise SystemExit(1)

    rows = list(csv.DictReader(
        (ROOT / "data" / "attendees.csv").read_text(encoding="utf-8-sig").splitlines()))
    lines = [
        "proof: python=%s reportlab=%s" % (sys.version.split()[0], _reportlab_version()),
        "faces: %s %d B / %s %d B" % (
            Path(info["regular_file"]).name, Path(info["regular_file"]).stat().st_size,
            Path(info["bold_file"]).name, Path(info["bold_file"]).stat().st_size),
        "seat face: %.1f x %.1f mm, name limit %.3f pt (%.1f mm)" % (
            FACE_MM[0], FACE_MM[1], LIMIT_PT, LIMIT_PT * 25.4 / 72.0),
    ]
    fits = 0
    for row in rows:
        name = row["name"]
        chars = theme.name_length(name)
        size = theme.fit_size(name, LIMIT_PT, NAME_MAX_PT, NAME_MIN_PT, bold=True)
        width = theme.text_width(name, size, bold=True)
        fits += 1 if width <= LIMIT_PT + 0.01 else 0
        lines.append("name=%s chars=%d size=%.1f width=%.1f fits=%s" % (
            name, chars, size, width, width <= LIMIT_PT + 0.01))

    for name in THEME_NAMES:
        palette = theme.THEMES[name]
        tokens = "\n".join("%s=%s" % (key, palette[key]) for key in sorted(palette))
        digest = hashlib.sha256(tokens.encode("utf-8")).hexdigest()[:16]
        lines.append("theme=%s primary=%s secondary=%s accent=%s tokens=%s" % (
            name, palette["primary"], palette["secondary"], palette["accent"], digest))

    lines.append("names=%d fits=%d themes=%d" % (len(rows), fits, len(THEME_NAMES)))
    return lines


def _reportlab_version() -> str:
    try:
        import reportlab
        return reportlab.Version
    except Exception:
        return "absent"


def _safe_console() -> None:
    """Keep printing when a legacy console cannot encode a CJK or symbol glyph."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


def main() -> int:
    _safe_console()
    first = measure()
    second = measure()  # a second independent pass: the digest must not move
    # line 0 names the interpreter and reportlab build; it is printed for
    # diagnosis but kept out of the digest so the same repository hashes the
    # same on any Python 3 / reportlab 4 combination
    body = "\n".join(first[1:])
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    again = hashlib.sha256("\n".join(second[1:]).encode("utf-8")).hexdigest()
    if digest != again:
        print("METRICS PROOF FAILED: two passes disagree (%s vs %s)" % (digest, again))
        return 1
    names = int(first[-1].split()[0].split("=")[1])
    fits = int(first[-1].split()[1].split("=")[1])
    if fits != names:
        print("METRICS PROOF FAILED: %d of %d names overflow" % (names - fits, names))
        return 1
    for line in first:
        print(line)
    tail = "METRICS PROOF OK (names=%d, fits=%d, themes=%d, sha256=%s)" % (
        names, fits, len(THEME_NAMES), digest)
    print(tail)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text("\n".join(first + [tail]) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
