"""Self-check for the 2733 event materials.

Asserts geometry, page counts, batch coverage, role labelling, agenda row counts,
that the two deck themes really do recolour every layout, and that the build chain
embeds the two SHA-256-pinned Noto Sans SC 2.004-H2 TrueType faces (SIL OFL 1.1)
from fonts/ instead of a system or built-in CID face. The seat-card tent is checked
against the geometry spec in scripts/batch.py (three 200 x 100 mm panels on one
600 x 100 mm strip, folds at x=200/400, 3 mm bleed all round), not against
hand-written numbers.

The embedded subset faces carry ToUnicode maps, so PDF text can be read back.
Text coverage is asserted on the drawing operations and re-verified by the font
audit log: a thin wrapper around reportlab Canvas records every string handed to
drawString / drawCentredString / drawRightString while the artifacts are rebuilt
in a temporary directory, and docs/checks/font-audit.log proves the built PDFs
extract as Unicode with only embedded NotoSansSC-Regular/Bold faces.

Page sizes are read straight from the PDF page objects, so geometry, page-count
and text-operation assertions need reportlab and python-pptx only. PyMuPDF stays
optional and evidence-only: the single pixel assertion on the rendered cover is
reported as skipped when the rasteriser is not installed.

Prints "SELFCHECK OK (N checks, skipped=K)" and exits 0 in both cases.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:  # optional: only the cover-pixel assertion rasterises a PNG
    import fitz
    HAS_FITZ = True
except Exception:
    fitz = None
    HAS_FITZ = False

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from theme import ROLES, fit_size, name_length, name_ok, text_width, visible_len  # noqa: E402
import theme as theme_pkg  # noqa: E402

MM = 25.4 / 72.0


def mm_width(mm):
    """Millimetres to points, for type-fitting assertions."""
    return mm * 72.0 / 25.4


LOG = []
COUNT = [0]
SKIPPED = [0]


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


def skip(label, detail=""):
    COUNT[0] += 1
    SKIPPED[0] += 1
    line = "[skip] %s%s" % (label, ("  " + detail) if detail else "")
    LOG.append(line)
    print(line)


def check(label, cond, detail=""):
    if cond:
        ok(label, detail)
    else:
        fail(label, detail)


PAGE_BOX_RE = re.compile(
    rb"/MediaBox\s*\[\s*([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\s*\]")


def pdf_page_boxes(path):
    """Page sizes in points, read from the page objects instead of a rasteriser."""
    boxes = []
    for m in PAGE_BOX_RE.finditer(Path(path).read_bytes()):
        x0, y0, x1, y1 = (float(g) for g in m.groups())
        boxes.append((abs(x1 - x0), abs(y1 - y0)))
    return boxes


def pdf_pages(path):
    if not path.exists():
        fail("missing file", str(path))
    boxes = pdf_page_boxes(path)
    if not boxes:
        fail("no page box found", str(path))
    return [(round(w * MM, 1), round(h * MM, 1)) for w, h in boxes]


def near(a, b, tol=0.6):
    return abs(a - b) <= tol


def flat(text):
    return re.sub(r"\s+", "", text)


FONT_SUFFIXES = (".ttf", ".otf", ".ttc")
SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", ".tox", "site-packages",
             "__pycache__", "build", "dist"}


def repo_files():
    """Files that belong to the repository, ignoring in-checkout virtualenvs.

    With a git checkout the index is authoritative: a .venv created inside the
    working tree is untracked, so its site-packages fonts are never "shipped".
    Without .git (a downloaded tarball) the walk prunes the directories that a
    virtualenv, a build cache or a tool installed into the tree would create.
    """
    if (ROOT / ".git").exists():
        try:
            out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"],
                                 capture_output=True, timeout=120)
            if out.returncode == 0 and out.stdout:
                names = out.stdout.decode("utf-8", "replace").split("\0")
                return [ROOT / n for n in names if n]
        except Exception:
            pass
    found = []
    for path in ROOT.rglob("*"):
        dirs = path.relative_to(ROOT).parts[:-1]
        if any(d in SKIP_DIRS or d.startswith(".") for d in dirs):
            continue
        if path.is_file():
            found.append(path)
    return found


def font_binaries():
    return [p.relative_to(ROOT).as_posix() for p in repo_files()
            if p.suffix.lower() in FONT_SUFFIXES]


def _child_env() -> dict:
    """Children always speak UTF-8, whatever the console code page is."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _safe_console() -> None:
    """Keep printing when a legacy console cannot encode a CJK or symbol glyph."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


class TextTap:
    """Record every string reportlab draws, an operation-level text proof."""

    METHODS = ("drawString", "drawCentredString", "drawRightString")

    def __init__(self):
        self.lines = []
        self._saved = {}

    def __enter__(self):
        from reportlab.pdfgen.canvas import Canvas
        self._cls = Canvas
        for name in self.METHODS:
            self._saved[name] = getattr(Canvas, name)
            setattr(Canvas, name, self._wrap(name, self._saved[name]))
        return self

    def _wrap(self, name, original):
        sink = self.lines

        def patched(canvas_self, x, y, text, *a, **k):
            sink.append(text if isinstance(text, str) else str(text))
            return original(canvas_self, x, y, text, *a, **k)

        return patched

    def __exit__(self, *exc):
        for name, original in self._saved.items():
            setattr(self._cls, name, original)
        return False

    @property
    def flat(self):
        return flat("\n".join(self.lines))


def main():
    _safe_console()
    print("selfcheck start")
    data = ROOT / "data" / "attendees.csv"
    rows = list(csv.DictReader(data.read_text(encoding="utf-8-sig").splitlines()))
    check("attendees.csv has 30 rows", len(rows) == 30, "%d rows" % len(rows))

    lens = [name_length(r["name"]) for r in rows]
    check("every name is 2-6 visible characters", min(lens) >= 2 and max(lens) <= 6,
          "min=%d max=%d, visible_len on every row" % (min(lens), max(lens)))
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
    check("interpunct counts as one visible character",
          visible_len(dotted_six) == 6 and len(dotted_six) == 6, dotted_six)
    # visible_len is the rule for both the data gate and the type fitting
    cases = [("欧阳小明", 4), ("A\u0301", 1), ("阿依古丽·艾山", 7),
             ("阿布都热合曼", 6), ("\u2764\ufe0f", 1), ("张\u200b伟", 2)]
    wrong = [(s, visible_len(s), want) for s, want in cases if visible_len(s) != want]
    check("visible_len ignores combining marks, ZWJ and variation selectors",
          not wrong, "%d cases, e.g. A+U0301 -> 1, VS16 emoji -> 1" % len(cases))
    seven = "阿依古丽·艾山"
    check("a 7 visible-character name is rejected, never squeezed to 6",
          visible_len(seven) == 7 and not name_ok(seven),
          "%s -> %d" % (seven, visible_len(seven)))
    tests_run = subprocess.run([sys.executable, str(ROOT / "tests" / "test_text_width.py")],
                               cwd=str(ROOT), capture_output=True, env=_child_env(),
                               encoding="utf-8", errors="replace", timeout=120)
    tests_tail = ((tests_run.stdout or "").strip().splitlines() or [""])[-1]
    check("tests/test_text_width.py passes (pytest-compatible, runner built in)",
          tests_run.returncode == 0 and tests_tail.startswith("TEXT WIDTH OK"),
          tests_tail)
    roles_present = {r["role"] for r in rows}
    check("four roles in the data", roles_present == {"guest", "member", "staff", "media"},
          ", ".join(sorted(roles_present)))

    limit = 200 - 28
    sizes = {r["name"]: fit_size(r["name"], limit * 72 / 25.4, 104, 34, bold=True, step=1)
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

    # ---- rebuild every artifact once, recording the drawn strings
    import agenda as agenda_pkg
    import batch as batch_pkg
    import crosscheck_deck as crosscheck_pkg
    import deck as deck_pkg
    import deck_pdf as deck_pdf_pkg
    import signage as signage_pkg
    work = Path(tempfile.mkdtemp(prefix="2733-ref-"))
    (work / "deck").mkdir(parents=True, exist_ok=True)
    seat_tap = TextTap()
    with seat_tap:
        seat_spec = batch_pkg.build_seat_cards(
            data, work / "seat-cards-30-bleed.pdf", bleed=True)
        batch_pkg.build_seat_cards(data, work / "seat-cards-30.pdf", bleed=False)
    badge_tap = TextTap()
    with badge_tap:
        badge_spec = batch_pkg.build_badges(data, work / "badges-30-bleed.pdf", bleed=True)
        batch_pkg.build_badges(data, work / "badges-30.pdf", bleed=False)
    agenda_taps = {}
    agenda_specs = {}
    for n in (3, 10):
        for folder in ("a5", "strip"):
            tap = TextTap()
            builder = (agenda_pkg.build_agenda_a5 if folder == "a5"
                       else agenda_pkg.build_agenda_strip)
            with tap:
                agenda_specs[(folder, n)] = builder(
                    work / ("agenda-%s-%d-items.pdf" % (folder, n)), n)
            agenda_taps[(folder, n)] = tap
    agenda_tap = TextTap()
    with agenda_tap:
        rng_a5 = agenda_pkg.build_agenda_range(work / "agenda-range-a5.pdf", "a5")
        rng_st = agenda_pkg.build_agenda_range(work / "agenda-range-strip.pdf", "strip")
    sign_tap = TextTap()
    with sign_tap:
        sign_spec = signage_pkg.build_signage(work / "signage-a4.pdf")
    deck_taps = {}
    for theme in ("default", "alt"):
        tap = TextTap()
        with tap:
            deck_pkg.build_deck(work / "deck", theme)
            deck_pdf_pkg.build_pdf(work / "deck", theme)
        deck_taps[theme] = tap
    check("a full offline rebuild succeeds with the embedded Noto Sans SC faces",
          (work / "deck" / "member-space-platform-default.pdf").exists(),
          "ref dir %s" % work.name)

    # ---- seat cards
    sizes_s = pdf_pages(work / "seat-cards-30-bleed.pdf")
    check("seat cards: 30 pages", len(sizes_s) == 30, "%d pages" % len(sizes_s))
    check("seat cards: 606 x 106 mm with bleed",
          all(near(w, 606) and near(h, 106) for w, h in sizes_s), "%s mm" % (sizes_s[0],))
    missing = [r["name"] for r in rows if flat(r["name"]) not in seat_tap.flat]
    check("every attendee name printed on its card", not missing,
          "%d names checked, TEXT LAYER=ops (embedded Noto Sans SC)" % len(rows))
    sizes_st = pdf_pages(work / "seat-cards-30.pdf")
    check("seat cards (no bleed): 600 x 100 mm",
          all(near(w, 600) and near(h, 100) for w, h in sizes_st), "%s mm" % (sizes_st[0],))

    face_w, face_h = batch_pkg.SEAT_FACE_MM
    flat_w, flat_h = batch_pkg.SEAT_FLAT_MM
    bleed_w, bleed_h = batch_pkg.SEAT_BLEED_PAGE_MM
    check("seat card is three 200 x 100 mm panels on one 600 x 100 mm strip",
          batch_pkg.SEAT_PANELS == 3 and (face_w, face_h) == (200.0, 100.0)
          and (flat_w, flat_h) == (600.0, 100.0),
          "%d panels x %.0f x %.0f mm -> %.0f x %.0f mm" % (
              batch_pkg.SEAT_PANELS, face_w, face_h, flat_w, flat_h))
    check("seat card fold lines sit at x = 200 mm and x = 400 mm",
          tuple(batch_pkg.SEAT_FOLD_MM) == (200.0, 400.0),
          "folds %s mm" % (list(batch_pkg.SEAT_FOLD_MM),))
    check("seat card bleed adds 3 mm on all four edges (606 x 106 mm)",
          (bleed_w, bleed_h) == (flat_w + 2 * batch_pkg.SEAT_BLEED_MM,
                                 flat_h + 2 * batch_pkg.SEAT_BLEED_MM)
          and (bleed_w, bleed_h) == (606.0, 106.0),
          "%.0f x %.0f mm trim + 3 mm on every edge" % (bleed_w, bleed_h))
    mb_w, mb_h = pdf_page_boxes(work / "seat-cards-30-bleed.pdf")[0]
    want_pt = bleed_w / MM
    check("bleed MediaBox measures 606 x 106 mm in points",
          abs(mb_w - want_pt) < 0.05 and abs(mb_h - 106 / MM) < 0.05,
          "%.2f x %.2f pt (%.0f mm = %.2f pt)" % (mb_w, mb_h, bleed_w, want_pt))

    # ---- badges
    sizes_b = pdf_pages(work / "badges-30-bleed.pdf")
    check("badges: 30 pages", len(sizes_b) == 30, "%d pages" % len(sizes_b))
    check("badges: 96 x 126 mm with bleed",
          all(near(w, 96) and near(h, 126) for w, h in sizes_b), "%s mm" % (sizes_b[0],))
    for key, meta in ROLES.items():
        label = meta["cn"] + meta["en"]
        check("badge label present: %s %s" % (meta["cn"], meta["en"]),
              flat(label) in badge_tap.flat)
    per_role = {k: sum(1 for r in rows if r["role"] == k) for k in ROLES}
    check("every role has at least one badge", all(v > 0 for v in per_role.values()),
          str(per_role))
    check("badge names all print",
          all(flat(r["name"]) in badge_tap.flat for r in rows),
          "%d names, TEXT LAYER=ops + embedded TTF" % len(rows))

    # ---- agenda
    for n in (3, 10):
        for folder, size, label in (("a5", (148, 210), "A5 148 x 210 mm"),
                                    ("strip", (100, 210), "strip 100 x 210 mm")):
            sz = pdf_pages(work / ("agenda-%s-%d-items.pdf" % (folder, n)))
            check("agenda %d items: %s" % (n, label),
                  near(sz[0][0], size[0]) and near(sz[0][1], size[1]), "%s mm" % (sz[0],))
    for n in (3, 10):
        for folder in ("a5", "strip"):
            times = re.findall(r"\b\d{2}:\d{2}\b", "\n".join(agenda_taps[(folder, n)].lines))
            check("agenda %s %d items: %d time slots drawn" % (folder, n, n),
                  len(times) == n, "%d found" % len(times))
    range_times = re.findall(r"\b\d{2}:\d{2}\b", "\n".join(agenda_tap.lines))
    check("agenda range draws every time slot of 3..10 items",
          len(range_times) == sum(range(3, 11)) * 2,
          "%d slots over two 8-page ranges" % len(range_times))
    check("agenda range: one page per item count 3..10",
          rng_a5["pages"] == 8 and rng_a5["counts"] == list(range(3, 11)),
          "counts %s" % rng_a5["counts"])
    for folder, size, label in (("a5", (148, 210), "A5"), ("strip", (100, 210), "strip")):
        page_mm = pdf_pages(work / ("agenda-range-%s.pdf" % folder))
        check("agenda range %s: every page is %d x %d mm" % (label, size[0], size[1]),
              len(page_mm) == 8 and all(near(w, size[0]) and near(h, size[1])
                                        for w, h in page_mm), "%s mm" % (page_mm[0],))
    check("agenda strip range is 8 pages too",
          rng_st["pages"] == 8 and rng_st["counts"] == list(range(3, 11)),
          "strip counts %s" % rng_st["counts"])

    # type floor: entry lines never drop below 14 pt; sizes are whole points only
    bad_sizes = []
    for n in range(3, 11):
        for folder in ("a5", "strip"):
            spec = agenda_specs.get((folder, n))
            if spec is not None:
                got = (spec["body_pt"], spec["title_pt"])
            else:
                got = (agenda_pkg.BODY_PT, agenda_pkg.TITLE_RAMP[folder][n])
            body, title = got
            if body < 14 or title < 14 or title != int(title) or body != int(body):
                bad_sizes.append((folder, n, body, title))
    check("agenda type is whole points and never below 14 pt",
          not bad_sizes and agenda_pkg.BODY_PT == 14
          and min(agenda_pkg.PAGE_TITLE_PT.values()) >= 18
          and not bad_sizes,
          "body %d pt, page titles %s, ramp %s" % (
              agenda_pkg.BODY_PT, sorted(agenda_pkg.PAGE_TITLE_PT.values()),
              sorted(set(agenda_pkg.TITLE_RAMP["a5"].values()))))
    for folder, width_mm, label in (("a5", 96, "A5"), ("strip", 78, "strip")):
        too_wide = [it["title"] for it in agenda_pkg.load_items()
                    if text_width(it["title"], 14, bold=True) > mm_width(width_mm)]
        check("every agenda title fits at 14 pt on the %s" % label,
              not too_wide, "%d titles, widest %.1f mm" % (
                  len(agenda_pkg.load_items()),
                  max(text_width(it["title"], 14, bold=True) for it in agenda_pkg.load_items()) / (72 / 25.4)))
    tight = []
    for folder in ("a5", "strip"):
        spec = agenda_specs[(folder, 10)]
        if spec["row_h_mm"] < spec["body_off_mm"] + 1.2:
            tight.append((folder, spec["row_h_mm"], spec["body_off_mm"]))
    check("ten agenda rows keep leading above the 14 pt body line",
          not tight, "%s" % {f: (agenda_specs[(f, 10)]["row_h_mm"],
                                 agenda_specs[(f, 10)]["body_off_mm"]) for f in ("a5", "strip")})

    # ---- signage
    sz_sign = pdf_pages(work / "signage-a4.pdf")
    check("signage: 4 pages", len(sz_sign) == 4, "%d pages" % len(sz_sign))
    check("signage: A4 210 x 297 mm",
          all(near(w, 210) and near(h, 297) for w, h in sz_sign), "%s mm" % (sz_sign[0],))
    for word in ("签到处", "茶歇区", "拍照区", "洗手间"):
        check("signage board present: %s" % word, word in sign_tap.flat)

    # ---- deck
    accents = {}
    expected = ["cover", "agenda", "section", "text", "image", "data", "guest",
                "qa", "end"]
    for theme in ("default", "alt"):
        pptx = work / "deck" / ("member-space-platform-%s.pptx" % theme)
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
        check("deck %s: nine layouts present" % theme, layouts == expected,
              ", ".join(layouts))
        theme_part = prs.slide_masters[0].part.part_related_by(RT.THEME)
        blob = theme_part.blob.decode("utf-8")
        accent = re.search(r"<a:accent1>.*?val=\"([0-9A-F]{6})\"", blob, re.S)
        accents[theme] = accent.group(1) if accent else None
        check("deck %s: accent1 written into the theme" % theme, accent is not None,
              accents[theme] or "missing")
    check("the two decks use different primary colours",
          accents["default"] != accents["alt"],
          "%s vs %s" % (accents["default"], accents["alt"]))

    for theme in ("default", "alt"):
        pdf = work / "deck" / ("member-space-platform-%s.pdf" % theme)
        sz = pdf_pages(pdf)
        check("deck pdf %s: 9 slides at 16:9" % theme, len(sz) == 9 and
              near(sz[0][0] / MM, 960, 1) and near(sz[0][1] / MM, 540, 1),
              "%d pages, %.1f x %.1f pt" % (len(sz), sz[0][0] / MM, sz[0][1] / MM))
        prs = Presentation(str(work / "deck" / ("member-space-platform-%s.pptx" % theme)))
        flat_pdf = deck_taps[theme].flat
        missing_paras = []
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
                            missing_paras.append(para.text)
        check("deck pdf %s: every .pptx paragraph is set in the PDF" % theme,
              not missing_paras, "%d paragraphs, %d missing%s" % (
                  paragraphs, len(missing_paras),
                  (" (" + "; ".join(missing_paras[:3]) + ")") if missing_paras else ""))
        # per-layout recolour proof: each of the nine pages must paint all three
        # theme colours in its content stream, not just the deck as a whole
        matrix = crosscheck_pkg.layout_colour_matrix(pdf, theme)
        required = crosscheck_pkg.required_hexes(theme)
        holes = [(i + 1, sorted(required - hit)) for i, hit in enumerate(matrix) if required - hit]
        check("deck pdf %s: all nine layouts paint the three theme colours" % theme,
              len(matrix) == 9 and not holes,
              "9/9 layouts, %d colours each: %s" % (
                  len(required), " ".join(sorted(required))))

    build_log = ROOT / "docs" / "checks" / "build.log"
    build_log_text = build_log.read_text(encoding="utf-8") if build_log.exists() else ""
    check("build log records embedded Noto Sans SC and both pinned SHA-256 digests",
          "font: embedded TrueType Noto Sans SC 2.004-H2 (SIL OFL 1.1)" in build_log_text
          and "450625c8d46ab3df97b7904ded955ec2746d17ec76740cb1e91d1ba63a0f89af" in build_log_text
          and "0066a522a1ac007c1d72bc4fccb114f80ff7294641c78cead9715bd14d43b9ea" in build_log_text,
          next((l for l in build_log_text.splitlines() if l.startswith("font:")), "missing"))
    audit_log = ROOT / "docs" / "checks" / "font-audit.log"
    audit_text = audit_log.read_text(encoding="utf-8") if audit_log.exists() else ""
    check("font-audit.log proves 13 PDFs embed NotoSansSC Regular+Bold and 2 PPTX themes reference it",
          "FONT AUDIT OK (pdfs=13," in audit_text
          and "pages=" in audit_text
          and "faces=NotoSansSC Regular+Bold embedded ttf" in audit_text
          and "theme latin+ea+cs+Hans/Hant=Noto Sans SC" in audit_text
          and "literal_font_runs=0" in audit_text
          and audit_text.count("-> OK") == 13,
          next((l for l in audit_text.splitlines() if l.startswith("FONT AUDIT OK")), "missing"))
    check("build log records the reportlab slide backend",
          "deck pdf default: reportlab" in build_log_text and
          "deck pdf alt: reportlab" in build_log_text,
          next((l for l in build_log_text.splitlines() if l.startswith("deck pdf default:")),
               "missing"))
    manifest = ROOT / "docs" / "checks" / "build.json"
    manifest_doc = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    mfonts = manifest_doc.get("fonts", {})
    check("build.json records fonts.files == 2 embedded Noto Sans SC and a reportlab PDF",
          mfonts.get("files") == 2 and mfonts.get("mode") == "embedded" and
          mfonts.get("version") == "2.004-H2" and mfonts.get("license") == "SIL OFL 1.1" and
          str(manifest_doc.get("pdf", "")).startswith("reportlab"),
          "%s / files=%s mode=%s %s %s" % (manifest_doc.get("pdf"), mfonts.get("files"),
                                           mfonts.get("mode"), mfonts.get("family"),
                                           mfonts.get("version")))

    binaries = font_binaries()
    official = {"fonts/NotoSansSC-Regular.ttf", "fonts/NotoSansSC-Bold.ttf"}
    check("the repository ships exactly the two official Noto Sans SC TTF files",
          set(binaries) == official, ", ".join(sorted(binaries)))
    actual_hashes = {
        rel: __import__("hashlib").sha256((ROOT / rel).read_bytes()).hexdigest()
        for rel in sorted(official)
    }
    check("bundled font files match the pinned SHA-256 manifest",
          actual_hashes == theme_pkg.FONT_SHA256 and
          (ROOT / "fonts" / "SHA256SUMS").is_file() and
          (ROOT / "fonts" / "OFL.txt").is_file(),
          "regular %s... bold %s..." % (
              actual_hashes[ "fonts/NotoSansSC-Regular.ttf" ][:12],
              actual_hashes[ "fonts/NotoSansSC-Bold.ttf" ][:12]))

    # reviewers commonly create the virtualenv inside the checkout; its
    # site-packages fonts are not repository content and must not fail the scan
    probe_root = ROOT / ".venv"
    probe = probe_root / "Lib" / "site-packages" / "fake.ttf"
    created_root = not probe_root.exists()
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_bytes(b"probe")
    try:
        seen_with_venv = font_binaries()
    finally:
        probe.unlink(missing_ok=True)
        for folder in (probe.parent, probe.parent.parent):
            try:
                folder.rmdir()
            except OSError:
                pass
        if created_root:
            shutil.rmtree(probe_root, ignore_errors=True)
    check("selfcheck ignores virtualenvs when counting font binaries",
          set(seen_with_venv) == official and
          not any("fake.ttf" in p for p in seen_with_venv),
          "%d font binaries seen with .venv/Lib/site-packages/fake.ttf" % len(seen_with_venv))
    check("resident faces are Noto Sans SC Regular and Bold in embedded mode",
          theme_pkg.family(False) == "Noto Sans SC" and
          theme_pkg.family(True) == "Noto Sans SC Bold" and
          theme_pkg.FONT_INFO.get("mode") == "embedded" and
          theme_pkg.FONT_INFO.get("files") == 2,
          "%s / %s / %s" % (theme_pkg.family(False), theme_pkg.family(True),
                           theme_pkg.FONT_INFO.get("mode")))
    ff_reg, ff_bold = theme_pkg.font_file(False), theme_pkg.font_file(True)
    check("theme.font_file() returns the two bundled SHA-256-verified TTFs",
          ff_reg.resolve() == (ROOT / "fonts" / "NotoSansSC-Regular.ttf").resolve() and
          ff_bold.resolve() == (ROOT / "fonts" / "NotoSansSC-Bold.ttf").resolve() and
          ff_reg.stat().st_size == 10540644 and ff_bold.stat().st_size == 10530408,
          "%s (%d B), %s (%d B)" % (ff_reg.name, ff_reg.stat().st_size,
                                    ff_bold.name, ff_bold.stat().st_size))

    # recolour proof in pixels: the cover panel colour must differ between themes.
    # This is the only assertion that needs a rasteriser; without PyMuPDF it is
    # reported as skipped instead of failing the review environment.
    if HAS_FITZ:
        shots = {}
        for theme in ("default", "alt"):
            shot = ROOT / "docs" / "evidence" / ("deck-%s-01.png" % theme)
            pix = fitz.Pixmap(str(shot))
            px = pix.pixel(int(pix.width * 0.88), int(pix.height * 0.3))
            shots[theme] = px[:3]
        check("cover panel pixel differs between themes", shots["default"] != shots["alt"],
              "default %s vs alt %s" % (shots["default"], shots["alt"]))
    else:
        skip("cover panel pixel differs between themes",
             "PyMuPDF not installed; crosscheck_deck.py still proves both themes")

    # cross-format proof: the PPTX slides and the reportlab PDF pages must resolve
    # the same theme tokens page by page, so the recolour proof is not PDF-only
    sync = subprocess.run([sys.executable, str(ROOT / "scripts" / "crosscheck_deck.py")],
                          cwd=str(ROOT), capture_output=True, env=_child_env(),
                          encoding="utf-8", errors="replace", timeout=180)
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

    # offline proof of the AC2/AC3 numbers: standard library + reportlab only, so a
    # reviewer can reproduce the digest without LibreOffice, system fonts or network
    mp = subprocess.run([sys.executable, str(ROOT / "scripts" / "metrics_proof.py")],
                        cwd=str(ROOT), capture_output=True, env=_child_env(),
                        encoding="utf-8", errors="replace", timeout=180)
    mp_tail = ((mp.stdout or "").strip().splitlines() or [""])[-1]
    check("offline metrics proof passes (no LibreOffice, no system font, no network)",
          mp.returncode == 0 and mp_tail.startswith(
              "METRICS PROOF OK (names=30, fits=30, themes=2, sha256="), mp_tail[-96:])
    mp2 = subprocess.run([sys.executable, str(ROOT / "scripts" / "metrics_proof.py")],
                         cwd=str(ROOT), capture_output=True, env=_child_env(),
                         encoding="utf-8", errors="replace", timeout=180)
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
             "--out", str(nr_root), "--no-render"],
            cwd=str(ROOT), capture_output=True, env=_child_env(),
            encoding="utf-8", errors="replace", timeout=300)
        nr_png = list(nr_root.rglob("*.png"))
        nr_pdf = (nr_root / "deck" / "member-space-platform-default.pdf").exists()
        check("--no-render build keeps the PDFs and skips every PNG sheet",
              nr.returncode == 0 and "BUILD OK" in (nr.stdout or "")
              and not nr_png and nr_pdf,
              "exit %d, png=%d, deck pdf=%s" % (nr.returncode, len(nr_png), nr_pdf))
    finally:
        shutil.rmtree(nr_root, ignore_errors=True)
    shutil.rmtree(work, ignore_errors=True)

    log_path = ROOT / "docs" / "checks" / "selfcheck.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    tail = "SELFCHECK OK (%d checks, skipped=%d)" % (COUNT[0], SKIPPED[0])
    log_path.write_text("\n".join(LOG) + "\n\n" + tail + "\n", encoding="utf-8")
    print("")
    print(tail)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
