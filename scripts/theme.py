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
# Deterministic resolution order, first hit wins and nothing raises:
#   1. $FONT_DIR                 explicit override (font share, container image)
#   2. <repo>/assets/fonts       the two OFL faces shipped with this repository
#   3. system font folders       Windows / Linux / macOS well known locations
#   4. reportlab built-in face   STSong-Light, needs no file on disk at all
# The bundle is searched before the system so a clean clone reproduces the same
# PDFs on a machine without any CJK font installed; the built-in face keeps every
# document buildable even when assets/fonts is deleted, at the cost of a warning
# and a generic typeface.
REGULAR_NAME = "NotoSansSC"
BOLD_NAME = "NotoSansSC-Bold"
FONT_BUILTIN = "STSong-Light"
BUNDLED = ROOT / "assets" / "fonts"
FONT_FAMILY = REGULAR_NAME
FONT_BOLD = BOLD_NAME
FONT_MODE = "unset"          # bundled | env | system | builtin
FONT_SOURCE = "bundled"      # bundled = opt-in file faces; builtin = CID face, no file
NAME_MIN = 2                 # the 2-6 rule counts code points, nothing is exempt
NAME_MAX = 6
FONT_FILES: dict = {}
FONT_INFO: dict = {}

_SYSTEM_DIRS = [
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
    Path("/usr/share/fonts/opentype/noto"),
    Path("/usr/share/fonts/truetype/noto"),
    Path.home() / ".fonts",
    Path.home() / ".local/share/fonts",
    Path("/System/Library/Fonts"),
    Path("/Library/Fonts"),
]
_REGULAR_NAMES = ["NotoSansSC-Regular.ttf"]
_BOLD_NAMES = ["NotoSansSC-Bold.ttf"]
_VF_NAMES = ["NotoSansSC-VF.ttf", "NotoSansSC-VF.ttc"]
_FALLBACK_NAMES = ["SourceHanSansCN-Normal.ttf", "simhei.ttf", "PingFang.ttc"]


def _search_dirs(dirs=None, use_repo: bool = True, use_system: bool = True):
    bases = []
    env = os.environ.get("FONT_DIR")
    if env:
        bases.append(Path(env))
    for extra in (dirs or []):
        bases.append(Path(extra))
    if use_repo:
        bases.append(BUNDLED)
    if use_system:
        bases.extend(_SYSTEM_DIRS)
    out = []
    for base in bases:
        if base not in out:
            out.append(base)
    return out


def _pick(names, bases):
    for base in bases:
        for name in names:
            path = base / name
            try:
                if path.is_file() and path.stat().st_size > 20_000:
                    return path
            except OSError:
                continue
    return None


def _mode_for(path: Path) -> str:
    if path is None:
        return "builtin"
    try:
        if BUNDLED in path.parents:
            return "bundled"
    except OSError:
        pass
    env = os.environ.get("FONT_DIR")
    if env:
        try:
            if Path(env) in path.parents:
                return "env"
        except OSError:
            pass
    return "system"


def _instance_variable(target: Path, wght: int, bases) -> bool:
    """Slice a static face out of a variable font dropped into a font folder."""
    src = _pick(_VF_NAMES, bases)
    if not src:
        return False
    try:
        if target.is_file() and target.stat().st_size > 100_000:
            return True
        from fontTools.ttLib import TTFont as _TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        face = _TTFont(str(src))
        instantiateVariableFont(face, {"wght": wght}, inplace=True, updateFontNames=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        face.save(str(target))
        return True
    except Exception:
        return False


def find_fonts(dirs=None, use_repo: bool = True, use_system: bool = True) -> dict:
    """Locate the regular and bold faces. Returns paths or None, never raises."""
    bases = _search_dirs(dirs, use_repo, use_system)
    regular = _pick(_REGULAR_NAMES, bases)
    bold = _pick(_BOLD_NAMES, bases)
    if regular is None and _instance_variable(FONT_CACHE / REGULAR_NAME, 400, bases):
        regular = FONT_CACHE / REGULAR_NAME
    if bold is None and _instance_variable(FONT_CACHE / BOLD_NAME, 700, bases):
        bold = FONT_CACHE / BOLD_NAME
    if regular is None:
        regular = _pick(_FALLBACK_NAMES, bases)
    if bold is None:
        bold = regular
    return {"regular": regular, "bold": bold, "mode": _mode_for(regular)}


def register_fonts(force: bool = False, dirs=None, use_repo: bool = True,
                   use_system: bool = True, source: str | None = None) -> dict:
    """Register the CJK faces used by every reportlab document.

    source="builtin" never opens a font file: reportlab's CID face STSong-Light
    is used instead, so a default build parses no third-party binary at all.
    source="bundled" (the historical behaviour) resolves the OFL faces from
    assets/fonts and falls back to the built-in face if they are unusable.
    """
    global FONT_FAMILY, FONT_BOLD, FONT_MODE, FONT_SOURCE
    src = source or FONT_SOURCE
    if not force and FONT_MODE != "unset" and (source is None or source == FONT_SOURCE):
        return FONT_INFO
    if src == "builtin":
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        pdfmetrics.registerFont(UnicodeCIDFont(FONT_BUILTIN))
        FONT_FAMILY = FONT_BOLD = FONT_BUILTIN
        FONT_MODE = FONT_SOURCE = "builtin"
        FONT_FILES.clear()
        FONT_INFO.update({"regular": FONT_FAMILY, "bold": FONT_BOLD, "mode": "builtin",
                          "source": "builtin", "regular_file": "", "bold_file": ""})
        return FONT_INFO
    found = find_fonts(dirs, use_repo, use_system)
    regular, bold, mode = found["regular"], found["bold"], found["mode"]
    if regular is not None:
        try:
            pdfmetrics.registerFont(TTFont(REGULAR_NAME, str(regular)))
            pdfmetrics.registerFont(TTFont(BOLD_NAME, str(bold)))
            pdfmetrics.registerFontFamily(REGULAR_NAME, normal=REGULAR_NAME,
                                          bold=BOLD_NAME)
            FONT_FAMILY, FONT_BOLD, FONT_MODE = REGULAR_NAME, BOLD_NAME, mode
            FONT_SOURCE = "bundled"
            FONT_FILES.update({"regular": Path(regular), "bold": Path(bold)})
            FONT_INFO.update({"regular": FONT_FAMILY, "bold": FONT_BOLD,
                              "mode": mode, "source": "bundled",
                              "regular_file": str(regular), "bold_file": str(bold)})
            return FONT_INFO
        except Exception as exc:
            print("[warn] font registration failed (%s), falling back to builtin" % exc)
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    pdfmetrics.registerFont(UnicodeCIDFont(FONT_BUILTIN))
    FONT_FAMILY = FONT_BOLD = FONT_BUILTIN
    FONT_MODE = FONT_SOURCE = "builtin"
    FONT_FILES.clear()
    FONT_INFO.update({"regular": FONT_FAMILY, "bold": FONT_BOLD, "mode": "builtin",
                      "source": "builtin", "regular_file": "", "bold_file": ""})
    print("[warn] bundled font missing, falling back to builtin " + FONT_BUILTIN)
    return FONT_INFO


def family(bold: bool = False) -> str:
    """Font name to hand to canvas.setFont in the current environment."""
    register_fonts()
    return FONT_BOLD if bold else FONT_FAMILY


def font_file(bold: bool = False) -> Path:
    """Return the TTF path behind the registered face (used by the PNG renderer)."""
    register_fonts()
    path = FONT_FILES.get("bold" if bold else "regular")
    if path is None:
        raise RuntimeError("no TrueType face on this machine: the build is running on the "
                           "builtin " + FONT_BUILTIN + " fallback, PNG rendering needs a "
                           "font file")
    return path

def text_width(text: str, size: float, bold: bool = False) -> float:
    return pdfmetrics.stringWidth(text, family(bold), size)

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
    """Length under the 2-6 rule: Unicode code points, no character is exempt."""
    return len(name)


def name_ok(name: str) -> bool:
    return NAME_MIN <= name_length(name) <= NAME_MAX

def stable_digest(text: str, length: int = 8) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:length]