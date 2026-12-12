"""Cross-format colour sync: PPTX theme/slide colours vs reportlab PDF.

The deck PDF is drawn directly with reportlab so the build needs no office
suite. This check keeps the two representations honest: every slide may only
paint colours that resolve from the PPTX theme scheme, and each PDF page must
carry exactly the palette tokens its PPTX slide references.
"""
from __future__ import annotations

import base64
import re
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from theme import THEMES  # noqa: E402

SCHEME_RE = re.compile(rb'<a:(dk1|lt1|dk2|lt2|accent[1-6]|hlink|folHlink)>\s*<a:srgbClr val="([0-9A-Fa-f]{6})"')
SLIDE_SCHEME_RE = re.compile(r'schemeClr val="(\w+)"')
SLIDE_HEX_RE = re.compile(r'srgbClr val="([0-9A-Fa-f]{6})"')
PDF_RGB_RE = re.compile(rb"([0-9.]+) ([0-9.]+) ([0-9.]+) (?:rg|RG)")
PALETTE_KEYS = ("primary", "secondary", "accent", "ink", "sand", "line", "paper", "muted", "positive")
REQUIRED_PER_LAYOUT = ("primary", "secondary", "accent")   # each layout must show all three


def theme_scheme(pptx_path):
    """Read the clrScheme of a deck, tag -> hex, as actually written."""
    with zipfile.ZipFile(pptx_path) as z:
        blob = z.read("ppt/theme/theme1.xml")
    scheme = {}
    for tag, value in SCHEME_RE.findall(blob):
        scheme[tag.decode()] = value.decode().upper()
    # DrawingML aliases: tx1/bg1/tx2/bg2 resolve to the dk/lt slots.
    for alias, target in (("tx1", "dk1"), ("bg1", "lt1"), ("tx2", "dk2"), ("bg2", "lt2")):
        if target in scheme:
            scheme[alias] = scheme[target]
    if len(scheme) < 10:
        raise SystemExit(f"{pptx_path}: incomplete theme scheme ({len(scheme)} tags)")
    return scheme


def slide_tokens(pptx_path, scheme):
    """Palette hexes referenced by each slide, resolved through the theme."""
    pages = []
    with zipfile.ZipFile(pptx_path) as z:
        names = [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        names.sort(key=lambda n: int(re.search(r"(\d+)", n).group(1)))
        for name in names:
            xml = z.read(name).decode("utf-8")
            hexes = {v.upper() for v in SLIDE_HEX_RE.findall(xml)}
            for tag in SLIDE_SCHEME_RE.findall(xml):
                if tag in scheme:
                    hexes.add(scheme[tag])
            pages.append(hexes)
    return pages


def pdf_tokens(pdf_path):
    """Per-page palette hexes parsed straight out of the content streams."""
    data = Path(pdf_path).read_bytes()
    pages = []
    for raw in re.findall(rb"stream\r?\n(.*?)endstream", data, re.S):
        try:
            text = zlib.decompress(raw)
        except zlib.error:
            # reportlab wraps page streams as ascii85(zlib(...)) by default.
            body = raw.strip().split(b"~>")[0]
            try:
                text = zlib.decompress(base64.a85decode(body))
            except Exception:
                continue
        if b"BT" not in text or b" Tf" not in text:
            continue
        hexes = set()
        for r, g, b in PDF_RGB_RE.findall(text):
            try:
                rgb = [round(float(v) * 255) for v in (r, g, b)]
            except ValueError:
                continue
            hexes.add("%02X%02X%02X" % tuple(rgb))
        pages.append(hexes)
    return pages


def palette(theme_name):
    p = THEMES[theme_name]
    return {p[k].lstrip("#").upper() for k in PALETTE_KEYS}


def required_hexes(theme_name):
    """The three theme colours every layout must paint on the PDF page."""
    p = THEMES[theme_name]
    return {p[k].lstrip("#").upper() for k in REQUIRED_PER_LAYOUT}


def layout_colour_matrix(pdf_path, theme_name):
    """Per layout: which of the three required theme colours its page paints."""
    need = required_hexes(theme_name)
    return [need & page for page in pdf_tokens(pdf_path)]


def check(theme_name, pptx_path, pdf_path, expected_layouts=9):
    pal = palette(theme_name)
    need = required_hexes(theme_name)
    scheme = theme_scheme(pptx_path)
    s_pages = slide_tokens(pptx_path, scheme)
    d_pages = pdf_tokens(pdf_path)
    problems = []
    if len(s_pages) != expected_layouts:
        problems.append(f"{theme_name}: pptx has {len(s_pages)} slides")
    if len(d_pages) != expected_layouts:
        problems.append(f"{theme_name}: pdf has {len(d_pages)} text pages")
    for i, (s_hex, d_hex) in enumerate(zip(s_pages, d_pages), 1):
        s_tok = s_hex & pal
        d_tok = d_hex & pal
        if s_tok != d_tok:
            problems.append(f"{theme_name} page {i}: only_pptx={sorted(s_tok - d_tok)} "
                            f"only_pdf={sorted(d_tok - s_tok)}")
        if len(s_tok) < 2:
            problems.append(f"{theme_name} page {i}: only {len(s_tok)} theme tokens")
        missing = need - d_hex
        if missing:
            problems.append(f"{theme_name} page {i}: missing theme colours {sorted(missing)}")
    return problems, s_pages, d_pages, scheme


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="deck colour cross-check")
    ap.add_argument("--deck-dir", default=str(ROOT / "deck"))
    ap.add_argument("--log", default=str(ROOT / "docs" / "checks" / "deck-sync.log"))
    args = ap.parse_args(argv)
    deck = Path(args.deck_dir)
    lines = []
    problems = []
    n_pptx = n_pdf = 0
    for name in ("default", "alt"):
        pptx = deck / f"member-space-platform-{name}.pptx"
        pdf = deck / f"member-space-platform-{name}.pdf"
        if not pptx.exists() or not pdf.exists():
            problems.append(f"{name}: missing deck")
            lines.append(f"{name}: missing {pptx.name} or {pdf.name}")
            continue
        probs, s_pages, d_pages, scheme = check(name, pptx, pdf)
        problems.extend(probs)
        n_pptx += len(s_pages)
        n_pdf += len(d_pages)
        lines.append(f"{name}: slides={len(s_pages)} pdf_pages={len(d_pages)} "
                     f"accent1={scheme.get('accent1')} problems={len(probs)}")
        lines.extend("  " + p for p in probs)
    log = Path(args.log)
    log.parent.mkdir(parents=True, exist_ok=True)
    if problems:
        log.write_text("\n".join(lines + ["DECK SYNC FAILED"]) + "\n", encoding="utf-8")
        print("\n".join(lines))
        print("DECK SYNC FAILED")
        return 1
    summary = ("DECK SYNC OK (layouts=%d, colors_pptx=%d, colors_pdf=%d, themes=2)"
               % (n_pptx // 2, n_pptx, n_pdf))
    log.write_text("\n".join(lines + [summary]) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
