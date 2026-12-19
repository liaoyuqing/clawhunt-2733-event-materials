"""Build every deliverable from the CSV data source in one run.

usage:
    python scripts/build_all.py --data data/attendees.csv --theme default
    python scripts/build_all.py --data data/attendees.csv --theme alt

Both themes are always rendered so the recolour proof is reproducible from a
single command; --theme selects the deck PDF copied to deck/ as the working one.

The build chain is python-pptx + reportlab only. Every PDF embeds subset TrueType
faces of Noto Sans SC 2.004-H2 (SIL OFL 1.1) from the two SHA-256-verified
official files in fonts/. No system font is used and no external program is
started. The slide PDF is drawn by scripts/deck_pdf.py from the same layout
constants the .pptx is built from.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from agenda import build_agenda_a5, build_agenda_range, build_agenda_strip, load_items  # noqa: E402
from batch import build_badges, build_seat_cards, load_attendees  # noqa: E402
import deck_pdf  # noqa: E402
from deck import LAYOUTS, build_deck  # noqa: E402
from signage import CARDS as SIGNAGE_CARDS, build_signage  # noqa: E402
from theme import (FONT_LICENSE, FONT_NAME, FONT_VERSION, NAME_MAX, NAME_MIN,  # noqa: E402
                   register_fonts)


def log(lines, msg):
    print(msg)
    lines.append(msg)


PAGE_BOX_RE = re.compile(rb"/MediaBox\s*\[")


def _pdf_pages(path):
    """Page count read from the page objects, so no optional reader is needed."""
    try:
        return len(PAGE_BOX_RE.findall(Path(path).read_bytes()))
    except OSError:
        return -1


def _safe_console() -> None:
    """Keep printing when a legacy console cannot encode a CJK or symbol glyph."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


def main(argv=None):
    _safe_console()
    ap = argparse.ArgumentParser(description="build all event materials")
    ap.add_argument("--data", default=str(ROOT / "data" / "attendees.csv"))
    ap.add_argument("--theme", default="default", choices=["default", "alt"])
    ap.add_argument("--out", default=str(ROOT))
    ap.add_argument("--no-render", action="store_true",
                    help="skip the PNG evidence sheets (PyMuPDF is an optional, "
                         "evidence-only dependency; SKIP_RENDER=1 does the same)")
    args = ap.parse_args(argv)

    out = Path(args.out)
    lines = []
    started = datetime.now().isoformat(timespec="seconds")
    log(lines, "build_all start " + started)
    log(lines, "data: " + args.data)
    log(lines, "theme: " + args.theme)
    fonts = register_fonts(force=True)
    log(lines, "font: embedded TrueType %s %s (%s) regular=%s bold=%s sha256=%s,%s" % (
        fonts["family"], fonts["version"], fonts["license"], fonts["regular"],
        fonts["bold"], fonts["regular_sha256"], fonts["bold_sha256"]))

    attendees = load_attendees(args.data)
    log(lines, "attendees: %d rows, roles: %s, name rule: %d-%d visible characters" % (
        len(attendees),
        {r: sum(1 for a in attendees if a.role == r)
         for r in ("guest", "member", "staff", "media")}, NAME_MIN, NAME_MAX))

    venue = out / "cards" / "venue"
    badges_dir = out / "cards" / "badges"
    agenda_dir = out / "cards" / "agenda"
    sign_dir = out / "cards" / "signage"
    deck_dir = out / "deck"
    ev = out / "docs" / "evidence"
    for d in (venue, badges_dir, agenda_dir, sign_dir, deck_dir, ev, out / "docs" / "checks"):
        d.mkdir(parents=True, exist_ok=True)

    # 1. seat cards, 30 attendees, tent fold, trim + bleed
    fit_log = []
    seat = build_seat_cards(args.data, venue / "seat-cards-30-bleed.pdf", bleed=True,
                            fit_log=fit_log)
    log(lines, "seat cards: %(pages)d pages, trim %(trim_mm)s mm, bleed %(bleed_mm)s mm" % seat)
    seat_trim = build_seat_cards(args.data, venue / "seat-cards-30.pdf", bleed=False)
    log(lines, "seat cards (no bleed): %(pages)d pages" % seat_trim)
    for row in fit_log:
        lines.append("  fit: %s (%d chars) -> %.1f pt, width %.1f / limit %.1f, fits=%s" % (
            row["name"], row["chars"], row["size_pt"], row["width_pt"],
            row["limit_pt"], row["fits"]))

    # 2. badges, 30 attendees, four roles
    badge = build_badges(args.data, badges_dir / "badges-30-bleed.pdf", bleed=True)
    log(lines, "badges: %(pages)d pages, trim %(trim_mm)s mm" % badge)
    badge_trim = build_badges(args.data, badges_dir / "badges-30.pdf", bleed=False)
    log(lines, "badges (no bleed): %(pages)d pages" % badge_trim)

    # 3. agenda: A5 + 100 x 210 strip, 3 items and 10 items
    items = load_items()
    log(lines, "agenda source items: %d" % len(items))
    for n in (3, 10):
        a5 = build_agenda_a5(agenda_dir / ("agenda-a5-%d-items.pdf" % n), n)
        st = build_agenda_strip(agenda_dir / ("agenda-strip-%d-items.pdf" % n), n)
        log(lines, "agenda %2d items: A5 %s mm title %d pt / strip %s mm title %d pt, body %d pt" % (
            n, a5["page_mm"], a5["title_pt"], st["page_mm"], st["title_pt"], a5["body_pt"]))
    rng_a5 = build_agenda_range(agenda_dir / "agenda-range-a5.pdf", "a5")
    rng_st = build_agenda_range(agenda_dir / "agenda-range-strip.pdf", "strip")
    log(lines, "agenda range: %s..%s, %d pages, A5 %s mm / strip %s mm" % (
        rng_a5["counts"][0], rng_a5["counts"][-1], rng_a5["pages"],
        rng_a5["page_mm"], rng_st["page_mm"]))

    # 4. signage, four A4 boards
    sign = build_signage(sign_dir / "signage-a4.pdf")
    log(lines, "signage: %(pages)d pages %(page_mm)s mm" % sign)

    # 5. deck, both themes, PDF export by reportlab
    decks = {}
    for theme in ("default", "alt"):
        info = build_deck(deck_dir, theme)
        decks[theme] = info
        log(lines, "deck %s: %d slides, %s" % (theme, info["slides"], Path(info["path"]).name))
    pdfs = {}
    for theme in ("default", "alt"):
        drawn = deck_pdf.build_pdf(deck_dir, theme)
        pdf = Path(drawn["path"])
        pdfs[theme] = pdf
        log(lines, "deck pdf %s: reportlab %d pages, %s pt, %s in" % (
            theme, drawn["slides"], drawn["size_pt"], drawn["size_in"]))
        log(lines, "deck pdf %s: %d pages on disk" % (theme, _pdf_pages(pdf)))

    # 5b. cross-format colour sync: every slide's resolved theme tokens must be
    # exactly the palette tokens its PDF page paints. Pure stdlib + zipfile, so
    # it runs even when rendering is skipped and needs no office viewer.
    import crosscheck_deck
    sync_rc = crosscheck_deck.main(["--deck-dir", str(deck_dir),
                                    "--log", str(out / "docs" / "checks" / "deck-sync.log")])
    log(lines, "deck colour sync: " + ("ok" if sync_rc == 0 else "FAILED"))
    if sync_rc != 0:
        print("DECK SYNC FAILED")
        return 1

    # 6. evidence renders
    # PNGs are proof artifacts, never inputs: PyMuPDF is imported here and only
    # here, and the whole block can be skipped with --no-render / SKIP_RENDER=1.
    # Without PyMuPDF the build still succeeds and simply records the skip.
    rendering = not (bool(args.no_render) or os.environ.get("SKIP_RENDER") == "1")
    if not rendering:
        log(lines, "[skip] evidence render disabled (--no-render / SKIP_RENDER=1)")
    else:
        try:
            import render as _render
        except ImportError:
            _render = None
        if _render is None or not _render.available():
            log(lines, "[skip] PyMuPDF not installed; render checks skipped")
            rendering = False
        else:
            log(lines, "evidence render: PyMuPDF available")
            render_page = _render.render_page
            contact_sheet = _render.contact_sheet
    if not rendering:
        def render_page(*args, **kwargs):
            return None

        def contact_sheet(*args, **kwargs):
            return None

    def ev_log(msg):
        log(lines, ("evidence: " if rendering else "[skip] evidence not rendered: ") + msg)

    by_role = {}
    for a in attendees:
        by_role.setdefault(a.role, a)
    role_names = {"guest": "嘉宾 GUEST", "member": "会员 MEMBER",
                  "staff": "工作人员 STAFF", "media": "媒体 PRESS"}
    shots = []
    for role in ("guest", "member", "staff", "media"):
        idx = attendees.index(by_role[role])
        p = ev / ("badge-%s.png" % role)
        render_page(badges_dir / "badges-30-bleed.pdf", idx, p, dpi=160)
        shots.append(str(p))
    contact_sheet(shots, ev / "ac1-badge-four-roles.png", cols=4,
                         caption="AC1 胸牌四类：颜色条 + 文字标签（图形符号辅助）")
    ev_log("ac1-badge-four-roles.png")

    from theme import name_length as _nchars
    short = next(i for i, a in enumerate(attendees) if _nchars(a.name) == 2)
    long_ = next(i for i, a in enumerate(attendees)
                 if _nchars(a.name) == 6 and "·" not in a.name)
    dotted = next(i for i, a in enumerate(attendees)
                  if _nchars(a.name) == 6 and "·" in a.name)
    p1 = ev / "seat-2chars.png"
    p2 = ev / "seat-6chars.png"
    p3 = ev / "seat-6chars-dotted.png"
    render_page(venue / "seat-cards-30-bleed.pdf", short, p1, dpi=150)
    render_page(venue / "seat-cards-30-bleed.pdf", long_, p2, dpi=150)
    render_page(venue / "seat-cards-30-bleed.pdf", dotted, p3, dpi=150)
    contact_sheet([str(p1), str(p2), str(p3)], ev / "ac2-seat-name-fit.png", cols=3,
                         caption=["2 字姓名：%s" % attendees[short].name,
                                  "6 汉字姓名：%s" % attendees[long_].name,
                                  "6 汉字+间隔号：%s" % attendees[dotted].name],
                         caption_size=30)
    imp = ev / "seat-tent-imposition.png"
    render_page(venue / "seat-cards-30-bleed.pdf", short, imp, dpi=120)
    ev_log("ac2-seat-name-fit.png, seat-tent-imposition.png")

    a5_3 = ev / "agenda-a5-3.png"
    a5_10 = ev / "agenda-a5-10.png"
    st_3 = ev / "agenda-strip-3.png"
    st_10 = ev / "agenda-strip-10.png"
    render_page(agenda_dir / "agenda-a5-3-items.pdf", 0, a5_3, dpi=150)
    render_page(agenda_dir / "agenda-a5-10-items.pdf", 0, a5_10, dpi=150)
    render_page(agenda_dir / "agenda-strip-3-items.pdf", 0, st_3, dpi=150)
    render_page(agenda_dir / "agenda-strip-10-items.pdf", 0, st_10, dpi=150)
    contact_sheet([str(a5_3), str(a5_10)], ev / "ac4-agenda-a5-3-and-10.png",
                         cols=2, caption="AC4 议程单 A5：3 项与 10 项")
    contact_sheet([str(st_3), str(st_10)], ev / "ac4-agenda-strip-3-and-10.png",
                         cols=2, caption="AC4 议程单 100x210 长条：3 项与 10 项")
    range_shots = []
    for i, n in enumerate(rng_a5["counts"]):
        p = ev / ("agenda-a5-%d-items.png" % n)
        render_page(agenda_dir / "agenda-range-a5.pdf", i, p, dpi=110)
        range_shots.append(str(p))
    contact_sheet(range_shots, ev / "ac4-agenda-range-3-to-10.png", cols=4,
                         caption="AC4 议程单 3 至 10 项逐档（A5）")
    ev_log("ac4 agenda sheets, agenda range 3..10")

    proof = ev / "font-check.png"
    render_page(agenda_dir / "agenda-a5-3-items.pdf", 0, proof, dpi=200,
                       clip=(0, 0, 420, 250))
    ev_log("font-check.png (embedded Noto Sans SC " + FONT_VERSION + ")")

    sign_shots = [str(ev / ("signage-%d.png" % i)) for i in range(len(SIGNAGE_CARDS))]
    for i, path in enumerate(sign_shots):
        render_page(sign_dir / "signage-a4.pdf", i, path, dpi=110)
    contact_sheet(sign_shots, ev / "signage-four-boards.png", cols=4,
                         caption="现场指引台卡 A4 四款")
    ev_log("signage-four-boards.png")

    # 7. nine layouts x two themes
    theme_shots = {}
    for theme, pdf in pdfs.items():
        paths = []
        for i in range(len(LAYOUTS)):
            p = ev / ("deck-%s-%02d.png" % (theme, i + 1))
            render_page(pdf, i, p, dpi=110)
            paths.append(str(p))
        theme_shots[theme] = paths
        contact_sheet(paths, ev / ("ac3-deck-nine-layouts-%s.png" % theme),
                             cols=3, caption="AC3 九种版式 · %s 主题" %
                             ("默认 #1F2A44" if theme == "default" else "换色 #7A1F2B"))
        ev_log("ac3-deck-nine-layouts-%s.png" % theme)
    names = [name for name, _ in LAYOUTS]
    pairs = []
    for i, name in enumerate(names):
        pairs.append([theme_shots["default"][i], theme_shots["alt"][i]])
    contact_sheet([p for pair in pairs for p in pair],
                         ev / "ac3-deck-theme-comparison.png", cols=2,
                         caption="AC3 同一版式两种主题：左 默认 / 右 换色")
    ev_log("ac3-deck-theme-comparison.png")

    # machine-readable font proof over the built tree: every PDF face embedded
    # and every slide run on the theme font scheme
    import font_audit
    audit_rc = font_audit.main(["--root", str(out),
                                "--log", str(out / "docs" / "checks" / "font-audit.log")])
    log(lines, "font audit: " + ("ok" if audit_rc == 0 else "FAILED"))
    if audit_rc != 0:
        print("FONT AUDIT FAILED")
        return 1

    def pp(p):
        """Repository-relative path so the manifest is portable between machines."""
        try:
            return Path(p).resolve().relative_to(ROOT).as_posix()
        except ValueError:
            return str(p)

    manifest = {
        "built": started,
        "data": pp(args.data),
        "attendees": len(attendees),
        "seat_cards": dict(seat, path=pp(seat["path"])),
        "badges": dict(badge, path=pp(badge["path"])),
        "signage": dict(sign, path=pp(sign["path"])),
        "fonts": {"family": fonts["family"], "version": fonts["version"],
                  "license": fonts["license"], "mode": fonts["mode"],
                  "source": fonts["source"], "files": fonts["files"],
                  "regular_file": fonts["regular_file"], "bold_file": fonts["bold_file"],
                  "regular_sha256": fonts["regular_sha256"],
                  "bold_sha256": fonts["bold_sha256"],
                  "embedding": fonts["embedding"]},
        "agenda_range": {"a5": pp(rng_a5["path"]), "strip": pp(rng_st["path"]),
                         "counts": rng_a5["counts"]},
        "pdf": "reportlab " + (deck_pdf.__doc__ or "").splitlines()[0].strip(),
        "pdfs": {k: pp(v) for k, v in pdfs.items()},
        "decks": {k: {"slides": v["slides"], "path": pp(v["path"]), "size_in": v["size_in"]}
                  for k, v in decks.items()},
        "layouts": names,
    }
    (out / "docs" / "checks" / "build.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log(lines, "build_all done")
    (out / "docs" / "checks" / "build.log").write_text("\n".join(lines) + "\n",
                                                       encoding="utf-8")
    print("BUILD OK (%d lines logged)" % len(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
