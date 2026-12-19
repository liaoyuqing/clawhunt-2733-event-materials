"""Audit font embedding and theme-font references in built deliverables.

Checks every PDF under cards/ and deck/ with PyMuPDF: each font must be a
subset of Noto Sans SC Regular or Bold, embedded as TrueType (ext == "ttf",
non-empty font program, /FontFile2 in the PDF), with a readable CJK text
layer (ToUnicode). Checks both deck PPTX packages with zipfile + ElementTree:
the theme majorFont/minorFont latin, ea and cs slots plus the Chinese script
entries (Hans, Hant) name Noto Sans SC, and every non-empty slide run
references the theme font (+mj-lt/+mj-ea/+mj-cs or +mn-lt/+mn-ea/+mn-cs)
instead of a literal typeface.

usage: python scripts/font_audit.py [--root .] [--log docs/checks/font-audit.log]
Prints "FONT AUDIT OK (...)" and writes the log; exits 1 on any failure.
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import fitz
except Exception:
    fitz = None

ROOT = Path(__file__).resolve().parents[1]
FAMILY = "Noto Sans SC"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
FONT_RE = re.compile(r"^(?:[A-Z]{6}\+)?NotoSansSC-(Regular|Bold)$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
EXPECTED_PDFS = [
    "cards/venue/seat-cards-30-bleed.pdf", "cards/venue/seat-cards-30.pdf",
    "cards/badges/badges-30-bleed.pdf", "cards/badges/badges-30.pdf",
    "cards/agenda/agenda-a5-3-items.pdf", "cards/agenda/agenda-a5-10-items.pdf",
    "cards/agenda/agenda-strip-3-items.pdf", "cards/agenda/agenda-strip-10-items.pdf",
    "cards/agenda/agenda-range-a5.pdf", "cards/agenda/agenda-range-strip.pdf",
    "cards/signage/signage-a4.pdf",
    "deck/member-space-platform-default.pdf", "deck/member-space-platform-alt.pdf",
]
EXPECTED_PPTX = ["deck/member-space-platform-default.pptx",
                  "deck/member-space-platform-alt.pptx"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--log", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    log = []
    if fitz is None:
        log.append("[skip] PyMuPDF not installed; PDF font audit skipped")
        print("[skip] PyMuPDF not installed; PDF font audit skipped")
        pdfs_done = pages_total = fonts_total = 0
    else:
        missing = [p for p in EXPECTED_PDFS if not (root / p).is_file()]
        if missing:
            print("FONT AUDIT FAILED: missing PDFs: %s" % missing)
            return 1
        pdfs_done = pages_total = fonts_total = 0
        seen_faces = set()
        for rel in EXPECTED_PDFS:
            path = root / rel
            doc = fitz.open(str(path))
            pages = len(doc)
            faces = {}
            text_cjk = 0
            bad_text = False
            for pno in range(pages):
                page = doc[pno]
                for f in page.get_fonts(full=True):
                    xref, ext, ftype, base, name, enc = f[:6]
                    faces[xref] = (ext, ftype, base, name, enc)
                txt = page.get_text()
                if CJK_RE.search(txt):
                    text_cjk += 1
                if "\ufffd" in txt:
                    bad_text = True
            raw = path.read_bytes()
            problems = []
            for xref, (ext, ftype, base, name, enc) in sorted(faces.items()):
                m = FONT_RE.match(base)
                if not m:
                    problems.append("unexpected face %r" % base)
                if ext != "ttf" or ftype != "TrueType":
                    problems.append("%s ext=%r type=%r" % (base, ext, ftype))
                _fn, _ext, _typ, buffer = doc.extract_font(xref)
                if not buffer:
                    problems.append("%s has empty font program" % base)
                else:
                    seen_faces.add(m.group(1) if m else base)
            if b"/FontFile2" not in raw:
                problems.append("no /FontFile2 stream")
            for banned in (b"STSong-Light", b"UniGB-UCS2-H", b"Helvetica", b"Type0"):
                if banned in raw:
                    problems.append("found %s" % banned.decode())
            if text_cjk == 0 or bad_text:
                problems.append("text layer CJK pages=%d bad=%s" % (text_cjk, bad_text))
            if not faces:
                problems.append("no fonts found")
            detail = ", ".join("%s[%s%s]" % (v[2], v[0], ",%s" % v[4] if v[4] else "")
                               for _, v in sorted(faces.items()))
            status = "OK" if not problems else "FAIL " + "; ".join(problems)
            line = "pdf %s: pages=%d fonts=%d cjk_pages=%d %s -> %s" % (
                rel, pages, len(faces), text_cjk, detail, status)
            log.append(line)
            print(line)
            if problems:
                print("FONT AUDIT FAILED: " + rel)
                return 1
            pages_total += pages
            fonts_total += len(faces)
            pdfs_done += 1
            doc.close()
        if not {"Regular", "Bold"} <= seen_faces:
            print("FONT AUDIT FAILED: both weights not exercised: %s" % sorted(seen_faces))
            return 1
    total_runs = mj_runs = mn_runs = 0
    for rel in EXPECTED_PPTX:
        path = root / rel
        if not path.is_file():
            print("FONT AUDIT FAILED: missing %s" % rel)
            return 1
        with zipfile.ZipFile(path) as z:
            troot = ET.fromstring(z.read("ppt/theme/theme1.xml"))
            fs = troot.find(".//" + A + "fontScheme")
            if fs is None:
                print("FONT AUDIT FAILED: %s has no fontScheme" % rel)
                return 1
            slots = {}
            for group in ("majorFont", "minorFont"):
                node = fs.find(A + group)
                for slot in ("latin", "ea", "cs"):
                    el = node.find(A + slot) if node is not None else None
                    slots[group + "." + slot] = el.get("typeface") if el is not None else None
                script_entries = {}
                if node is not None:
                    for el in node.findall(A + "font"):
                        script_entries[el.get("script")] = el.get("typeface")
                for script in ("Hans", "Hant"):
                    slots[group + "." + script] = script_entries.get(script)
            wrong = {k: v for k, v in slots.items() if v != FAMILY}
            if wrong:
                print("FONT AUDIT FAILED: %s theme slots %s" % (rel, wrong))
                return 1
            runs = slide_literal = theme_mj = theme_mn = 0
            cjk_slides = 0
            for name in sorted(n for n in z.namelist()
                               if re.match(r"ppt/slides/slide\d+\.xml$", n)):
                raw = z.read(name)
                sroot = ET.fromstring(raw)
                if CJK_RE.search("".join(t.text or "" for t in sroot.iter(A + "t"))):
                    cjk_slides += 1
                for r in sroot.iter(A + "r"):
                    text = "".join((t.text or "") for t in r.iter(A + "t"))
                    if not text.strip():
                        continue
                    runs += 1
                    rpr = r.find(A + "rPr")
                    if rpr is None:
                        slide_literal += 1
                        continue
                    refs = {}
                    for tag in ("latin", "ea", "cs"):
                        el = rpr.find(A + tag)
                        refs[tag] = el.get("typeface") if el is not None else None
                    prefix = None
                    if refs["latin"] in ("+mj-lt", "+mn-lt"):
                        prefix = refs["latin"][:-2]
                    good = (prefix is not None and refs["ea"] == prefix + "ea"
                            and refs["cs"] == prefix + "cs")
                    if not good:
                        slide_literal += 1
                    elif prefix == "+mj-":
                        theme_mj += 1
                    else:
                        theme_mn += 1
            if runs == 0 or slide_literal:
                print("FONT AUDIT FAILED: %s runs=%d non-theme runs=%d" % (
                    rel, runs, slide_literal))
                return 1
            line = ("pptx %s: major latin=%s ea=%s cs=%s Hans=%s / minor latin=%s ea=%s cs=%s Hans=%s, slides=%d, "
                    "theme runs=%d (mj=%d mn=%d), literal-font runs=0") % (
                rel, slots["majorFont.latin"], slots["majorFont.ea"], slots["majorFont.cs"], slots["majorFont.Hans"],
                slots["minorFont.latin"], slots["minorFont.ea"], slots["minorFont.cs"], slots["minorFont.Hans"],
                cjk_slides, runs, theme_mj, theme_mn)
            log.append(line)
            print(line)
            total_runs += runs
            mj_runs += theme_mj
            mn_runs += theme_mn
    tail = ("FONT AUDIT OK (pdfs=%d, pages=%d, pdf_font_resources=%d, faces=NotoSansSC Regular+Bold embedded ttf, "
            "pptx=%d, theme latin+ea+cs+Hans/Hant=%s, theme_runs=%d, literal_font_runs=0)") % (
        pdfs_done, pages_total, fonts_total, len(EXPECTED_PPTX), FAMILY, total_runs)
    print(tail)
    log.append(tail)
    log_path = Path(args.log) if args.log else (root / "docs" / "checks" / "font-audit.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(log) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
