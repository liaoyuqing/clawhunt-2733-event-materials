"""Build every deliverable from the CSV data source in one run.

usage:
    python scripts/build_all.py --data data/attendees.csv --theme default
    python scripts/build_all.py --data data/attendees.csv --theme alt

Both themes are always rendered so the recolour proof is reproducible from a
single command; --theme selects the deck PDF copied to deck/ as the working one.

The slide PDF is drawn by scripts/deck_pdf.py with reportlab, from the very same
layout constants the .pptx is built from, so a machine with only
`pip install -r requirements.txt` reproduces every deliverable. LibreOffice is
optional: pass --pdf-backend=libreoffice to cross-check the .pptx page count.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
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
from theme import NAME_MAX, NAME_MIN, register_fonts  # noqa: E402
from verify_assets import AssetError, verify as verify_assets  # noqa: E402

SOFFICE_CANDIDATES = (
    Path("C:/Program Files/LibreOffice/program/soffice.exe"),
    Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe"),
    Path("/usr/bin/soffice"),
    Path("/usr/local/bin/soffice"),
    Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
)


def find_soffice(explicit=""):
    """Explicit path wins; "none" forces the no-LibreOffice path for rehearsal."""
    if explicit.lower() == "none":
        return None
    if explicit:
        return Path(explicit) if Path(explicit).is_file() else None
    for cand in SOFFICE_CANDIDATES:
        if cand.is_file():
            return cand
    which = shutil.which("soffice") or shutil.which("libreoffice")
    return Path(which) if which else None


def log(lines, msg):
    print(msg)
    lines.append(msg)


def convert_pptx(pptx, out_dir, lines, soffice):
    if soffice is None:
        return None
    profile = "file:///C:/temp/lo2733"
    subprocess.run([str(soffice), "--headless", "--norestore",
                    "-env:UserInstallation=" + profile, "--convert-to", "pdf",
                    "--outdir", str(out_dir), str(pptx)], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    pdf = out_dir / (pptx.stem + ".pdf")
    log(lines, "pptx->pdf: " + pptx.name + " -> " + pdf.name +
             (" ok" if pdf.exists() else " MISSING"))
    return pdf if pdf.exists() else None


def _pdf_pages(path):
    """Page count via PyMuPDF; -1 when the optional reader is absent."""
    try:
        import fitz
    except ImportError:
        return -1
    with fitz.open(str(path)) as doc:
        return doc.page_count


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
    ap.add_argument("--pdf-backend", default="reportlab",
                    choices=["reportlab", "libreoffice"],
                    help="reportlab draws the slide PDF (default); "
                         "libreoffice converts the .pptx as a cross-check")
    ap.add_argument("--soffice", default="",
                    help="path to soffice, or 'none' to rehearse without LibreOffice")
    ap.add_argument("--assets-dir", default=str(ROOT / "assets" / "fonts"),
                    help="directory whose SHA256SUMS pins the bundled font files")
    ap.add_argument("--skip-asset-verify", action="store_true",
                    help="development only: skip the fail-closed font digest check")
    ap.add_argument("--no-render", action="store_true",
                    help="skip the PNG evidence sheets (PyMuPDF is an optional, "
                         "evidence-only dependency; SKIP_RENDER=1 does the same)")
    ap.add_argument("--font-source", default="builtin", choices=["builtin", "bundled"],
                    help="builtin (default) registers reportlab's CID face and parses "
                         "no third-party font binary; bundled opts in to the pinned "
                         "Noto Sans SC faces in assets/fonts")
    ap.add_argument("--require-bundled-font", action="store_true",
                    help="fail instead of warning when --font-source=bundled is unusable")
    args = ap.parse_args(argv)

    out = Path(args.out)
    lines = []
    started = datetime.now().isoformat(timespec="seconds")
    log(lines, "build_all start " + started)
    log(lines, "data: " + args.data)
    log(lines, "theme: " + args.theme)
    fonts = register_fonts(source=args.font_source, force=True)
    log(lines, "font: source=%s mode=%s regular=%s bold=%s" % (
        args.font_source, fonts["mode"],
        Path(fonts["regular_file"]).name or "-",
        Path(fonts["bold_file"]).name or "-"))
    if fonts["mode"] == "builtin":
        log(lines, "FONT SOURCE=builtin (no third-party binary parsed)")
    elif args.require_bundled_font and fonts["mode"] != "bundled":
        print("FONTS FAILED: --require-bundled-font but mode=%s" % fonts["mode"])
        return 1

    # fail closed before drawing anything: the fonts on disk must be the ones
    # the manifest pins, so a swapped binary can never end up in a PDF
    if args.font_source == "builtin":
        log(lines, "[skip] assets/fonts not read (FONT SOURCE=builtin)")
    elif args.skip_asset_verify:
        log(lines, "assets: verification skipped (--skip-asset-verify)")
    else:
        try:
            astats = verify_assets(args.assets_dir)
        except AssetError as exc:
            print("ASSETS FAILED")
            print(str(exc))
            return 1
        log(lines, "assets: verified (%d fonts)" % astats["files"])

    attendees = load_attendees(args.data)
    log(lines, "attendees: %d rows, roles: %s" % (
        len(attendees),
        {r: sum(1 for a in attendees if a.role == r)
         for r in ("guest", "member", "staff", "media")}))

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
        log(lines, "agenda %2d items: A5 %s mm / strip %s mm" % (
            n, a5["page_mm"], st["page_mm"]))
    rng_a5 = build_agenda_range(agenda_dir / "agenda-range-a5.pdf", "a5")
    rng_st = build_agenda_range(agenda_dir / "agenda-range-strip.pdf", "strip")
    log(lines, "agenda range: %s..%s, %d pages, A5 %s mm / strip %s mm" % (
        rng_a5["counts"][0], rng_a5["counts"][-1], rng_a5["pages"],
        rng_a5["page_mm"], rng_st["page_mm"]))

    # 4. signage, four A4 boards
    sign = build_signage(sign_dir / "signage-a4.pdf")
    log(lines, "signage: %(pages)d pages %(page_mm)s mm" % sign)

    # 5. deck, both themes, PDF export
    decks = {}
    for theme in ("default", "alt"):
        info = build_deck(deck_dir, theme)
        decks[theme] = info
        log(lines, "deck %s: %d slides, %s" % (theme, info["slides"], info["path"]))
    backend = args.pdf_backend
    soffice = find_soffice(args.soffice)
    log(lines, "pdf backend: %s (soffice=%s)" % (backend, soffice or "absent"))
    pdfs = {}
    for theme in ("default", "alt"):
        pdf = None
        if backend == "libreoffice":
            if soffice is not None:
                pdf = convert_pptx(Path(decks[theme]["path"]), deck_dir, lines, soffice)
            else:
                log(lines, "[skip] libreoffice not found; pdf cross-check skipped")
        if pdf is None:
            drawn = deck_pdf.build_pdf(deck_dir, theme)
            pdf = Path(drawn["path"])
            log(lines, "deck pdf %s: reportlab %d pages, %s pt, %s in" % (
                theme, drawn["slides"], drawn["size_pt"], drawn["size_in"]))
        pdfs[theme] = pdf
        log(lines, "deck pdf %s: %d pages" % (theme, _pdf_pages(pdf)))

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
        if _render is None:
            log(lines, "[skip] PyMuPDF not installed; evidence PNG skipped")
            rendering = False
        else:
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
    badge_pages = []
    for i, a in enumerate(attendees):
        if by_role.get(a.role) is a:
            badge_pages.append(i)
    role_names = {"guest": "嘉宾 GUEST", "member": "会员 MEMBER",
                  "staff": "工作人员 STAFF", "media": "媒体 PRESS"}
    shots = []
    for order, role in enumerate(("guest", "member", "staff", "media")):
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
    # the tent sheet carries the second face rotated 180 degrees for the fold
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

    # font proof: the Chinese in the exported PDFs is set with the bundled face
    proof = ev / "font-check.png"
    render_page(agenda_dir / "agenda-a5-3-items.pdf", 0, proof, dpi=200,
                       clip=(0, 0, 420, 250))
    ev_log("font-check.png (%s)" % fonts["mode"])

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

    def pp(p):
        """Repository-relative path so the manifest is portable between machines."""
        try:
            return Path(p).resolve().relative_to(ROOT).as_posix()
        except ValueError:
            return str(p)

    fonts_rel = dict(fonts)
    for key in ("regular_file", "bold_file"):
        if fonts_rel.get(key):
            fonts_rel[key] = pp(fonts_rel[key])

    manifest = {
        "built": started,
        "data": pp(args.data),
        "attendees": len(attendees),
        "seat_cards": dict(seat, path=pp(seat["path"])),
        "badges": dict(badge, path=pp(badge["path"])),
        "signage": dict(sign, path=pp(sign["path"])),
        "fonts": fonts_rel,
        "font_source": args.font_source,
        "agenda_range": {"a5": pp(rng_a5["path"]), "strip": pp(rng_st["path"]),
                         "counts": rng_a5["counts"]},
        "pdf_backend": backend,
        "pdfs": {k: pp(v) for k, v in pdfs.items()},
        "decks": {k: {"slides": v["slides"], "path": pp(v["path"]), "size_in": v["size_in"]}
                  for k, v in decks.items()},
        "layouts": names,
    }
    (out / "docs" / "checks" / "build.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log(lines, "build_all done")
    (out / "docs" / "checks" / "build.log").write_text("" if False else "\n".join(lines) + "\n",
                                                       encoding="utf-8")
    print("BUILD OK (%d lines logged)" % len(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
