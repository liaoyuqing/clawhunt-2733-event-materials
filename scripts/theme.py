"""Shared visual system for the 2733 event materials.

All geometry is in millimetres; print PDFs are built with reportlab.
The deck reuses the same palette through the PPTX theme colour scheme.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from reportlab.lib.colors import Color, HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
FONT_CACHE = BUILD / "fonts"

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
# Resolution order:
#   1. assets/fonts/NotoSansSC-Regular.ttf / -Bold.ttf (optional, shipped by the user)
#   2. static instances sliced from the variable font (cached in build/fonts)
#   3. Source Han Sans CN, then Microsoft YaHei
FONT_FAMILY = "NotoSansSC"
FONT_BOLD = "NotoSansSC-Bold"

_CANDIDATES = [
    Path(os.environ["DSH_FONT_DIR"]) if os.environ.get("DSH_FONT_DIR") else None,
    ROOT / "assets" / "fonts",
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts/opentype/noto"),
    Path("/usr/share/fonts/truetype/noto"),
]

_VF_NAMES = ["NotoSansSC-VF.ttf", "NotoSansSC-VF.ttc"]
_BOLD_NAMES = ["NotoSansSC-Bold.ttf"]
_FALLBACK_NAMES = ["SourceHanSansCN-Normal.ttf", "msyh.ttc", "simhei.ttf"]

def _find(names):
    for base in _CANDIDATES:
        if not base:
            continue
        for name in names:
            p = base / name
            if p.exists():
                return p
    return None

def _instance_from_variable(wght: int, target: Path) -> bool:
    src = _find(_VF_NAMES)
    if not src:
        return False
    if target.exists() and target.stat().st_size > 100_000:
        return True
    try:
        from fontTools.ttLib import TTFont as FTFont
        from fontTools.varLib.instancer import instantiateVariableFont
    except Exception:
        return False
    try:
        font = FTFont(str(src))
        instantiateVariableFont(font, {"wght": wght}, inplace=True, updateFontNames=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        font.save(str(target))
        return True
    except Exception:
        return False

FONT_FILES: dict = {}


def font_file(bold: bool = False) -> Path:
    """Return the TTF path behind the registered face (used by the PNG renderer)."""
    register_fonts()
    return FONT_FILES["bold" if bold else "regular"]


def register_fonts() -> dict:
    """Register the CJK faces used by every reportlab document."""
    if FONT_FAMILY in pdfmetrics.getRegisteredFontNames() and FONT_BOLD in pdfmetrics.getRegisteredFontNames():
        return {"regular": FONT_FAMILY, "bold": FONT_BOLD}
    regular = _find(["NotoSansSC-Regular.ttf"])
    bold = _find(_BOLD_NAMES)
    if not regular:
        cand = FONT_CACHE / "NotoSansSC-Regular.ttf"
        if _instance_from_variable(400, cand):
            regular = cand
    if not bold:
        cand = FONT_CACHE / "NotoSansSC-Bold.ttf"
        if _instance_from_variable(700, cand):
            bold = cand
    if not regular:
        regular = _find(_FALLBACK_NAMES)
    if not bold:
        bold = _find(_BOLD_NAMES) or regular
    if not regular:
        raise SystemExit("No CJK font found. Install Noto Sans SC / Source Han Sans, "
                         "or put NotoSansSC-Regular.ttf and NotoSansSC-Bold.ttf under assets/fonts/.")
    pdfmetrics.registerFont(TTFont(FONT_FAMILY, str(regular)))
    if str(bold) == str(regular):
        pdfmetrics.registerFont(TTFont(FONT_BOLD, str(regular)))
    else:
        pdfmetrics.registerFont(TTFont(FONT_BOLD, str(bold)))
    pdfmetrics.registerFontFamily(FONT_FAMILY, normal=FONT_FAMILY, bold=FONT_BOLD)
    FONT_FILES["regular"] = Path(regular)
    FONT_FILES["bold"] = Path(bold)
    return {"regular": FONT_FAMILY, "bold": FONT_BOLD, "source": str(regular), "bold_source": str(bold)}

def text_width(text: str, size: float, bold: bool = False) -> float:
    register_fonts()
    return pdfmetrics.stringWidth(text, FONT_BOLD if bold else FONT_FAMILY, size)

def fit_size(text: str, max_width_pt: float, max_size: float, min_size: float,
             bold: bool = True, step: float = 0.5) -> float:
    """Largest size at which text still fits max_width_pt."""
    size = max_size
    while size > min_size:
        if text_width(text, size, bold) <= max_width_pt:
            return size
        size -= step
    return min_size

def name_length(name: str) -> int:
    """Characters counted by the 2-6 rule (interpunct separator excluded)."""
    return len(name.replace("·", "").replace("・", ""))

def stable_digest(text: str, length: int = 8) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:length]