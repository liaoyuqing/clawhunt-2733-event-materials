"""Shared visual system for the 2733 event materials.

All geometry is in millimetres; print PDFs are built with reportlab.
The deck reuses the same palette through the PPTX theme colour scheme.

Build-time font policy: no third-party font binary is shipped or parsed. Every
document uses reportlab's built-in CID face (STSong-Light), which needs no file
on disk, so the build chain never opens a font parser on actor-supplied data.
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
# One face, no files: reportlab ships the CID font STSong-Light. There is no
# code path here that opens a .ttf/.otf/.ttc, so a malformed font binary cannot
# reach a parser at build time. Metrics come from the same registered face that
# draws the glyphs, so fitting stays exact.
FONT_BUILTIN = "STSong-Light"
FONT_FAMILY = FONT_BUILTIN
FONT_BOLD = FONT_BUILTIN
FONT_MODE = "builtin"
FONT_SOURCE = "builtin"
FONT_FILES: dict = {}
FONT_INFO: dict = {}
NAME_MIN = 2                 # the 2-6 rule counts what a reader sees, 2-6 glyphs
NAME_MAX = 6

# zero-width and selector code points that never stand for a visible glyph
_INVISIBLE = {"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\ufe0e", "\ufe0f"}


def register_fonts(force: bool = False, **_ignored) -> dict:
    """Register the built-in CJK face. Idempotent; never reads a font file."""
    global FONT_FAMILY, FONT_BOLD, FONT_MODE, FONT_SOURCE
    if FONT_INFO and not force:
        return FONT_INFO
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    pdfmetrics.registerFont(UnicodeCIDFont(FONT_BUILTIN))
    FONT_FAMILY = FONT_BOLD = FONT_BUILTIN
    FONT_MODE = FONT_SOURCE = "builtin"
    FONT_FILES.clear()
    FONT_INFO.clear()
    FONT_INFO.update({"regular": FONT_FAMILY, "bold": FONT_BOLD, "mode": "builtin",
                      "source": "builtin", "regular_file": "", "bold_file": ""})
    return FONT_INFO


def family(bold: bool = False) -> str:
    """Font name to hand to canvas.setFont in the current environment."""
    register_fonts()
    return FONT_BOLD if bold else FONT_FAMILY


def font_file(bold: bool = False) -> Path:
    """There is no font file by design; the PNG renderer must not need one."""
    raise RuntimeError("no font file is used: documents are set in the built-in CID "
                       "face " + FONT_BUILTIN)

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
