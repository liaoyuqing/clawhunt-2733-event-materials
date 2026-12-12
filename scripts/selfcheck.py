"""Self-check for the 2733 event materials.

Asserts geometry, page counts, batch coverage, role labelling, agenda row counts,
that the two deck themes really do recolour every layout, and that the font bundle
shipped with the repository is the one actually used (with a working fallback) and
matches the digest manifest byte for byte. The seat-card tent is checked against
the geometry spec in scripts/batch.py (two 200 x 100 mm faces, one fold, 3 mm
bleed on all four edges), not against hand-written numbers.
Prints "SELFCHECK OK (N checks)" and exits 0 only when every assertion passes.
"""
from __future__ import annotations

import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from theme import ROLES, fit_size, name_length, name_ok, text_width  # noqa: E402
import theme as theme_pkg  # noqa: E402

MM = 25.4 / 72.0
LOG = []
COUNT = [0]


def ok(label, detail=""):
    COUNT[0] += 1
    line = "[ok] %s%s" % (label, ("  " + detail) if detail else "")
    LOG.append(line)
    print(line)


def fail(label, detail=""):
    line = "[FAIL] %s%s" % (label, ("  " + detail) if detail else "")
    LOG.append(line)
    print(line)
    raise SystemExit(1)


def check(label, cond, detail=""):
    if cond:
        ok(label, detail)
    else:
        fail(label, detail)


def pdf_pages(path):
    if not path.exists():
        fail("missing file", str(path))
    doc = fitz.open(str(path))
    sizes = [(round(p.rect.width * MM, 1), round(p.rect.height * MM, 1)) for p in doc]
    text = "\n".join(p.get_text() for p in doc)
    doc.close()
    return sizes, text


def near(a, b, tol=0.6):
    return abs(a - b) <= tol


def flat(text):
    return re.sub(r"\s+", "", text)


def _safe_console() -> None:
    """Keep printing when a legacy console cannot encode a CJK or symbol glyph."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


def main():
    _safe_console()
    print("selfcheck start")
    data = ROOT / "data" / "attendees.csv"
    rows = list(csv.DictReader(data.read_text(encoding="utf-8-sig").splitlines()))
    check("attendees.csv has 30 rows", len(rows) == 30, "%d rows" % len(rows))

    lens = [name_length(r["name"]) for r in rows]
    check("every name is 2-6 characters", min(lens) >= 2 and max(lens) <= 6,
          "min=%d max=%d" % (min(lens), max(lens)))
    check("2-character name present", 2 in lens,
          next(r["name"] for r in rows if name_length(r["name"]) == 2))
    check("6-character name present", 6 in lens,
          next(r["name"] for r in rows if name_length(r["name"]) == 6))
    pure_six = next(r["name"] for r in rows
                    if name_length(r["name"]) == 6 and "·" not in r["name"])
    dotted_six = next(r["name"] for r in rows
                      if name_length(r["name"]) == 6 and "·" in r["name"])
    check("pure 6-hanzi name present (no separator)",
          len(pure_six) == 6 and name_length(pure_six) == 6, pure_six)
    check("name length counts code points, the interpunct included",
          len(dotted_six) == 6 and name_length(dotted_six) == 6, dotted_six)
    seven = "阿依古丽·艾山"
    check("a 7 code point name is rejected, never squeezed to 6",
          name_length(seven) == 7 and not name_ok(seven),
          "%s -> %d" % (seven, name_length(seven)))
    roles_present = {r["role"] for r in rows}
    check("four roles in the data", roles_present == {"guest", "member", "staff", "media"},
          ", ".join(sorted(roles_present)))

    limit = 200 - 28
    sizes = {r["name"]: fit_size(r["name"], limit * 72 / 25.4, 104, 34, bold=True, step=0.5)
             for r in rows}
    overflow = [n for n, s in sizes.items()
                if text_width(n, s, bold=True) > limit * 72 / 25.4 + 0.01]
    check("no seat-card name overflows 172 mm", not overflow,
          "%d names, sizes %.1f-%.1f pt" % (len(sizes), min(sizes.values()),
                                            max(sizes.values())))
    lim_pt = limit * 72 / 25.4
    check("pure 6-hanzi name fits inside 172 mm",
          text_width(pure_six, sizes[pure_six], bold=True) <= lim_pt + 0.01,
          "%s: %.1f pt, %.1f pt wide of %.1f" % (
              pure_six, sizes[pure_six], text_width(pure_six, sizes[pure_six], bold=True), lim_pt))
    check("interpunct name fits inside 172 mm",
          text_width(dotted_six, sizes[dotted_six], bold=True) <= lim_pt + 0.01,
          "%s: %.1f pt, %.1f pt wide of %.1f" % (
              dotted_six, sizes[dotted_six],
              text_width(dotted_six, sizes[dotted_six], bold=True), lim_pt))
    two = next(r["name"] for r in rows if name_length(r["name"]) == 2)
    six = next(r["name"] for r in rows if name_length(r["name"]) == 6)
    check("shorter name gets a larger size", sizes[two] > sizes[six],
          "%s %.1f pt vs %s %.1f pt" % (two, sizes[two], six, sizes[six]))

    # ---- reference artifacts in the bundled faces
    # The committed PDFs may have been produced by either font source; the builtin
    # CID face has no ToUnicode map, so text cannot be read back from those PDFs.
    # Rebuild a reference set here with the bundled faces and read text from it.
    ref_root = ROOT / "build" / "_selfcheck_ref"
    shutil.rmtree(ref_root, ignore_errors=True)
    ref_build = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_all.py"),
         "--data", str(data), "--out", str(ref_root), "--soffice", "none",
         "--no-render", "--font-source", "bundled"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    check("selfcheck rebuilds a bundled-face reference set", ref_build.returncode == 0,
          "exit %d" % ref_build.returncode)

    def ref(rel):
        return ref_root / rel

    # ---- seat cards
    seat = ROOT / "cards" / "venue" / "seat-cards-30-bleed.pdf"
    sizes_s, _ = pdf_pages(seat)
    _, text_s = pdf_pages(ref("cards/venue/seat-cards-30-bleed.pdf"))
    check("seat cards: 30 pages", len(sizes_s) == 30, "%d pages" % len(sizes_s))
    check("seat cards: 206 x 206 mm with bleed",
          all(near(w, 206) and near(h, 206) for w, h in sizes_s),
          "%s mm" % (sizes_s[0],))
    flat_s = flat(text_s)
    missing = [r["name"] for r in rows if flat(r["name"]) not in flat_s]
    check("every attendee name printed on its card", not missing,
          "%d names checked" % len(rows))
    seat_trim = ROOT / "cards" / "venue" / "seat-cards-30.pdf"
    sizes_st, _ = pdf_pages(seat_trim)
    check("seat cards (no bleed): 200 x 200 mm",
          all(near(w, 200) and near(h, 200) for w, h in sizes_st), "%s mm" % (sizes_st[0],))

    # tent geometry: ONE fold across the middle, so two faces and a 200 x 200 sheet
    import batch as batch_pkg
    face_w, face_h = batch_pkg.SEAT_FACE_MM
    flat_w, flat_h = batch_pkg.SEAT_FLAT_MM
    bleed_w, bleed_h = batch_pkg.SEAT_BLEED_PAGE_MM
    check("seat card is two 200 x 100 mm faces folded once (flat 200 x 200 mm)",
          batch_pkg.SEAT_PANELS == 2 and (face_w, face_h) == (200.0, 100.0)
          and (flat_w, flat_h) == (200.0, 200.0),
          "%d panels x %.0f x %.0f mm -> %.0f x %.0f mm" % (
              batch_pkg.SEAT_PANELS, face_w, face_h, flat_w, flat_h))
    check("seat card bleed adds 3 mm on all four edges (206 x 206 mm)",
          (bleed_w, bleed_h) == (flat_w + 2 * batch_pkg.SEAT_BLEED_MM,
                                 flat_h + 2 * batch_pkg.SEAT_BLEED_MM)
          and (bleed_w, bleed_h) == (206.0, 206.0),
          "%.0f x %.0f mm, not a three-panel 600 x 200 mm strip" % (bleed_w, bleed_h))
    doc = fitz.open(str(seat))
    mb_w, mb_h = doc[0].rect.width, doc[0].rect.height
    doc.close()
    want_pt = bleed_w / MM
    check("bleed MediaBox measures 206 x 206 mm in points",
          abs(mb_w - want_pt) < 0.05 and abs(mb_h - want_pt) < 0.05,
          "%.2f x %.2f pt (%.0f mm = %.2f pt)" % (mb_w, mb_h, bleed_w, want_pt))

    # ---- badges
    badge = ROOT / "cards" / "badges" / "badges-30-bleed.pdf"
    sizes_b, _ = pdf_pages(badge)
    _, text_b = pdf_pages(ref("cards/badges/badges-30-bleed.pdf"))
    check("badges: 30 pages", len(sizes_b) == 30, "%d pages" % len(sizes_b))
    check("badges: 96 x 126 mm with bleed",
          all(near(w, 96) and near(h, 126) for w, h in sizes_b), "%s mm" % (sizes_b[0],))
    flat_b = flat(text_b)
    labels = {key: meta["cn"] + meta["en"] for key, meta in ROLES.items()}
    for key, label in labels.items():
        check("badge label present: %s %s" % (ROLES[key]["cn"], ROLES[key]["en"]),
              flat(label) in flat_b)
    per_role = {k: sum(1 for r in rows if r["role"] == k) for k in ROLES}
    check("every role has at least one badge", all(v > 0 for v in per_role.values()),
          str(per_role))
    check("badge names all print", all(flat(r["name"]) in flat_b for r in rows))

    # ---- agenda
    for n, name in ((3, "3 items"), (10, "10 items")):
        for folder, size, label in (("a5", (148, 210), "A5 148 x 210 mm"),
                                    ("strip", (100, 210), "strip 100 x 210 mm")):
            path = ROOT / "cards" / "agenda" / ("agenda-%s-%d-items.pdf" % (folder, n))
            sz, _ = pdf_pages(path)
            _, txt = pdf_pages(ref("cards/agenda/agenda-%s-%d-items.pdf" % (folder, n)))
            check("agenda %s: %s" % (name, label), near(sz[0][0], size[0]) and
                  near(sz[0][1], size[1]), "%s mm" % (sz[0],))
            times = re.findall(r"\b\d{2}:\d{2}\b", txt)
            check("agenda %s (%s): %d time slots" % (name, folder, n),
                  len(times) == n, "%d found" % len(times))

    # the generator is parametric: one PDF per layout holding 3,4,...,10 items
    import agenda as agenda_pkg
    for folder, size, label in (("a5", (148, 210), "A5"), ("strip", (100, 210), "strip")):
        path = ROOT / "cards" / "agenda" / ("agenda-range-%s.pdf" % folder)
        doc = fitz.open(str(path))
        page_mm = [(round(p.rect.width * MM, 1), round(p.rect.height * MM, 1)) for p in doc]
        doc.close()
        ref_doc = fitz.open(str(ref("cards/agenda/agenda-range-%s.pdf" % folder)))
        counts = [len(re.findall(r"\b\d{2}:\d{2}\b", p.get_text())) for p in ref_doc]
        ref_doc.close()
        check("agenda range %s: one page per item count 3..10" % label,
              counts == list(agenda_pkg.COUNTS), "counts %s" % counts)
        check("agenda range %s: every page is %d x %d mm" % (label, size[0], size[1]),
              all(near(w, size[0]) and near(h, size[1]) for w, h in page_mm),
              "%s mm" % (page_mm[0],))

    # ---- signage
    sign = ROOT / "cards" / "signage" / "signage-a4.pdf"
    sz_sign, _ = pdf_pages(sign)
    _, txt_sign = pdf_pages(ref("cards/signage/signage-a4.pdf"))
    check("signage: 4 pages", len(sz_sign) == 4, "%d pages" % len(sz_sign))
    check("signage: A4 210 x 297 mm",
          all(near(w, 210) and near(h, 297) for w, h in sz_sign), "%s mm" % (sz_sign[0],))
    flat_sign = flat(txt_sign)
    for word in ("签到处", "茶歇区", "拍照区", "洗手间"):
        check("signage board present: %s" % word, word in flat_sign)

    # ---- deck
    decks = {}
    for theme in ("default", "alt"):
        pptx = ROOT / "deck" / ("member-space-platform-%s.pptx" % theme)
        decks[theme] = pptx
        check("deck file exists: %s" % pptx.name, pptx.exists())
        prs = Presentation(str(pptx))
        check("deck %s: 13.333 x 7.5 in" % theme,
              near(prs.slide_width / 914400, 13.333, 0.01) and
              near(prs.slide_height / 914400, 7.5, 0.01),
              "%.3f x %.1f in" % (prs.slide_width / 914400, prs.slide_height / 914400))
        layouts = []
        for slide in prs.slides:
            note = slide.notes_slide.notes_text_frame.text.strip()
            m = re.match(r"layout:\s*(\w+)", note)
            if m:
                layouts.append(m.group(1))
        expected = ["cover", "agenda", "section", "text", "image", "data", "guest",
                    "qa", "end"]
        check("deck %s: nine layouts present" % theme, layouts == expected,
              ", ".join(layouts))
        theme_part = prs.slide_masters[0].part.part_related_by(RT.THEME)
        blob = theme_part.blob.decode("utf-8")
        accent = re.search(r"<a:accent1>.*?val=\"([0-9A-F]{6})\"", blob, re.S)
        check("deck %s: accent1 written into the theme" % theme, accent is not None,
              accent.group(1) if accent else "missing")
        decks[theme + "_accent"] = accent.group(1) if accent else None
    check("the two decks use different primary colours",
          decks["default_accent"] != decks["alt_accent"],
          "%s vs %s" % (decks["default_accent"], decks["alt_accent"]))

    for theme in ("default", "alt"):
        pdf = ROOT / "deck" / ("member-space-platform-%s.pdf" % theme)
        sz, _ = pdf_pages(pdf)
        _, txt = pdf_pages(ref("deck/member-space-platform-%s.pdf" % theme))
        check("deck pdf %s: 9 slides at 16:9" % theme, len(sz) == 9 and
              near(sz[0][0] / MM, 960, 1) and near(sz[0][1] / MM, 540, 1),
              "%d pages, %.1f x %.1f pt" % (len(sz), sz[0][0] / MM, sz[0][1] / MM))
        prs = Presentation(str(decks[theme]))
        flat_pdf = flat(txt)
        missing = []
        paragraphs = 0
        for slide in prs.slides:
            for shape in slide.shapes:
                if not getattr(shape, "has_text_frame", False):
                    continue
                for para in shape.text_frame.paragraphs:
                    line = flat(para.text)
                    if len(line) >= 6:
                        paragraphs += 1
                        if line not in flat_pdf:
                            missing.append(para.text)
        check("deck pdf %s: every .pptx paragraph is set in the PDF" % theme,
              not missing, "%d paragraphs, %d missing%s" % (
                  paragraphs, len(missing),
                  (" (" + "; ".join(missing[:3]) + ")") if missing else ""))

    build_log = ROOT / "docs" / "checks" / "build.log"
    build_log_text = build_log.read_text(encoding="utf-8") if build_log.exists() else ""
    check("build log records which PDF backend ran",
          "pdf backend: reportlab" in build_log_text or
          "pdf backend: libreoffice" in build_log_text,
          next((l for l in build_log_text.splitlines() if l.startswith("pdf backend:")), "missing"))
    check("build log records the font source it actually used",
          "font: source=" in build_log_text and
          ("assets: verified" in build_log_text or "assets/fonts not read" in build_log_text),
          next((l for l in build_log_text.splitlines() if l.startswith("font:")), "missing"))

    # recolour proof in pixels: the cover panel colour must differ between themes
    shots = {}
    for theme in ("default", "alt"):
        shot = ROOT / "docs" / "evidence" / ("deck-%s-01.png" % theme)
        pix = fitz.Pixmap(str(shot))
        px = pix.pixel(int(pix.width * 0.88), int(pix.height * 0.3))
        shots[theme] = px[:3]
    check("cover panel pixel differs between themes", shots["default"] != shots["alt"],
          "default %s vs alt %s" % (shots["default"], shots["alt"]))

    # cross-format proof: the PPTX slides and the reportlab PDF pages must resolve
    # the same theme tokens page by page, so the recolour proof is not PDF-only
    sync = subprocess.run([sys.executable, str(ROOT / "scripts" / "crosscheck_deck.py")],
                          cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    sync_lines = (sync.stdout or "").strip().splitlines()
    sync_tail = sync_lines[-1] if sync_lines else "no output"
    check("deck PPTX and PDF resolve the same theme tokens on all 18 pages",
          sync.returncode == 0 and sync_tail.startswith("DECK SYNC OK"), sync_tail)
    sync_log = ROOT / "docs" / "checks" / "deck-sync.log"
    sync_text = sync_log.read_text(encoding="utf-8") if sync_log.exists() else ""
    check("deck-sync.log records both themes with zero colour problems",
          "accent1=1F2A44 problems=0" in sync_text and
          "accent1=7A1F2B problems=0" in sync_text,
          "%d B" % sync_log.stat().st_size if sync_log.exists() else "missing")

    # ---- fonts: the bundle ships with the repo, and a machine without it still builds
    font_dir = ROOT / "assets" / "fonts"
    faces = sorted(font_dir.glob("NotoSansSC-*.ttf"))
    check("two OFL font faces ship in assets/fonts", len(faces) == 2,
          ", ".join("%s %.1f MB" % (p.name, p.stat().st_size / 1048576.0) for p in faces))
    ofl = font_dir / "OFL.txt"
    ofl_text = ofl.read_text(encoding="utf-8") if ofl.exists() else ""
    check("font licence text ships with the faces",
          "SIL OPEN FONT LICENSE" in ofl_text and "Copyright" in ofl_text,
          "OFL.txt %d chars" % len(ofl_text))
    info = theme_pkg.register_fonts()
    check("resident face is the bundled one",
          info["mode"] == "bundled" and Path(info["regular_file"]).parent == font_dir
          and "NotoSansSC" in theme_pkg.family(True) and text_width("会员", 20, True) > 0,
          "%s / %s" % (info["mode"], Path(info["regular_file"]).name))

    # the bundle is a binary blob: pin it to a published digest + size manifest
    sums_text = (font_dir / "SHA256SUMS").read_text(encoding="utf-8")
    declared = {}
    declared_sizes = {}
    for line in sums_text.splitlines():
        line = line.strip()
        m = re.fullmatch(r"([0-9a-f]{64})\s+(\d+)\s+(\S+\.ttf)", line)
        if m:
            declared[m.group(3)] = m.group(1)
            declared_sizes[m.group(3)] = int(m.group(2))
    digests = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in faces}
    check("bundled faces match the SHA256SUMS digests",
          sorted(declared) == sorted(p.name for p in faces) and
          all(digests[name] == digest for name, digest in declared.items()),
          ", ".join("%s %s" % (n, d[:12]) for n, d in sorted(declared.items())))
    check("declared byte sizes match the files",
          sorted(declared_sizes) == sorted(p.name for p in faces) and
          all(p.stat().st_size == declared_sizes[p.name] for p in faces),
          ", ".join("%s %d B" % (p.name, p.stat().st_size) for p in faces))
    prov = font_dir / "PROVENANCE.md"
    prov_text = prov.read_text(encoding="utf-8") if prov.exists() else ""
    check("PROVENANCE.md names the upstream master and the rebuild step",
          "763146584cf0710223441356b4395e279021b0806c196614377a7a0174ae074a" in prov_text
          and "bundle_fonts.py" in prov_text and "pyftsubset" in prov_text,
          "PROVENANCE.md %d chars" % len(prov_text))

    # trust chain, level 1: the shipped manifest must pass its own verifier
    va = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_assets.py")],
                        cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    check("verify_assets.py passes on the shipped fonts",
          va.returncode == 0 and "ASSETS OK (2 files)" in (va.stdout or ""),
          ((va.stdout or va.stderr).strip().splitlines() or [""])[-1][:120])

    # trust chain, level 2: a tampered digest must stop the build (fail closed)
    tamper_root = Path(tempfile.mkdtemp(prefix="2733-assets-"))
    try:
        fonts_copy = tamper_root / "fonts"
        shutil.copytree(font_dir, fonts_copy)
        manifest = fonts_copy / "SHA256SUMS"
        rewritten = []
        flipped = False
        for line in manifest.read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if fields and not line.lstrip().startswith("#") and not flipped:
                fields[0] = "0" * 64
                line = "  ".join(fields)
                flipped = True
            rewritten.append(line)
        manifest.write_text("\n".join(rewritten) + "\n", encoding="utf-8")
        bad = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_all.py"),
             "--data", str(ROOT / "data" / "attendees.csv"),
             "--assets-dir", str(fonts_copy), "--out", str(tamper_root / "out"),
             "--font-source", "bundled", "--soffice", "none"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        check("tampered font digest makes the build fail closed",
              flipped and bad.returncode != 0 and "ASSETS FAILED" in (bad.stdout + bad.stderr),
              "exit %d" % bad.returncode)
    finally:
        shutil.rmtree(tamper_root, ignore_errors=True)

    empty_dir = ROOT / "build" / "_empty_font_dir"
    empty_dir.mkdir(parents=True, exist_ok=True)
    fallback_pdf = ROOT / "build" / "_fallback_check.pdf"
    # The two probes below are hard-coded literals: no user input is interpolated,
    # no shell is used (list form, no shell=True) and the only variable is an env var
    # holding an output path. They rehearse the no-font fallback in a fresh process.
    probe_env = dict(os.environ, FONT_DIR=str(empty_dir), PYTHONIOENCODING="utf-8",
                     FALLBACK_OUT=str(fallback_pdf))
    probe = ("import sys; sys.path.insert(0, 'scripts'); import theme; "
             "print(theme.register_fonts(force=True)['mode'])")
    out = subprocess.run([sys.executable, "-c", probe], cwd=str(ROOT), env=probe_env,
                         capture_output=True, text=True)
    check("empty FONT_DIR still resolves a face", out.returncode == 0,
          (out.stdout or out.stderr).strip().splitlines()[-1][:120] if (out.stdout or out.stderr).strip() else "")

    probe2 = ("import os, sys; sys.path.insert(0, 'scripts'); import theme; "
              "from reportlab.pdfgen.canvas import Canvas; "
              "info = theme.register_fonts(force=True, use_repo=False, use_system=False); "
              "c = Canvas(os.environ['FALLBACK_OUT'], pagesize=(260, 100)); "
              "c.setFont(theme.family(True), 20); c.drawString(12, 40, '会员空间平台'); c.save(); "
              "print(info['mode'], theme.text_width('会员', 20, True))")
    out2 = subprocess.run([sys.executable, "-c", probe2], cwd=str(ROOT), env=probe_env,
                          capture_output=True, text=True)
    check("no-font machine falls back to the builtin face without raising",
          out2.returncode == 0 and "builtin" in (out2.stdout or "")
          and "[warn]" in (out2.stdout or "") + (out2.stderr or ""),
          (out2.stdout or out2.stderr).replace("\n", " ")[:120])
    fb_sizes, fb_text = pdf_pages(fallback_pdf)
    check("builtin fallback still draws Chinese text", "会员空间平台" in flat(fb_text),
          "%s mm" % (fb_sizes[0],))

    # default path is builtin: register the CID face and prove no font file is read
    import builtins
    opened = []
    real_open = builtins.open

    def _spy(file, *a, **k):
        opened.append(str(file))
        return real_open(file, *a, **k)

    builtins.open = _spy
    try:
        b_info = theme_pkg.register_fonts(source="builtin", force=True)
    finally:
        builtins.open = real_open
    touched = [p for p in opened if "assets" in p.replace("\\", "/")]
    check("builtin font source parses no file from assets/fonts",
          b_info["mode"] == "builtin" and not touched,
          "mode=%s, %d files opened" % (b_info["mode"], len(opened)))

    # A CID face has no ToUnicode map, so the PDF text layer is not readable on
    # this path. Record the strings handed to drawString/drawCentredString and
    # assert the same coverage the bundled path proves by extracting text.
    import batch as batch_pkg
    ops_root = ROOT / "build" / "_selfcheck_builtin"
    ops_root.mkdir(parents=True, exist_ok=True)
    seat_sink, badge_sink = [], []
    seat_ops = ops_root / "seat-cards-30-bleed.pdf"
    badge_ops = ops_root / "badges-30-bleed.pdf"
    batch_pkg.build_seat_cards(data, seat_ops, bleed=True, text_sink=seat_sink)
    batch_pkg.build_badges(data, badge_ops, bleed=True, text_sink=badge_sink)
    flat_ops = flat("\n".join(seat_sink))
    ops_missing = [r["name"] for r in rows if flat(r["name"]) not in flat_ops]
    check("builtin: every attendee name reaches the canvas (ops sink)",
          not ops_missing,
          "%d/%d names, TEXT LAYER=ops (builtin CID, no ToUnicode)"
          % (len(rows) - len(ops_missing), len(rows)))
    sizes_ops, _ = pdf_pages(seat_ops)
    check("builtin: seat card is still 206 x 206 mm",
          len(sizes_ops) == 30 and all(near(w, 206) and near(h, 206) for w, h in sizes_ops),
          "%s mm" % (sizes_ops[0],))
    flat_bops = flat("\n".join(badge_sink))
    check("builtin: four role labels reach the canvas (ops sink)",
          all(flat(m["cn"] + m["en"]) in flat_bops for m in ROLES.values()),
          "TEXT LAYER=ops (builtin CID, no ToUnicode)")
    theme_pkg.register_fonts(force=True)   # restore the bundled faces

    bf_root = Path(tempfile.mkdtemp(prefix="2733-builtin-"))
    try:
        bf = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_all.py"),
             "--data", str(ROOT / "data" / "attendees.csv"),
             "--out", str(bf_root), "--soffice", "none", "--no-render",
             "--font-source", "builtin"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        bf_out = bf.stdout or ""
        check("default build completes with the zero-binary font source",
              bf.returncode == 0 and "FONT SOURCE=builtin" in bf_out
              and "assets/fonts not read" in bf_out,
              "exit %d" % bf.returncode)
        bf_pdf = bf_root / "deck" / "member-space-platform-default.pdf"
        doc = fitz.open(str(bf_pdf))
        faces = [f[3] for f in doc[0].get_fonts()]
        doc.close()
        check("builtin deck PDF embeds no third-party face",
              bf_pdf.exists() and not any("Noto" in f for f in faces)
              and any("STSong" in f for f in faces),
              ", ".join(faces))
    finally:
        shutil.rmtree(bf_root, ignore_errors=True)

    # offline proof of the AC2/AC3 numbers: standard library + reportlab only, so a
    # reviewer can reproduce the digest without LibreOffice, system fonts or network
    mp = subprocess.run([sys.executable, str(ROOT / "scripts" / "metrics_proof.py")],
                        cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    mp_tail = ((mp.stdout or "").strip().splitlines() or [""])[-1]
    check("offline metrics proof passes (no LibreOffice, no system font, no network)",
          mp.returncode == 0 and mp_tail.startswith(
              "METRICS PROOF OK (names=30, fits=30, themes=2, sha256="), mp_tail[-96:])
    mp2 = subprocess.run([sys.executable, str(ROOT / "scripts" / "metrics_proof.py")],
                         cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    mp2_tail = ((mp2.stdout or "").strip().splitlines() or [""])[-1]
    check("metrics proof is deterministic (identical sha256 on a second run)",
          mp2.returncode == 0 and mp_tail == mp2_tail, mp_tail[-24:])
    proof_log = ROOT / "docs" / "checks" / "metrics-proof.log"
    check("metrics-proof.log records the same digest it printed",
          proof_log.exists() and mp_tail in proof_log.read_text(encoding="utf-8"),
          "%d B" % proof_log.stat().st_size if proof_log.exists() else "missing")

    # PyMuPDF is optional and evidence only: with rendering switched off the build
    # must still emit every PDF and simply leave the PNG sheets out
    nr_root = Path(tempfile.mkdtemp(prefix="2733-norender-"))
    try:
        nr = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_all.py"),
             "--data", str(ROOT / "data" / "attendees.csv"),
             "--out", str(nr_root), "--soffice", "none", "--no-render"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        nr_png = list(nr_root.rglob("*.png"))
        nr_pdf = (nr_root / "deck" / "member-space-platform-default.pdf").exists()
        check("--no-render build keeps the PDFs and skips every PNG sheet",
              nr.returncode == 0 and "BUILD OK" in (nr.stdout or "")
              and not nr_png and nr_pdf,
              "exit %d, png=%d, deck pdf=%s" % (nr.returncode, len(nr_png), nr_pdf))
    finally:
        shutil.rmtree(nr_root, ignore_errors=True)

    log_path = ROOT / "docs" / "checks" / "selfcheck.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(LOG) + "\n\nSELFCHECK OK (%d checks)\n" % COUNT[0],
                        encoding="utf-8")
    print("")
    print("SELFCHECK OK (%d checks)" % COUNT[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
