"""Shared visual system for the 2733 event materials.

All geometry is in millimetres; print PDFs are built with reportlab.
The deck reuses the same palette through the PPTX theme colour scheme.

Font policy: every printed PDF and both deck PDFs are set in Noto Sans SC
(Google Fonts static Regular and Bold, version 2.004-H2, SIL Open Font License
1.1). The two unmodified official TrueType files live in fonts/ together with
the OFL text and a SHA-256 manifest. register_fonts() checks both digests
before reportlab registers them; reportlab then embeds subset TrueType faces
(/FontFile2 + /ToUnicode) in every PDF, so no system font is needed to view or
print the deliverables. The 16:9 PPTX deck points its theme major/minor fonts
at the same family and every run references the theme font scheme.
"""
from __future__ import annotations

import hashlib
import unicodedata
from pathlib import Path

from reportlab.lib.colors import Color, HexColor
from reportlab.pdfbase import pdfmetrics

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"

# ---------------------------------------------------------------- palette
BASE = {
    "primary": "#1F2A44",
    "secondary": "#E8DCC8",
    "accent": "#E4572E",
    "ink": "#1A1E28",
    "paper": "#FFFFFF",
    "sand": "#F5EFE4",
    "line": "#D8CDBA",
    "muted": "#6E7480",
    "positive": "#2F6F6B",
    "plum": "#7A1F2B",
}

# The alt deck theme only swaps the primary family; secondary and accent stay.
THEMES = {
    "default": dict(BASE),
    "alt": dict(BASE, primary="#7A1F2B", ink="#20141A", line="#D9C6C4"),
}

# Badge role identity: colour + label + shape (triple encoding, never colour alone).
ROLES = {
    "guest": {"cn": "嘉宾", "en": "GUEST", "color": "#E4572E", "shape": "diamond"},
    "member": {"cn": "会员", "en": "MEMBER", "color": "#1F2A44", "shape": "circle"},
    "staff": {"cn": "工作人员", "en": "STAFF", "color": "#2F6F6B", "shape": "triangle"},
    "media": {"cn": "媒体", "en": "PRESS", "color": "#7A1F2B", "shape": "square"},
}

BRAND_CN = "会员空间平台"
BRAND_EN = "MEMBER SPACE"
EVENT_CN = "2026 会员大会"
EVENT_EN = "ANNUAL MEMBER SUMMIT"
EVENT_DATE = "2026 年 12 月 18 日"
EVENT_VENUE = "会员空间平台 · 城市会客厅"

def hexcolor(value: str) -> Color:
    return HexColor(value)

def mix(a: str, b: str, t: float) -> Color:
    ca, cb = HexColor(a), HexColor(b)
    return Color(ca.red + (cb.red - ca.red) * t,
                 ca.green + (cb.green - ca.green) * t,
                 ca.blue + (cb.blue - ca.blue) * t)

# ---------------------------------------------------------------- fonts
# Noto Sans SC 2.004-H2, SIL OFL 1.1. The two static TrueType instances below
# are fixed official Google Fonts files (10,540,644 B and 10,530,408 B); their
# SHA-256 digests are checked before either is registered. Metrics come from
# the same registered faces that draw the glyphs, so fitting stays exact.
FONT_NAME = "Noto Sans SC"
FONT_VERSION = "2.004-H2"
FONT_LICENSE = "SIL OFL 1.1"
FONT_SOURCE = "Google Fonts / Noto Sans SC static Regular + Bold TrueType"
FONT_FAMILY = "Noto Sans SC"
FONT_BOLD = "Noto Sans SC Bold"
FONT_MODE = "embedded"
FONT_FILES_SPEC = {
    "regular": "fonts/NotoSansSC-Regular.ttf",
    "bold": "fonts/NotoSansSC-Bold.ttf",
}
FONT_SHA256 = {
    "fonts/NotoSansSC-Regular.ttf":
        "450625c8d46ab3df97b7904ded955ec2746d17ec76740cb1e91d1ba63a0f89af",
    "fonts/NotoSansSC-Bold.ttf":
        "0066a522a1ac007c1d72bc4fccb114f80ff7294641c78cead9715bd14d43b9ea",
}
FONT_FILES: dict = {}
FONT_INFO: dict = {}
NAME_MIN = 2                 # the 2-6 rule counts what a reader sees, 2-6 glyphs
NAME_MAX = 6

# zero-width and selector code points that never stand for a visible glyph
_INVISIBLE = {"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\ufe0e", "\ufe0f"}


def _sha256_file(path: Path) -> str:
    """SHA-256 of a bundled font file, read in 1 MiB blocks."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def register_fonts(force: bool = False, **_ignored) -> dict:
    """Verify SHA-256 of both bundled Noto Sans SC TTFs, then register them.

    Idempotent after the first successful call unless force=True. A missing
    file or a digest mismatch raises RuntimeError; no unverified font reaches
    reportlab. reportlab embeds subset TrueType fonts with ToUnicode maps.
    """
    if FONT_INFO and not force:
        return FONT_INFO
    from reportlab.pdfbase.ttfonts import TTFont
    digests = {}
    for face, rel in FONT_FILES_SPEC.items():
        path = ROOT / rel
        if not path.is_file():
            raise RuntimeError("missing bundled font file: " + rel)
        digest = _sha256_file(path)
        expected = FONT_SHA256[rel]
        if digest != expected:
            raise RuntimeError("SHA-256 mismatch for %s: %s != %s" % (
                rel, digest, expected))
        digests[face] = digest
    regular_path = ROOT / FONT_FILES_SPEC["regular"]
    bold_path = ROOT / FONT_FILES_SPEC["bold"]
    pdfmetrics.registerFont(TTFont(FONT_FAMILY, str(regular_path)))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, str(bold_path)))
    pdfmetrics.registerFontFamily(FONT_FAMILY, normal=FONT_FAMILY, bold=FONT_BOLD,
                                  italic=FONT_FAMILY, boldItalic=FONT_BOLD)
    FONT_FILES.clear()
    FONT_FILES.update({"regular": regular_path, "bold": bold_path})
    FONT_INFO.clear()
    FONT_INFO.update({
        "regular": FONT_FAMILY, "bold": FONT_BOLD, "mode": FONT_MODE,
        "source": FONT_SOURCE, "family": FONT_NAME, "version": FONT_VERSION,
        "license": FONT_LICENSE, "files": 2,
        "regular_file": FONT_FILES_SPEC["regular"],
        "bold_file": FONT_FILES_SPEC["bold"],
        "regular_sha256": digests["regular"], "bold_sha256": digests["bold"],
        "embedding": "TrueType subset (/FontFile2 + /ToUnicode)",
    })
    return FONT_INFO


def family(bold: bool = False) -> str:
    """Font name to hand to canvas.setFont in the current environment."""
    register_fonts()
    return FONT_BOLD if bold else FONT_FAMILY


def font_file(bold: bool = False) -> Path:
    """Path of the SHA-256-verified bundled font used for this weight."""
    register_fonts()
    return FONT_FILES["bold" if bold else "regular"]

def text_width(text: str, size: float, bold: bool = False) -> float:
    return pdfmetrics.stringWidth(text, family(bold), size)

def fit_size(text: str, max_width_pt: float, max_size: float, min_size: float,
             bold: bool = True, step: float = 1.0) -> float:
    """Largest size at which text still fits max_width_pt.

    Whole points by default: fractional sizes rasterise and print unevenly, so
    the whole chain steps in 1 pt and only accepts integer sizes.
    """
    size = max_size
    while size > min_size:
        if text_width(text, size, bold) <= max_width_pt:
            return size
        size -= step
    return min_size

def visible_len(text: str) -> int:
    """User-perceived character count (approximate grapheme clusters).

    Counts code points that paint a glyph and skips the ones that only modify the
    previous glyph: combining marks (Unicode combining class != 0), zero-width
    joiners/spaces and variation selectors 15/16 (plus the U+E0100..E01EF range).
    So "A\u0301" is 1, an emoji plus VS16 is 1, and "2-6 字" can be judged the
    way a reader counts characters rather than the way Python counts code points.
    Standard library only: unicodedata, no third-party dependency.
    """
    total = 0
    for ch in text:
        if unicodedata.combining(ch):
            continue
        if ch in _INVISIBLE:
            continue
        if 0xE0100 <= ord(ch) <= 0xE01EF:      # variation selectors supplement
            continue
        total += 1
    return total


def name_length(name: str) -> int:
    """Length under the 2-6 rule: visible characters, marks not counted."""
    return visible_len(name)


def name_ok(name: str) -> bool:
    return NAME_MIN <= name_length(name) <= NAME_MAX

def stable_digest(text: str, length: int = 8) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:length]
