"""Batch generation of the table-tent seat cards and the 4-role badges.

Both pieces are data driven: rows come from data/attendees.csv.
The seat card is a three-panel table tent: three 200 x 100 mm faces on one
600 x 100 mm strip, folded at x = 200 mm and x = 400 mm; the badge is
90 x 120 mm with a lanyard slot and a check-in code block.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib.colors import white
from reportlab.pdfgen.canvas import Canvas

import pdfkit
from pdfkit import mmpt
from theme import (NAME_MAX, NAME_MIN, family, fit_size, hexcolor, name_length, name_ok,
                   register_fonts, text_width, BRAND_CN, EVENT_CN, EVENT_DATE, ROLES)


# --- seat-card geometry -------------------------------------------------------
# A triangular table tent exposes three panels. All three are the same
# 200 x 100 mm face and are imposed side by side on one 600 x 100 mm strip.
# The folds are the vertical lines at 200 mm and 400 mm.
SEAT_FACE_MM = (200.0, 100.0)     # one panel: 200 mm wide, 100 mm tall
SEAT_PANELS = 3                   # front / back / bottom panel
SEAT_FOLD_MM = (200.0, 400.0)     # fold lines measured from the left trim edge
SEAT_BLEED_MM = 3.0               # bleed on all four edges of the flat strip
SEAT_FLAT_MM = (SEAT_FACE_MM[0] * SEAT_PANELS, 100.0)   # 600 x 100 mm
SEAT_BLEED_PAGE_MM = (SEAT_FLAT_MM[0] + 2 * SEAT_BLEED_MM,   # 606 mm
                      SEAT_FLAT_MM[1] + 2 * SEAT_BLEED_MM)   # 106 mm


@dataclass(frozen=True)
class Attendee:
    attendee_id: str
    name: str
    company: str
    role: str
    title: str
    table: str
    seat: str
    checkin_code: str

    @property
    def role_meta(self):
        return ROLES[self.role]

    @property
    def seat_label(self):
        return f"{self.table} · {self.seat}"


def load_attendees(path) -> list:
    """Read attendees.csv and enforce the 2-6 visible-character name rule.

    The count is theme.visible_len: code points a reader sees, so combining
    marks and variation selectors do not inflate it. An interpunct does count:
    '艾山·买买提' is 6 and passes, '阿依古丽·艾山' is 7 and is rejected
    instead of being silently squeezed.
    """
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            who = Attendee(**{k: (v or "").strip() for k, v in row.items()})
            if not name_ok(who.name):
                raise SystemExit(
                    f"{who.attendee_id}: name {who.name!r} has {name_length(who.name)} "
                    f"visible characters, expected {NAME_MIN}-{NAME_MAX}")
            rows.append(who)
    if not rows:
        raise SystemExit(f"no attendees in {path}")
    return rows


def _panel_face(c, x, y, w, h, a, fit_log):
    """One 200 x 100 mm tent face, drawn with its origin at (x, y)."""
    c.saveState()
    c.translate(x, y)
    c.setFillColor(white)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(hexcolor(a.role_meta["color"]))
    c.rect(0, 0, w, mmpt(3), stroke=0, fill=1)
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(14), mmpt(83.4), mmpt(3.4), mmpt(3.4), stroke=0, fill=1)
    pdfkit.draw_tracked(c, mmpt(19), mmpt(84), BRAND_CN, 8.5, hexcolor("#1F2A44"),
                        mmpt(0.5))
    label = a.role_meta["cn"] + " " + a.role_meta["en"]
    pdfkit.draw_tracked(c, mmpt(186), mmpt(84), label, 7.5, hexcolor(a.role_meta["color"]),
                        mmpt(0.6), bold=True, align="right")
    pdfkit.rule(c, mmpt(14), mmpt(78.5), mmpt(186), mmpt(78.5), hexcolor("#D8CDBA"), 0.6)
    limit = mmpt(200 - 28)
    size = fit_size(a.name, limit, 104, 34, bold=True, step=1)
    width = text_width(a.name, size, bold=True)
    if fit_log is not None:
        fit_log.append({"piece": "seat", "name": a.name, "chars": name_length(a.name),
                        "size_pt": round(size, 1), "width_pt": round(width, 1),
                        "limit_pt": round(limit, 1), "fits": width <= limit})
    c.setFont(family(True), size)
    c.setFillColor(hexcolor("#1F2A44"))
    # keep the optical centre of the name on the 55 mm line, then hang the accent
    # rule and the company line below it with fixed clearances
    c.drawCentredString(mmpt(100), mmpt(55) - 0.36 * mmpt(size / (72 / 25.4)), a.name)
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(100) - mmpt(11), mmpt(34.2), mmpt(22), mmpt(0.9), stroke=0, fill=1)
    company_size = fit_size(a.company, mmpt(172), 11, 8, bold=False, step=1)
    c.setFont(family(False), company_size)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawCentredString(mmpt(100), mmpt(28), a.company)
    c.setFont(family(False), 8)
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawString(mmpt(14), mmpt(9.5), "席位 " + a.seat_label)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawRightString(mmpt(186), mmpt(9.5), EVENT_CN + " · " + EVENT_DATE)
    c.restoreState()


def _record_text(c, sink):
    """Collect every string a face draws into an optional sink list.

    The embedded Noto Sans SC subsets carry ToUnicode maps, so the PDF text can
    be read back. Recording the drawString arguments at generation time keeps
    an independent proof of coverage on the generation path as well.
    """
    if sink is None:
        return
    for name in ("drawString", "drawCentredString", "drawRightString"):
        original = getattr(c, name)

        def spy(*args, _orig=original, **kwargs):
            text = args[2] if len(args) >= 3 else kwargs.get("text", "")
            if isinstance(text, str):
                sink.append(text)
            return _orig(*args, **kwargs)

        setattr(c, name, spy)


def _panel_brand(c, x, y, w, h) -> None:
    """Middle panel: brand promise, event name and date on the sand field."""
    c.saveState()
    c.translate(x, y)
    c.setFillColor(hexcolor("#F5EFE4"))
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(14), mmpt(62), mmpt(34), mmpt(1.4), stroke=0, fill=1)
    c.setFillColor(hexcolor("#1F2A44"))
    c.setFont(family(True), 30)
    c.drawString(mmpt(14), mmpt(50), "把场地变成连接")
    c.setFont(family(False), 10)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawString(mmpt(14), mmpt(34), BRAND_CN + "  ·  " + EVENT_CN)
    c.drawString(mmpt(14), mmpt(24), EVENT_DATE)
    c.restoreState()


def _panel_solid(c, x, y, w, h) -> None:
    """Third panel: solid primary field, as specified for the tent base."""
    c.saveState()
    c.translate(x, y)
    c.setFillColor(hexcolor("#1F2A44"))
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.restoreState()


def build_seat_cards(csv_path, out_path, bleed=True, fit_log=None, pages=None,
                     text_sink=None) -> dict:
    """Tent imposition: three 200 x 100 mm panels on one 600 x 100 mm strip.

    Panel 1 carries the attendee name and company, panel 2 the brand promise,
    panel 3 a solid primary field. Folds are vertical lines at x = 200 and
    x = 400 mm. A 3 mm bleed on all four edges makes the print page
    606 x 106 mm; the trim box stays 600 x 100 mm.
    """
    register_fonts()
    attendees = list(pages if pages is not None else load_attendees(csv_path))
    if fit_log is None:
        fit_log = []
    face_w, face_h = SEAT_FACE_MM
    trim_w, trim_h = SEAT_FLAT_MM
    b = SEAT_BLEED_MM if bleed else 0.0
    page = (mmpt(trim_w + 2 * b), mmpt(trim_h + 2 * b))
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(out), pagesize=page, initialFontName=family(False))
    _record_text(c, text_sink)
    c.setTitle("会员空间平台 · 席位卡")
    c.setAuthor("会员空间平台")
    for a in attendees:
        if bleed:
            c.setFillColor(white)
            c.rect(0, 0, page[0], page[1], stroke=0, fill=1)
        panel = mmpt(face_w)
        _panel_face(c, mmpt(b), mmpt(b), panel, mmpt(face_h), a, fit_log)
        _panel_brand(c, mmpt(b + face_w), mmpt(b), panel, mmpt(face_h))
        _panel_solid(c, mmpt(b + 2 * face_w), mmpt(b), panel, mmpt(face_h))
        if bleed:
            pdfkit.crop_marks(c, page[0], page[1], mmpt(b))
        for fold in SEAT_FOLD_MM:
            pdfkit.dashed_rule(c, mmpt(b + fold), mmpt(b), mmpt(b + fold),
                               mmpt(b + trim_h), hexcolor("#B9AF9D"), 0.4, 3)
        c.showPage()
    c.save()
    return {"path": str(out), "pages": len(attendees), "trim_mm": [trim_w, trim_h],
            "bleed_mm": b, "panels": SEAT_PANELS, "face_mm": list(SEAT_FACE_MM),
            "fold_mm": list(SEAT_FOLD_MM),
            "bleed_page_mm": [trim_w + 2 * b, trim_h + 2 * b]}

def _badge_face(c, a, x, y) -> None:
    """One 90 x 120 mm badge, origin at the trim corner."""
    w = mmpt(90)
    h = mmpt(120)
    role = a.role_meta
    c.saveState()
    c.translate(x, y)
    c.setFillColor(white)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(hexcolor(role["color"]))
    c.rect(0, mmpt(106), w, mmpt(14), stroke=0, fill=1)
    pdfkit.role_shape(c, mmpt(11), mmpt(113), mmpt(7), role["shape"], white)
    c.setFont(family(True), 12)
    c.setFillColor(white)
    c.drawString(mmpt(19), mmpt(110.5), role["cn"])
    en_x = mmpt(19) + text_width(role["cn"], 12, True) + mmpt(2.2)
    pdfkit.draw_tracked(c, en_x, mmpt(110.8), role["en"], 8, white, mmpt(0.8))
    pdfkit.draw_tracked(c, mmpt(8), mmpt(99), BRAND_CN + " · " + EVENT_CN, 6.5,
                        hexcolor("#6E7480"), mmpt(0.3))
    pdfkit.rule(c, mmpt(8), mmpt(95.5), mmpt(82), mmpt(95.5), hexcolor("#D8CDBA"), 0.5)
    limit = mmpt(90 - 16)
    size = fit_size(a.name, limit, 36, 17, bold=True, step=1)
    c.setFont(family(True), size)
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawCentredString(mmpt(45), mmpt(74), a.name)
    c.setFont(family(False), 8)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawCentredString(mmpt(45), mmpt(65), a.title)
    company_size = fit_size(a.company, mmpt(74), 9, 7, bold=False, step=1)
    c.setFont(family(False), company_size)
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawCentredString(mmpt(45), mmpt(57), a.company)
    pdfkit.rule(c, mmpt(8), mmpt(49), mmpt(82), mmpt(49), hexcolor("#D8CDBA"), 0.5)
    c.setFont(family(False), 6.2)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawString(mmpt(8), mmpt(44), "席位 SEAT")
    c.setFont(family(True), 11)
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawString(mmpt(8), mmpt(37.5), a.seat_label)
    c.setFont(family(False), 6.2)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawString(mmpt(8), mmpt(29), "签到码 CHECK-IN")
    c.setFont(family(False), 5.2)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawString(mmpt(8), mmpt(10.5), a.checkin_code)
    pdfkit.pseudo_qr(c, mmpt(62), mmpt(7.5), mmpt(20), a.checkin_code, hexcolor("#1F2A44"))
    c.setFillColor(hexcolor(role["color"]))
    c.rect(mmpt(8), mmpt(3.2), mmpt(2), mmpt(1.2), stroke=0, fill=1)
    c.setFont(family(False), 5.2)
    c.drawString(mmpt(11.5), mmpt(2.6), role["cn"] + " " + role["en"] + " · " + BRAND_CN)
    c.restoreState()


def build_badges(csv_path, out_path, bleed=True, pages=None, text_sink=None) -> dict:
    register_fonts()
    attendees = list(pages if pages is not None else load_attendees(csv_path))
    trim_w, trim_h = 90.0, 120.0
    b = 3.0 if bleed else 0.0
    page = (mmpt(trim_w + 2 * b), mmpt(trim_h + 2 * b))
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(out), pagesize=page, initialFontName=family(False))
    _record_text(c, text_sink)
    c.setTitle("会员空间平台 · 参会胸牌")
    c.setAuthor("会员空间平台")
    for a in attendees:
        if bleed:
            c.setFillColor(white)
            c.rect(0, 0, page[0], page[1], stroke=0, fill=1)
        _badge_face(c, a, mmpt(b), mmpt(b))
        if bleed:
            pdfkit.crop_marks(c, page[0], page[1], mmpt(b))
        c.showPage()
    c.save()
    return {"path": str(out), "pages": len(attendees), "trim_mm": [trim_w, trim_h],
            "bleed_mm": b}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="seat cards or badges from a CSV")
    ap.add_argument("--kind", choices=["seat", "badge"], default="seat")
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[1] / "data" /
                                            "attendees.csv"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-bleed", action="store_true")
    args = ap.parse_args(argv)
    fn = build_seat_cards if args.kind == "seat" else build_badges
    print(fn(args.data, args.out, bleed=not args.no_bleed))


if __name__ == "__main__":
    main()
